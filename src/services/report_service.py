"""FR-5 (Admin) — operational summary report for the clinic admin.

Read-only counts taken straight from the database, so the report always
reflects the current records. Visit notes are never included (NFR-3).
"""
from .common import now_or, require_role

STATUSES = ("Booked", "Completed", "No-Show", "Cancelled")


class ReportService:
    def __init__(self, db):
        self.db = db

    def summary(self, actor, now=None):
        require_role(actor, "admin")
        now_s = now_or(now).strftime("%Y-%m-%d %H:%M")
        today = now_s[:10]

        by_status = {s: 0 for s in STATUSES}
        for row in self.db.query_all("SELECT status, COUNT(*) AS n FROM Appointments GROUP BY status"):
            by_status[row["status"]] = row["n"]

        slots = self.db.query_one(
            "SELECT "
            " SUM(CASE WHEN is_available = 1 THEN 1 ELSE 0 END) AS free, "
            " SUM(CASE WHEN is_available = 0 THEN 1 ELSE 0 END) AS booked "
            "FROM TimeSlots WHERE (slot_date || ' ' || start_time) > ?",
            (now_s,),
        )

        per_doctor = self.db.query_all(
            "SELECT u.full_name AS doctor_name, d.specialty, "
            " SUM(CASE WHEN a.status = 'Booked' THEN 1 ELSE 0 END) AS booked, "
            " SUM(CASE WHEN a.status = 'Completed' THEN 1 ELSE 0 END) AS completed, "
            " SUM(CASE WHEN a.status = 'No-Show' THEN 1 ELSE 0 END) AS no_show, "
            " SUM(CASE WHEN a.status = 'Cancelled' THEN 1 ELSE 0 END) AS cancelled "
            "FROM Doctors d JOIN Users u ON u.user_id = d.user_id "
            "LEFT JOIN TimeSlots t ON t.doctor_id = d.doctor_id "
            "LEFT JOIN Appointments a ON a.slot_id = t.slot_id "
            "GROUP BY d.doctor_id ORDER BY u.full_name"
        )
        for r in per_doctor:
            for k in ("booked", "completed", "no_show", "cancelled"):
                r[k] = r[k] or 0

        today_count = self.db.query_one(
            "SELECT COUNT(*) AS n FROM Appointments a JOIN TimeSlots t ON t.slot_id = a.slot_id "
            "WHERE t.slot_date = ? AND a.status <> 'Cancelled'",
            (today,),
        )["n"]

        patients = self.db.query_one("SELECT COUNT(*) AS n FROM Users WHERE role = 'patient'")["n"]

        return {
            "by_status": by_status,
            "total_appointments": sum(by_status.values()),
            "free_future_slots": slots["free"] or 0,
            "booked_future_slots": slots["booked"] or 0,
            "today_appointments": today_count,
            "patients": patients,
            "per_doctor": per_doctor,
        }
