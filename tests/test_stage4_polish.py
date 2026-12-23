"""Stage 4 — final polish tests: input limits in Tier-2 and Tier-3, friendly error pages (NFR-1/3/4)."""
import re
import sqlite3

import pytest

from src.services.errors import ValidationError
from src.web.app import create_app
from tests.conftest import NOW, PASSWORD


# ---- Tier-2: input length limits (FR-1, NFR-3) ------------------------------
@pytest.mark.parametrize("name,email,pw", [
    ("A" * 101, "mona@example.com", "Password1"),                 # name > 100
    ("Mona Ali", "m" * 115 + "@x.com", "Password1"),              # e-mail > 120
    ("Mona Ali", "mona@example.com", "P" * 129),                  # password > 128
])
def test_s4_1_too_long_input_rejected(svc, name, email, pw):
    with pytest.raises(ValidationError):
        svc.auth.register_patient(name, email, "0793333333", pw)


def test_s4_2_limits_are_inclusive(svc):
    assert svc.auth.register_patient("A" * 100, "mona@example.com", "0793333333", "P" * 128)


def test_s4_3_profile_update_uses_same_rules(svc, world):
    with pytest.raises(ValidationError):
        svc.auth.update_profile(world["pat1"], "A" * 101, "0794444444")


def test_s4_4_too_long_specialty_rejected(svc):
    with pytest.raises(ValidationError):
        svc.auth.create_doctor("Dr. Test", "t@clinic.jo", "0795555555", PASSWORD, "S" * 81)


# ---- Tier-3: CHECK constraints refuse bad data even without the services (NFR-4) ----
@pytest.mark.parametrize("sql,params", [
    ("INSERT INTO Users (full_name, email, phone, password_hash, role) VALUES (?,?,?,?,?)",
     ("Al", "x@y.com", "0790000099", "h", "patient")),            # name too short
    ("INSERT INTO Users (full_name, email, phone, password_hash, role) VALUES (?,?,?,?,?)",
     ("Valid Name", "no-at-sign", "0790000099", "h", "patient")),  # bad e-mail
    ("INSERT INTO Users (full_name, email, phone, password_hash, role) VALUES (?,?,?,?,?)",
     ("Valid Name", "x@y.com", "123", "h", "patient")),           # phone too short
])
def test_s4_5_database_check_constraints(db, sql, params):
    with pytest.raises(sqlite3.IntegrityError):
        db.execute(sql, params)


def test_s4_6_visit_notes_limit_in_database(svc, world, db):
    ref = svc.booking.book(world["pat1"], world["slot_a"], now=NOW)
    with pytest.raises(sqlite3.IntegrityError):
        db.execute("UPDATE Appointments SET visit_notes = ? WHERE appointment_id = ?", ("x" * 2001, ref))


# ---- Tier-1: friendly error pages (NFR-1) -----------------------------------
@pytest.fixture
def client(db, world):
    return create_app(db.path, testing=True).test_client()


def test_s4_7_unknown_page_shows_friendly_404(client):
    r = client.get("/no-such-page")
    html = r.get_data(as_text=True)
    assert r.status_code == 404 and "This page does not exist" in html and "Mini Medical Clinic" in html


def test_s4_8_missing_form_token_shows_friendly_400(client):
    r = client.post("/login", data={"email": "ahmad@example.com", "password": PASSWORD})
    html = r.get_data(as_text=True)
    assert r.status_code == 400 and "Invalid form token" in html and "Mini Medical Clinic" in html


def test_s4_9_register_too_long_name_shows_message(client):
    token = re.search(r'name="csrf" value="([0-9a-f]+)"', client.get("/register").get_data(as_text=True)).group(1)
    r = client.post("/register", data={"full_name": "A" * 101, "email": "mona@example.com",
                                       "phone": "0793333333", "password": "Password1", "csrf": token})
    assert r.status_code == 400 and "Full name must be 3–100 characters" in r.get_data(as_text=True)
