"""TC-05 (Admin) — FR-5 operational summary report · NFR-3 admin-only access"""
import pytest

from src.services.errors import PermissionDenied
from tests.conftest import NOW


def test_tc05_9_summary_reflects_current_records(svc, world):
    a1 = svc.booking.book(world["pat1"], world["slot_a"], now=NOW)
    a2 = svc.booking.book(world["pat2"], world["slot_b"], now=NOW)
    svc.booking.book(world["pat1"], world["slot_today"], now=NOW)
    svc.visits.record_visit(world["doc1"], a1, "Completed", "ok")
    svc.appointments.cancel(world["pat2"], a2, now=NOW)

    r = svc.reports.summary(world["admin"], now=NOW)
    assert r["by_status"] == {"Booked": 1, "Completed": 1, "No-Show": 0, "Cancelled": 1}
    assert r["total_appointments"] == 3
    assert r["today_appointments"] == 1            # slot_today, still Booked
    assert r["patients"] == 2
    # 4 future slots: slot_a (completed → still taken), slot_b (released), slot_c, slot_today
    assert r["free_future_slots"] == 2 and r["booked_future_slots"] == 2
    sara = next(d for d in r["per_doctor"] if d["doctor_name"] == "Dr. Sara")
    assert (sara["booked"], sara["completed"], sara["cancelled"]) == (1, 1, 1)


def test_tc05_10_report_updates_after_admin_deletes_slot(svc, world):
    before = svc.reports.summary(world["admin"], now=NOW)["free_future_slots"]
    svc.slots.delete_slot(world["admin"], world["slot_c"])
    after = svc.reports.summary(world["admin"], now=NOW)["free_future_slots"]
    assert after == before - 1


def test_tc05_11_report_never_contains_visit_notes(svc, world):
    a1 = svc.booking.book(world["pat1"], world["slot_a"], now=NOW)
    svc.visits.record_visit(world["doc1"], a1, "Completed", "private note")
    assert "private note" not in repr(svc.reports.summary(world["admin"], now=NOW))


@pytest.mark.parametrize("who", ["pat1", "doc1"])
def test_tc05_12_only_admin_can_view_report(svc, world, who):
    with pytest.raises(PermissionDenied):
        svc.reports.summary(world[who], now=NOW)
