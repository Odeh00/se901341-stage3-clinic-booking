"""TC-03 — FR-3 Book appointment (UC-3 «include» View Available Slots) · NFR-4"""
import sqlite3

import pytest

from src.services.errors import ConflictError, NotFound, PermissionDenied
from tests.conftest import DAY, NOW


def test_tc03_1_only_future_free_slots_are_listed(svc, world):
    ids = [s["slot_id"] for s in svc.booking.list_available_slots(now=NOW)]
    assert world["slot_a"] in ids and world["slot_b"] in ids
    # slot_today starts 09:00 on 2027-01-10 — still future at 08:00
    assert world["slot_today"] in ids
    later = NOW.replace(hour=12)
    assert world["slot_today"] not in [s["slot_id"] for s in svc.booking.list_available_slots(now=later)]


def test_tc03_2_filter_by_specialty_and_date(svc, world):
    svc.slots.create_slot(world["doc2"], DAY, "09:00", "09:30", now=NOW)
    peds = svc.booking.list_available_slots(specialty="Pediatrics", now=NOW)
    assert peds and all(s["specialty"] == "Pediatrics" for s in peds)
    on_day = svc.booking.list_available_slots(slot_date=DAY, now=NOW)
    assert on_day and all(s["slot_date"] == DAY for s in on_day)


def test_tc03_3_valid_booking_creates_appointment_and_locks_slot(svc, world, db):
    ref = svc.booking.book(world["pat1"], world["slot_a"], now=NOW)
    appt = db.query_one("SELECT * FROM Appointments WHERE appointment_id = ?", (ref,))
    assert appt["status"] == "Booked" and appt["patient_id"] == world["pat1"]["user_id"]
    assert svc.slots.get_slot(world["slot_a"])["is_available"] == 0
    assert world["slot_a"] not in [s["slot_id"] for s in svc.booking.list_available_slots(now=NOW)]
    assert isinstance(ref, int) and ref > 0  # booking reference number


def test_tc03_4_double_booking_blocked_by_service(svc, world, db):
    svc.booking.book(world["pat1"], world["slot_a"], now=NOW)
    with pytest.raises(ConflictError, match="just been booked"):
        svc.booking.book(world["pat2"], world["slot_a"], now=NOW)
    count = db.query_one("SELECT COUNT(*) AS n FROM Appointments WHERE slot_id = ?", (world["slot_a"],))["n"]
    assert count == 1


def test_tc03_5_double_booking_blocked_by_database_constraint(svc, world, db):
    """NFR-4: even if the service check were bypassed, the partial UNIQUE index refuses it."""
    svc.booking.book(world["pat1"], world["slot_a"], now=NOW)
    with pytest.raises(sqlite3.IntegrityError):
        db.execute("INSERT INTO Appointments (patient_id, slot_id, status) VALUES (?, ?, 'Booked')",
                   (world["pat2"]["user_id"], world["slot_a"]))


def test_tc03_6_past_slot_cannot_be_booked(svc, world):
    later = NOW.replace(hour=12)
    with pytest.raises(ConflictError, match="past"):
        svc.booking.book(world["pat1"], world["slot_today"], now=later)


def test_tc03_7_unknown_slot(svc, world):
    with pytest.raises(NotFound):
        svc.booking.book(world["pat1"], 9999, now=NOW)


def test_tc03_8_only_patients_can_book(svc, world):
    with pytest.raises(PermissionDenied):
        svc.booking.book(world["doc1"], world["slot_a"], now=NOW)
