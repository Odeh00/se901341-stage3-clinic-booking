"""TC-02 — FR-2 Manage doctor time slots (UC-2) · CRUD on TimeSlots"""
import pytest

from src.services.errors import ConflictError, PermissionDenied, ValidationError
from tests.conftest import DAY, NOW


def test_tc02_1_doctor_creates_and_reads_own_slot(svc, world):
    sid = svc.slots.create_slot(world["doc1"], DAY, "11:00", "11:30", now=NOW)
    slots = svc.slots.list_slots(world["doc1"])
    assert sid in [s["slot_id"] for s in slots]
    assert all(s["doctor_id"] == world["doc1"]["doctor_id"] for s in slots)


def test_tc02_2_admin_creates_slot_for_any_doctor(svc, world):
    sid = svc.slots.create_slot(world["admin"], DAY, "12:00", "12:30",
                                doctor_id=world["doc2"]["doctor_id"], now=NOW)
    assert svc.slots.get_slot(sid)["doctor_id"] == world["doc2"]["doctor_id"]


@pytest.mark.parametrize("start,end", [
    ("09:15", "09:45"),   # overlaps 09:00-09:30 and 09:30-10:00
    ("08:45", "09:05"),   # overlaps start of 09:00 slot
    ("09:00", "09:30"),   # identical slot
])
def test_tc02_3_overlapping_slot_rejected(svc, world, start, end):
    with pytest.raises(ConflictError, match="overlaps"):
        svc.slots.create_slot(world["doc1"], DAY, start, end, now=NOW)


def test_tc02_4_adjacent_slot_is_not_an_overlap(svc, world):
    assert svc.slots.create_slot(world["doc1"], DAY, "10:30", "11:00", now=NOW)


def test_tc02_5_other_doctor_may_use_same_time(svc, world):
    assert svc.slots.create_slot(world["doc2"], DAY, "09:00", "09:30", now=NOW)


@pytest.mark.parametrize("d,s,e", [
    (DAY, "10:00", "09:00"),          # end before start
    (DAY, "10:00", "10:00"),          # zero length
    ("2027-01-09", "09:00", "09:30"),  # in the past
    ("11/01/2027", "09:00", "09:30"),  # bad date format
    (DAY, "9am", "10am"),             # bad time format
])
def test_tc02_6_invalid_slot_input_rejected(svc, world, d, s, e):
    with pytest.raises(ValidationError):
        svc.slots.create_slot(world["doc1"], d, s, e, now=NOW)


def test_tc02_7_update_free_slot(svc, world):
    svc.slots.update_slot(world["doc1"], world["slot_c"], DAY, "13:00", "13:30", now=NOW)
    assert svc.slots.get_slot(world["slot_c"])["start_time"] == "13:00"


def test_tc02_8_booked_slot_cannot_be_updated_or_deleted(svc, world):
    svc.booking.book(world["pat1"], world["slot_a"], now=NOW)
    with pytest.raises(ConflictError, match="booked slot cannot be changed"):
        svc.slots.update_slot(world["doc1"], world["slot_a"], DAY, "14:00", "14:30", now=NOW)
    with pytest.raises(ConflictError, match="booked slot cannot be deleted"):
        svc.slots.delete_slot(world["doc1"], world["slot_a"])


def test_tc02_9_delete_free_slot(svc, world, db):
    svc.slots.delete_slot(world["doc1"], world["slot_c"])
    assert db.query_one("SELECT 1 FROM TimeSlots WHERE slot_id = ?", (world["slot_c"],)) is None


def test_tc02_10_doctor_cannot_manage_another_doctors_slots(svc, world):
    with pytest.raises(PermissionDenied):
        svc.slots.delete_slot(world["doc2"], world["slot_a"])
    with pytest.raises(PermissionDenied):
        svc.slots.create_slot(world["doc2"], DAY, "15:00", "15:30",
                              doctor_id=world["doc1"]["doctor_id"], now=NOW)


def test_tc02_11_patient_cannot_manage_slots(svc, world):
    with pytest.raises(PermissionDenied):
        svc.slots.create_slot(world["pat1"], DAY, "15:00", "15:30", now=NOW)
