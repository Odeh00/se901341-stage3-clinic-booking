"""TC-04 — FR-4 Modify / cancel appointment (UC-4 «include» View My Appointments)"""
from datetime import datetime

import pytest

from src.services.errors import ConflictError, PermissionDenied
from tests.conftest import DAY, NOW


@pytest.fixture
def booked(svc, world):
    return svc.booking.book(world["pat1"], world["slot_a"], now=NOW)


def test_tc04_1_patient_sees_only_own_appointments(svc, world, booked):
    svc.booking.book(world["pat2"], world["slot_b"], now=NOW)
    mine = svc.appointments.list_for_actor(world["pat1"])
    assert [a["appointment_id"] for a in mine] == [booked]


def test_tc04_2_cancel_sets_status_and_releases_slot(svc, world, booked, db):
    svc.appointments.cancel(world["pat1"], booked, now=NOW)
    status = db.query_one("SELECT status FROM Appointments WHERE appointment_id = ?", (booked,))["status"]
    assert status == "Cancelled"
    assert svc.slots.get_slot(world["slot_a"])["is_available"] == 1
    # the released slot can be booked again by someone else
    assert svc.booking.book(world["pat2"], world["slot_a"], now=NOW)


def test_tc04_3_reschedule_moves_to_new_slot_and_swaps_availability(svc, world, booked):
    svc.appointments.reschedule(world["pat1"], booked, world["slot_c"], now=NOW)
    appt = svc.appointments.get(world["pat1"], booked)
    assert appt["slot_id"] == world["slot_c"] and appt["appointment_id"] == booked  # same reference
    assert svc.slots.get_slot(world["slot_a"])["is_available"] == 1
    assert svc.slots.get_slot(world["slot_c"])["is_available"] == 0


@pytest.mark.parametrize("now,allowed", [
    (datetime(2027, 1, 11, 6, 59), True),    # 2h01m before 09:00
    (datetime(2027, 1, 11, 7, 0), True),     # exactly 2h before — boundary allowed
    (datetime(2027, 1, 11, 7, 1), False),    # 1h59m before
    (datetime(2027, 1, 11, 8, 30), False),   # 30 min before
])
def test_tc04_4_two_hour_limit_boundary(svc, world, booked, now, allowed):
    if allowed:
        svc.appointments.cancel(world["pat1"], booked, now=now)
    else:
        with pytest.raises(ConflictError, match="2 hours"):
            svc.appointments.cancel(world["pat1"], booked, now=now)


def test_tc04_5_cannot_reschedule_to_booked_slot(svc, world, booked):
    svc.booking.book(world["pat2"], world["slot_b"], now=NOW)
    with pytest.raises(ConflictError, match="not available"):
        svc.appointments.reschedule(world["pat1"], booked, world["slot_b"], now=NOW)


def test_tc04_6_cannot_change_cancelled_appointment(svc, world, booked):
    svc.appointments.cancel(world["pat1"], booked, now=NOW)
    with pytest.raises(ConflictError, match="Cancelled"):
        svc.appointments.cancel(world["pat1"], booked, now=NOW)


def test_tc04_7_patient_cannot_cancel_someone_elses_appointment(svc, world, booked):
    with pytest.raises(PermissionDenied):
        svc.appointments.cancel(world["pat2"], booked, now=NOW)


def test_tc04_8_admin_can_cancel_on_patients_behalf(svc, world, booked):
    svc.appointments.cancel(world["admin"], booked, now=NOW)
    assert svc.appointments.get(world["admin"], booked)["status"] == "Cancelled"


def test_tc04_9_admin_list_does_not_expose_visit_notes(svc, world, booked):
    rows = svc.appointments.list_for_actor(world["admin"])
    assert rows and all("visit_notes" not in r for r in rows)
