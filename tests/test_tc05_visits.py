"""TC-05 — FR-5 Record visit (UC-5 «extend» Mark No-Show) & View visit history (UC-6)"""
import pytest

from src.services.errors import ConflictError, PermissionDenied, ValidationError
from tests.conftest import DAY, NOW


@pytest.fixture
def two_booked(svc, world):
    a1 = svc.booking.book(world["pat1"], world["slot_a"], now=NOW)
    a2 = svc.booking.book(world["pat2"], world["slot_b"], now=NOW)
    return a1, a2


def test_tc05_1_doctor_sees_day_list_without_cancelled(svc, world, two_booked):
    a1, a2 = two_booked
    svc.appointments.cancel(world["pat2"], a2, now=NOW)
    rows = svc.visits.day_appointments(world["doc1"], DAY)
    assert [r["appointment_id"] for r in rows] == [a1]


def test_tc05_2_record_completed_with_notes(svc, world, two_booked, db):
    a1, _ = two_booked
    svc.visits.record_visit(world["doc1"], a1, "Completed", "Mild flu, rest 3 days.")
    row = db.query_one("SELECT status, visit_notes FROM Appointments WHERE appointment_id = ?", (a1,))
    assert row == {"status": "Completed", "visit_notes": "Mild flu, rest 3 days."}


def test_tc05_3_mark_no_show(svc, world, two_booked):
    _, a2 = two_booked
    svc.visits.record_visit(world["doc1"], a2, "No-Show")
    hist = svc.visits.history(world["pat2"])
    assert hist[0]["status"] == "No-Show"


@pytest.mark.parametrize("outcome", ["Cancelled", "Booked", "done", ""])
def test_tc05_4_invalid_outcome_rejected(svc, world, two_booked, outcome):
    with pytest.raises(ValidationError):
        svc.visits.record_visit(world["doc1"], two_booked[0], outcome)


def test_tc05_5_visit_cannot_be_recorded_twice(svc, world, two_booked):
    svc.visits.record_visit(world["doc1"], two_booked[0], "Completed")
    with pytest.raises(ConflictError):
        svc.visits.record_visit(world["doc1"], two_booked[0], "No-Show")


def test_tc05_6_other_doctor_cannot_record_visit(svc, world, two_booked):
    with pytest.raises(PermissionDenied):
        svc.visits.record_visit(world["doc2"], two_booked[0], "Completed")


def test_tc05_7_patient_sees_only_own_history(svc, world, two_booked):
    a1, a2 = two_booked
    svc.visits.record_visit(world["doc1"], a1, "Completed", "Note for Ahmad")
    svc.visits.record_visit(world["doc1"], a2, "Completed", "Note for Lina")
    hist = svc.visits.history(world["pat1"])
    assert [h["appointment_id"] for h in hist] == [a1]
    assert hist[0]["visit_notes"] == "Note for Ahmad"


def test_tc05_8_only_doctors_record_and_only_patients_view_history(svc, world, two_booked):
    with pytest.raises(PermissionDenied):
        svc.visits.record_visit(world["admin"], two_booked[0], "Completed")
    with pytest.raises(PermissionDenied):
        svc.visits.history(world["admin"])
