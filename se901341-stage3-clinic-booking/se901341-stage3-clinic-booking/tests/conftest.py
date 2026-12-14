"""Shared fixtures: every test gets its own fresh SQLite database file."""
import sys
from datetime import datetime
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.data.db import Database  # noqa: E402
from src.services import Services  # noqa: E402

# A fixed "current time" so time-based rules (future slots, 2-hour limit) are repeatable.
NOW = datetime(2027, 1, 10, 8, 0)
DAY = "2027-01-11"          # tomorrow relative to NOW
PASSWORD = "Secret#123"


@pytest.fixture
def db(tmp_path):
    database = Database(tmp_path / "test.db")
    database.init_schema()
    return database


@pytest.fixture
def svc(db):
    return Services(db)


@pytest.fixture
def world(svc):
    """Admin, two doctors, two patients and three free slots for doctor 1."""
    a = svc.auth
    admin_id = a.create_admin("Clinic Admin", "admin@clinic.jo", "0790000001", PASSWORD)
    d1_user, d1 = a.create_doctor("Dr. Sara", "sara@clinic.jo", "0790000002", PASSWORD, "General Practice")
    d2_user, d2 = a.create_doctor("Dr. Omar", "omar@clinic.jo", "0790000003", PASSWORD, "Pediatrics")
    p1 = a.register_patient("Ahmad Saleh", "ahmad@example.com", "0791111111", PASSWORD)
    p2 = a.register_patient("Lina Nasser", "lina@example.com", "0792222222", PASSWORD)

    w = {
        "admin": {"user_id": admin_id, "role": "admin"},
        "doc1": {"user_id": d1_user, "role": "doctor", "doctor_id": d1},
        "doc2": {"user_id": d2_user, "role": "doctor", "doctor_id": d2},
        "pat1": {"user_id": p1, "role": "patient"},
        "pat2": {"user_id": p2, "role": "patient"},
    }
    w["slot_a"] = svc.slots.create_slot(w["doc1"], DAY, "09:00", "09:30", now=NOW)
    w["slot_b"] = svc.slots.create_slot(w["doc1"], DAY, "09:30", "10:00", now=NOW)
    w["slot_c"] = svc.slots.create_slot(w["doc1"], DAY, "10:00", "10:30", now=NOW)
    w["slot_today"] = svc.slots.create_slot(w["doc1"], "2027-01-10", "09:00", "09:30", now=NOW)
    return w
