"""FR-5 — Record visit (UC-5 «extend» Mark No-Show) and View visit history (UC-6).

Rules:
  * the doctor sees their appointments for a day and records the outcome
  * outcome is Completed or No-Show; notes are saved with the appointment
  * patients can only see their own visits; visit notes are visible only to
    the treating doctor and that patient (NFR-3)
"""
from .common import now_or, parse_date, require_role
from .errors import ConflictError, NotFound, PermissionDenied, ValidationError

OUTCOMES = ("Completed", "No-Show")
MAX_NOTES = 2000


class VisitService:
    def __init__(self, db):
        self.db = db

    # ---- Read: doctor's day list ------------------------------------------
    def day_appointments(self, actor, day=None, now=None):
        require_role(actor, "doctor")
        day = parse_date(day).isoformat() if day else now_or(now).date().isoformat()
        return self.db.query_all(
            "SELECT a.appointment_id, a.status, a.visit_notes, t.slot_date, t.start_time, t.end_time, "
            "u.full_name AS patient_name, u.phone AS patient_phone "
            "FROM Appointments a JOIN TimeSlots t ON t.slot_id = a.slot_id "
            "JOIN Users u ON u.user_id = a.patient_id "
            "WHERE t.doctor_id = ? AND t.slot_date = ? AND a.status <> 'Cancelled' "
            "ORDER BY t.start_time",
            (actor["doctor_id"], day),
        )

    # ---- Update: record the visit outcome ---------------------------------
    def record_visit(self, actor, appointment_id, outcome, notes=""):
        require_role(actor, "doctor")
        if outcome not in OUTCOMES:
            raise ValidationError("Outcome must be Completed or No-Show.")
        notes = (notes or "").strip()
        if len(notes) > MAX_NOTES:
            raise ValidationError(f"Visit notes must be at most {MAX_NOTES} characters.")
        appt = self.db.query_one(
            "SELECT a.appointment_id, a.status, t.doctor_id FROM Appointments a "
            "JOIN TimeSlots t ON t.slot_id = a.slot_id WHERE a.appointment_id = ?",
            (appointment_id,),
        )
        if not appt:
            raise NotFound("Appointment not found.")
        if appt["doctor_id"] != actor["doctor_id"]:
            raise PermissionDenied("You can only record visits for your own appointments.")
        if appt["status"] != "Booked":
            raise ConflictError(f"This appointment is already {appt['status']}.")
        self.db.execute(
            "UPDATE Appointments SET status = ?, visit_notes = ? WHERE appointment_id = ?",
            (outcome, notes or None, appointment_id),
        )

    # ---- Read: patient's own visit history (UC-6) -------------------------
    def history(self, actor):
        require_role(actor, "patient")
        return self.db.query_all(
            "SELECT a.appointment_id, a.status, a.visit_notes, t.slot_date, t.start_time, "
            "du.full_name AS doctor_name, d.specialty "
            "FROM Appointments a JOIN TimeSlots t ON t.slot_id = a.slot_id "
            "JOIN Doctors d ON d.doctor_id = t.doctor_id JOIN Users du ON du.user_id = d.user_id "
            "WHERE a.patient_id = ? AND a.status IN ('Completed', 'No-Show') "
            "ORDER BY t.slot_date DESC, t.start_time DESC",
            (actor["user_id"],),
        )
