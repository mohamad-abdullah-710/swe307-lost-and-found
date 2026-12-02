"""End-to-end tests of the full flow: report -> match -> claim -> approve -> handover."""
from conftest import login, logout

from app import repository as repo
from app.db import get_db

WALLET = {"title": "Black wallet", "category": "Wallet", "color": "Black",
          "location": "Library", "event_date": "2026-12-01", "description": ""}


def report(client, kind, **changes):
    data = dict(WALLET, **changes)
    return client.post(f"/items/report/{kind}", data=data, follow_redirects=True)


def test_home_page_loads(client):
    assert b"I lost something" in client.get("/").data


def test_register_requires_university_email(client):
    r = client.post("/auth/register", data={"full_name": "X", "email": "x@gmail.com", "password": "12345678"})
    assert b"university e-mail" in r.data


def test_report_requires_login(client):
    r = client.get("/items/report/lost")
    assert r.status_code == 302 and "/auth/login" in r.headers["Location"]


def test_wrong_password_is_rejected(client):
    r = client.post("/auth/login", data={"email": "owner@stu.istinye.edu.tr", "password": "wrong"})
    assert b"wrong" in r.data


def test_future_date_is_rejected(client):
    login(client, "owner@stu.istinye.edu.tr")
    r = report(client, "lost", event_date="2999-01-01")
    assert b"cannot be in the future" in r.data


def test_full_return_flow(client, app):
    # 1. Finder reports a found wallet.
    login(client, "finder@stu.istinye.edu.tr")
    report(client, "found", event_date="2026-12-02")
    logout(client)

    # 2. Owner reports the lost wallet and sees the match.
    login(client, "owner@stu.istinye.edu.tr")
    r = report(client, "lost")
    assert b"100% match" in r.data
    with app.app_context():
        match = get_db().execute("SELECT * FROM matches").fetchone()
    assert match["status"] == "suggested"

    # 3. Owner claims it with proof.
    client.post(f"/items/match/{match['id']}/claim", data={"proof": "My student card is inside."})
    logout(client)

    # 4. Staff approve -> a 6-digit code is created and both items are 'matched'.
    login(client, "staff@istinye.edu.tr")
    client.post(f"/staff/match/{match['id']}/approve")
    with app.app_context():
        m = repo.get_match(match["id"])
        assert m["status"] == "approved" and len(m["handover_code"]) == 6
        assert repo.get_item(m["lost_id"])["status"] == "matched"
        code = m["handover_code"]

    # 5. A wrong code is refused, the right code completes the handover.
    wrong = "000000" if code != "000000" else "111111"
    r = client.post(f"/staff/match/{match['id']}/handover", data={"code": wrong}, follow_redirects=True)
    assert b"code is wrong" in r.data
    client.post(f"/staff/match/{match['id']}/handover", data={"code": code})
    with app.app_context():
        assert repo.get_match(match["id"])["status"] == "completed"
        assert repo.get_item(match["lost_id"])["status"] == "returned"
        assert repo.get_item(match["found_id"])["status"] == "returned"


def test_claim_needs_real_proof(client, app):
    login(client, "finder@stu.istinye.edu.tr")
    report(client, "found")
    logout(client)
    login(client, "owner@stu.istinye.edu.tr")
    report(client, "lost")
    with app.app_context():
        match_id = get_db().execute("SELECT id FROM matches").fetchone()["id"]
    r = client.post(f"/items/match/{match_id}/claim", data={"proof": "mine"}, follow_redirects=True)
    assert b"at least 10 characters" in r.data


def test_only_owner_can_claim(client, app):
    login(client, "owner@stu.istinye.edu.tr")
    report(client, "lost")
    logout(client)
    login(client, "finder@stu.istinye.edu.tr")
    report(client, "found")
    with app.app_context():
        match_id = get_db().execute("SELECT id FROM matches").fetchone()["id"]
    r = client.post(f"/items/match/{match_id}/claim", data={"proof": "It is really my wallet"}, follow_redirects=True)
    assert b"Only the person who reported" in r.data


def test_cannot_close_report_while_claim_is_checked(client, app):
    login(client, "finder@stu.istinye.edu.tr")
    report(client, "found")
    logout(client)
    login(client, "owner@stu.istinye.edu.tr")
    report(client, "lost")
    with app.app_context():
        m = get_db().execute("SELECT * FROM matches").fetchone()
    client.post(f"/items/match/{m['id']}/claim", data={"proof": "My student card is inside."})
    r = client.post(f"/items/{m['lost_id']}/close", follow_redirects=True)
    assert b"being checked" in r.data
    with app.app_context():
        assert repo.get_item(m["lost_id"])["status"] == "open"


def test_lost_report_is_private(client, app):
    login(client, "owner@stu.istinye.edu.tr")
    report(client, "lost")
    logout(client)
    login(client, "finder@stu.istinye.edu.tr")
    with app.app_context():
        lost_id = get_db().execute("SELECT id FROM items WHERE kind='lost'").fetchone()["id"]
    assert client.get(f"/items/{lost_id}").status_code == 403


def test_students_cannot_open_security_desk(client):
    login(client, "owner@stu.istinye.edu.tr")
    assert client.get("/staff/").status_code == 403


def test_post_without_csrf_token_is_blocked(app):
    app.config["CSRF_ENABLED"] = True
    r = app.test_client().post("/auth/login", data={"email": "a", "password": "b"})
    assert r.status_code == 400
