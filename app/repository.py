"""All database reads and writes live here.

Design pattern: Repository. The web pages (blueprints) never write SQL themselves;
they call these functions. This keeps the business rules in one place and makes testing easy.
"""
import secrets

from .db import get_db
from .matching import MatchingEngine

CATEGORIES = ["Phone", "Wallet", "Keys", "ID card", "Bag", "Laptop", "Headphones",
              "Clothing", "Water bottle", "Book or notebook", "Other"]
COLORS = ["Black", "White", "Grey", "Silver", "Blue", "Red", "Green", "Yellow",
          "Brown", "Pink", "Purple", "Other"]
LOCATIONS = ["Library", "Cafeteria", "Lecture hall A", "Lecture hall B", "Lab building",
             "Sports centre", "Main gate", "Car park", "Dormitory", "Other"]

engine = MatchingEngine()


class FlowError(Exception):
    """Raised when an action is not allowed in the item's current state."""


# ---------- items ----------

def create_item(kind, title, category, color, location, event_date, description, reporter_id):
    db = get_db()
    cur = db.execute(
        """INSERT INTO items (kind, title, category, color, location, event_date, description, reporter_id)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (kind, title.strip(), category, color, location, event_date, description.strip(), reporter_id),
    )
    item_id = cur.lastrowid
    db.commit()
    find_matches_for(item_id)
    return item_id


def get_item(item_id):
    return get_db().execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()


def search_found(query="", category=""):
    sql = "SELECT * FROM items WHERE kind = 'found' AND status = 'open'"
    args = []
    if query:
        sql += " AND (title LIKE ? OR description LIKE ? OR location LIKE ?)"
        like = f"%{query.strip()}%"
        args += [like, like, like]
    if category:
        sql += " AND category = ?"
        args.append(category)
    sql += " ORDER BY event_date DESC, id DESC"
    return get_db().execute(sql, args).fetchall()


def items_by_reporter(user_id):
    return get_db().execute(
        "SELECT * FROM items WHERE reporter_id = ? ORDER BY id DESC", (user_id,)
    ).fetchall()


def all_items(kind=None):
    if kind:
        return get_db().execute("SELECT * FROM items WHERE kind = ? ORDER BY id DESC", (kind,)).fetchall()
    return get_db().execute("SELECT * FROM items ORDER BY id DESC").fetchall()


# ---------- matching ----------

def find_matches_for(item_id):
    """Compare a new item with every open item of the opposite kind and store good matches."""
    db = get_db()
    item = get_item(item_id)
    other_kind = "found" if item["kind"] == "lost" else "lost"
    others = db.execute(
        "SELECT * FROM items WHERE kind = ? AND status = 'open'", (other_kind,)
    ).fetchall()
    created = 0
    for other in others:
        lost, found = (item, other) if item["kind"] == "lost" else (other, item)
        score = engine.score(lost, found)
        if score >= engine.threshold:
            cur = db.execute(
                "INSERT OR IGNORE INTO matches (lost_id, found_id, score) VALUES (?, ?, ?)",
                (lost["id"], found["id"], score),
            )
            if cur.rowcount:
                created += 1
                db.execute("INSERT INTO notifications (user_id, item_id, message) VALUES (?, ?, ?)",
                           (lost["reporter_id"], lost["id"],
                            f"A found item may be your \"{lost['title']}\" ({score}% match). "
                            "Open it to check and claim it."))
    db.commit()
    return created


def get_match(match_id):
    return get_db().execute("SELECT * FROM matches WHERE id = ?", (match_id,)).fetchone()


def matches_for_lost(lost_id):
    return get_db().execute(
        """SELECT m.*, f.title AS found_title, f.category, f.color, f.location, f.event_date,
                  f.description AS found_description
           FROM matches m JOIN items f ON f.id = m.found_id
           WHERE m.lost_id = ? AND m.status != 'rejected'
           ORDER BY m.score DESC""",
        (lost_id,),
    ).fetchall()


def claims_waiting():
    return get_db().execute(
        """SELECT m.*, l.title AS lost_title, f.title AS found_title, u.full_name AS owner_name
           FROM matches m
           JOIN items l ON l.id = m.lost_id
           JOIN items f ON f.id = m.found_id
           JOIN users u ON u.id = l.reporter_id
           WHERE m.status IN ('claimed', 'approved')
           ORDER BY m.id""",
    ).fetchall()


def claim(match_id, owner_id, proof):
    """The owner of the lost item says 'this is mine' and gives ownership proof."""
    db = get_db()
    match = get_match(match_id)
    if match is None:
        raise FlowError("This match does not exist.")
    lost = get_item(match["lost_id"])
    if lost["reporter_id"] != owner_id:
        raise FlowError("Only the person who reported the lost item can claim it.")
    if match["status"] != "suggested":
        raise FlowError("This match has already been claimed or closed.")
    if len(proof.strip()) < 10:
        raise FlowError("Describe something only the owner would know (at least 10 characters).")
    db.execute("UPDATE matches SET status = 'claimed', proof = ? WHERE id = ?", (proof.strip(), match_id))
    db.commit()


def approve(match_id):
    """Staff accept the ownership proof. Both items become 'matched' and a handover code is created."""
    db = get_db()
    match = get_match(match_id)
    if match is None or match["status"] != "claimed":
        raise FlowError("Only claimed matches can be approved.")
    code = f"{secrets.randbelow(1_000_000):06d}"
    db.execute("UPDATE matches SET status = 'approved', handover_code = ? WHERE id = ?", (code, match_id))
    db.execute("UPDATE items SET status = 'matched' WHERE id IN (?, ?)", (match["lost_id"], match["found_id"]))
    # Other suggestions for the same two items are no longer needed.
    db.execute(
        """UPDATE matches SET status = 'rejected'
           WHERE id != ? AND status IN ('suggested', 'claimed') AND (lost_id = ? OR found_id = ?)""",
        (match_id, match["lost_id"], match["found_id"]),
    )
    db.commit()
    lost = get_item(match["lost_id"])
    notify(lost["reporter_id"],
           f"Your claim for \"{lost['title']}\" was approved. Open the item to see your handover code, "
           "then collect it at the security office.", lost["id"])
    return code


def reject(match_id):
    db = get_db()
    match = get_match(match_id)
    if match is None or match["status"] not in ("suggested", "claimed"):
        raise FlowError("This match cannot be rejected now.")
    db.execute("UPDATE matches SET status = 'rejected' WHERE id = ?", (match_id,))
    db.commit()


def complete_handover(match_id, code):
    """At the security desk, the owner tells the code. If it is right, the item is returned."""
    db = get_db()
    match = get_match(match_id)
    if match is None or match["status"] != "approved":
        raise FlowError("This match is not ready for handover.")
    if not secrets.compare_digest(match["handover_code"], code.strip()):
        raise FlowError("The handover code is wrong. Ask the owner to check the code on their item page.")
    db.execute("UPDATE matches SET status = 'completed' WHERE id = ?", (match_id,))
    db.execute("UPDATE items SET status = 'returned' WHERE id IN (?, ?)", (match["lost_id"], match["found_id"]))
    db.commit()


def close_item(item_id, user_id):
    """The reporter closes their own open report (e.g. they found the item themselves)."""
    db = get_db()
    item = get_item(item_id)
    if item is None or item["reporter_id"] != user_id or item["status"] != "open":
        raise FlowError("Only your own open reports can be closed.")
    busy = db.execute(
        "SELECT 1 FROM matches WHERE status = 'claimed' AND (lost_id = ? OR found_id = ?)", (item_id, item_id)
    ).fetchone()
    if busy:
        raise FlowError("A claim for this item is being checked. Ask the security office to cancel it first.")
    db.execute("UPDATE items SET status = 'closed' WHERE id = ?", (item_id,))
    db.execute("UPDATE matches SET status = 'rejected' WHERE status = 'suggested' AND (lost_id = ? OR found_id = ?)",
               (item_id, item_id))
    db.commit()


# ---------- notifications (the bell icon) ----------

def notify(user_id, message, item_id=None):
    db = get_db()
    db.execute("INSERT INTO notifications (user_id, item_id, message) VALUES (?, ?, ?)",
               (user_id, item_id, message))
    db.commit()


def unread_count(user_id):
    return get_db().execute(
        "SELECT COUNT(*) FROM notifications WHERE user_id = ? AND is_read = 0", (user_id,)
    ).fetchone()[0]


def notifications_for(user_id):
    return get_db().execute(
        "SELECT * FROM notifications WHERE user_id = ? ORDER BY id DESC LIMIT 50", (user_id,)
    ).fetchall()


def mark_all_read(user_id):
    db = get_db()
    db.execute("UPDATE notifications SET is_read = 1 WHERE user_id = ? AND is_read = 0", (user_id,))
    db.commit()


# ---------- staff finds a lost item directly (no found report) ----------

def has_active_match(item_id):
    """True if the item is in a claim/handover-code flow (then the code must be used)."""
    return get_db().execute(
        "SELECT 1 FROM matches WHERE status IN ('claimed', 'approved') AND (lost_id = ? OR found_id = ?)",
        (item_id, item_id),
    ).fetchone() is not None


def mark_found(item_id):
    """Staff found a lost item. It now waits for its owner, who is told by e-mail."""
    from .mailer import send_mail

    db = get_db()
    item = get_item(item_id)
    if item is None or item["kind"] != "lost" or item["status"] != "open":
        raise FlowError("Only lost items that are not found yet can be marked as found.")
    if has_active_match(item_id):
        raise FlowError("This item has a claim in progress. Use the claim and handover code instead.")
    db.execute("UPDATE items SET status = 'matched' WHERE id = ?", (item_id,))
    db.execute("UPDATE matches SET status = 'rejected' WHERE status = 'suggested' AND lost_id = ?", (item_id,))
    db.commit()
    owner = db.execute("SELECT full_name, email FROM users WHERE id = ?", (item["reporter_id"],)).fetchone()
    notify(item["reporter_id"],
           f"Your item \"{item['title']}\" was found! Come and collect it at the security office, main gate "
           "(weekdays 08:30-18:00). Bring your student ID.", item_id)
    send_mail(
        owner["email"],
        f"Your lost item was found: {item['title']}",
        f"Hello {owner['full_name']},\n\n"
        f"Good news! The security office has found your lost item \"{item['title']}\" "
        f"(report no. {item['id']:04d}).\n\n"
        "Please collect it at the security office, main gate, weekdays 08:30-18:00. "
        "Bring your student ID card.\n\nCampus Lost & Found",
    )
    return owner["email"]


def mark_received(item_id):
    """The owner collected the item at the desk."""
    db = get_db()
    item = get_item(item_id)
    if item is None or item["status"] != "matched":
        raise FlowError("Only items that are waiting for their owner can be marked as received.")
    if has_active_match(item_id):
        raise FlowError("This item was claimed through a match. Enter the owner's handover code instead.")
    db.execute("UPDATE items SET status = 'returned' WHERE id = ?", (item_id,))
    db.commit()
    notify(item["reporter_id"], f"You collected \"{item['title']}\". This case is now closed.", item_id)


# ---------- statistics for the staff dashboard ----------

def stats():
    db = get_db()
    row = db.execute(
        """SELECT
             SUM(kind = 'lost')                          AS lost_total,
             SUM(kind = 'found')                         AS found_total,
             SUM(kind = 'found' AND status = 'open')     AS found_waiting,
             SUM(kind = 'lost' AND status = 'returned')  AS returned_total
           FROM items"""
    ).fetchone()
    lost_total = row["lost_total"] or 0
    returned = row["returned_total"] or 0
    return {
        "lost_total": lost_total,
        "found_total": row["found_total"] or 0,
        "found_waiting": row["found_waiting"] or 0,
        "returned_total": returned,
        "return_rate": round(100 * returned / lost_total) if lost_total else 0,
    }
