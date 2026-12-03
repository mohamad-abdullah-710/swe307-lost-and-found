"""Staff find a lost item themselves: mark it found (owner gets an e-mail), then received."""
from conftest import login, logout

from app.db import get_db

BAG = {"title": "Black bag", "category": "Bag", "color": "Black",
       "location": "Cafeteria", "event_date": "2026-12-01", "description": ""}


def lost_bag(client):
    login(client, "owner@stu.istinye.edu.tr")
    client.post("/items/report/lost", data=BAG)
    logout(client)
    return get_db().execute("SELECT id FROM items WHERE title = 'Black bag'").fetchone()["id"]


def status(item_id):
    return get_db().execute("SELECT status FROM items WHERE id = ?", (item_id,)).fetchone()["status"]


def test_staff_marks_found_emails_owner_then_received(app, client):
    with app.app_context():
        item_id = lost_bag(client)
        login(client, "staff@istinye.edu.tr")
        page = client.get("/staff/").data
        assert b"Not found yet" in page and b"Found it" in page

        r = client.post(f"/staff/item/{item_id}/found", follow_redirects=True)
        assert status(item_id) == "matched"
        assert b"Found \xc2\xb7 waiting for owner" in r.data
        mail = app.extensions["outbox"][-1]
        assert mail["to"] == "owner@stu.istinye.edu.tr" and "Black bag" in mail["subject"]

        r = client.post(f"/staff/item/{item_id}/received", follow_redirects=True)
        assert status(item_id) == "returned"
        assert b"Found \xc2\xb7 received by owner" in r.data


def test_student_cannot_mark_found(app, client):
    with app.app_context():
        item_id = lost_bag(client)
        login(client, "finder@stu.istinye.edu.tr")
        assert client.post(f"/staff/item/{item_id}/found").status_code == 403
        assert status(item_id) == "open"


def test_cannot_mark_received_before_found(app, client):
    with app.app_context():
        item_id = lost_bag(client)
        login(client, "staff@istinye.edu.tr")
        r = client.post(f"/staff/item/{item_id}/received", follow_redirects=True)
        assert b"waiting for their owner" in r.data
        assert status(item_id) == "open"


def test_buttons_on_item_page_for_staff(app, client):
    with app.app_context():
        item_id = lost_bag(client)
        login(client, "staff@istinye.edu.tr")
        page = client.get(f"/items/{item_id}").data
        assert b"Found it \xc2\xb7 e-mail the owner" in page
        r = client.post(f"/staff/item/{item_id}/found", data={"next": f"/items/{item_id}"})
        assert r.headers["Location"].endswith(f"/items/{item_id}")
        assert b"The owner received it" in client.get(f"/items/{item_id}").data
        r = client.post(f"/staff/item/{item_id}/received", data={"next": "//evil.example"})
        assert r.headers["Location"].endswith("/staff/")
        assert status(item_id) == "returned"


def test_owner_gets_bell_notification_when_found(app, client):
    with app.app_context():
        item_id = lost_bag(client)
        login(client, "staff@istinye.edu.tr")
        client.post(f"/staff/item/{item_id}/found")
        logout(client)
        login(client, "owner@stu.istinye.edu.tr")
        home = client.get("/").data
        assert b'class="nav2-badge">1<' in home
        page = client.get("/items/notifications").data
        assert b"was found! Come and collect it" in page
        assert b"nav2-badge" not in client.get("/").data  # read now
