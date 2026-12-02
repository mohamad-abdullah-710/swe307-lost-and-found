import os
import sys
import tempfile

import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app import create_app  # noqa: E402
from app.db import create_user, init_db  # noqa: E402

TEST_PASSWORD = "test-password-123"


@pytest.fixture
def app():
    fd, path = tempfile.mkstemp(suffix=".sqlite")
    os.close(fd)
    app = create_app({"TESTING": True, "DATABASE": path, "CSRF_ENABLED": False, "SECRET_KEY": "test"})
    with app.app_context():
        init_db()
        create_user("Owner Student", "owner@stu.istinye.edu.tr", TEST_PASSWORD)
        create_user("Finder Student", "finder@stu.istinye.edu.tr", TEST_PASSWORD)
        create_user("Security Staff", "staff@istinye.edu.tr", TEST_PASSWORD, role="staff")
    yield app
    os.unlink(path)


@pytest.fixture
def client(app):
    return app.test_client()


def login(client, email):
    return client.post("/auth/login", data={"email": email, "password": TEST_PASSWORD})


def logout(client):
    return client.post("/auth/logout")
