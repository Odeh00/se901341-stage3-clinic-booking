"""TC-01 / NFR-3 through the web tier: login redirect by role, 403 for wrong role,
CSRF token required, clear error messages (NFR-1)."""
import re

import pytest

from src.web.app import create_app
from tests.conftest import PASSWORD


@pytest.fixture
def client(db, world):
    app = create_app(db.path, testing=True)
    return app.test_client()


def csrf_of(client, url="/login"):
    html = client.get(url).get_data(as_text=True)
    return re.search(r'name="csrf" value="([0-9a-f]+)"', html).group(1)


def login(client, email):
    token = csrf_of(client)
    return client.post("/login", data={"email": email, "password": PASSWORD, "csrf": token})


@pytest.mark.parametrize("email,target", [
    ("ahmad@example.com", "/book"),
    ("sara@clinic.jo", "/visits"),
    ("admin@clinic.jo", "/slots"),
])
def test_web_1_login_redirects_to_role_home(client, email, target):
    r = login(client, email)
    assert r.status_code == 302 and r.headers["Location"].endswith(target)


def test_web_2_wrong_password_shows_clear_error(client):
    token = csrf_of(client)
    r = client.post("/login", data={"email": "ahmad@example.com", "password": "nope", "csrf": token})
    assert r.status_code == 401 and "Invalid e-mail or password" in r.get_data(as_text=True)


@pytest.mark.parametrize("email,url", [
    ("ahmad@example.com", "/slots"),      # patient → slot management
    ("ahmad@example.com", "/visits"),     # patient → doctor's visit page
    ("sara@clinic.jo", "/book"),          # doctor → patient booking
    ("admin@clinic.jo", "/history"),      # admin → patient's history (visit notes)
    ("ahmad@example.com", "/reports"),    # patient → admin report
    ("sara@clinic.jo", "/reports"),       # doctor → admin report
])
def test_web_3_wrong_role_gets_403(client, email, url):
    login(client, email)
    assert client.get(url).status_code == 403


def test_web_4_anonymous_user_redirected_to_login(client):
    r = client.get("/appointments")
    assert r.status_code == 302 and "/login" in r.headers["Location"]


def test_web_5_post_without_csrf_token_rejected(client):
    r = client.post("/login", data={"email": "ahmad@example.com", "password": PASSWORD})
    assert r.status_code == 400
