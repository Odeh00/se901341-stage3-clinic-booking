"""FR-4 — Modify / cancel an appointment (UC-4 «include» View My Appointments).
Actors: Patient (own appointments), Clinic Admin (on the patient's behalf).

Rules:
  * allowed only while the appointment is Booked and at least 2 hours before it starts
  * rescheduling moves the appointment to another free future slot (same reference)
  * cancelling sets status Cancelled; the released slot becomes available again
"""
import sqlite3
from datetime import timedelta

from .common import now_or, require_role, slot_start
from .errors import ConflictError, NotFound, PermissionDenied, ValidationError

CHANGE_LIMIT = timedelta(hours=2)

BASE_SELECT = (
    "SELECT a.appointment_id, a.patient_id, a.slot_id, a.status, a.created_at, "
    "t.slot_date, t.start_time, t.end_time, t.doctor_id, "
    "du.full_name AS doctor_name, d.specialty, pu.full_name AS patient_name "
    "FROM Appointments a "
    "JOIN TimeSlots t ON t.slot_id = a.slot_id "
    "JOIN Doctors d ON d.doctor_id = t.doctor_id "
    "JOIN Users du ON du.user_id = d.user_id "
    "JOIN Users pu ON pu.user_id = a.patient_id "
)


class AppointmentService:
    def __init__(self, db):
        self.db = db

    # ---- Read: View My Appointments (included use case) -------------------
    def list_for_actor(self, actor):
        require_role(actor, "patient", "admin")
        if actor["role"] == "patient":
            return self.db.query_all(
                BASE_SELECT + "WHERE a.patient_id = ? ORDER BY t.slot_date DESC, t.start_time DESC",
                (actor["user_id"],),
            )
        # admin: all appointments — visit_notes are deliberately NOT selected (NFR-3)
        return self.db.query_all(BASE_SELECT + "ORDER BY t.slot_date DESC, t.start_time DESC")

    def get(self, actor, appointment_id):
        require_role(actor, "patient", "admin")
        appt = self.db.query_one(BASE_SELECT + "WHERE a.appointment_id = ?", (appointment_id,))
        if not appt:
            raise NotFound("Appointment not found.")
        if actor["role"] == "patient" and appt["patient_id"] != actor["user_id"]:
            raise PermissionDenied("You can only manage your own appointments.")
        return appt

    def _check_changeable(self, appt, now):
        if appt["status"] != "Booked":
            raise ConflictError(f"This appointment is {appt['status']} and can no longer be changed.")
        if slot_start(appt) - now < CHANGE_LIMIT:
            raise ConflictError("Changes are allowed only up to 2 hours before the appointment.")

    # ---- Update: cancel ----------------------------------------------------
    def cancel(self, actor, appointment_id, now=None):
        now = now_or(now)
        appt = self.get(actor, appointment_id)
        self._check_changeable(appt, now)
        with self.db.transaction() as conn:
            conn.execute(
                "UPDATE Appointments SET status = 'Cancelled' WHERE appointment_id = ? AND status = 'Booked'",
                (appointment_id,),
            )
            conn.execute("UPDATE TimeSlots SET is_available = 1 WHERE slot_id = ?", (appt["slot_id"],))

    # ---- Update: reschedule ------------------------------------------------
    def reschedule(self, actor, appointment_id, new_slot_id, now=None):
        now = now_or(now)
        appt = self.get(actor, appointment_id)
        self._check_changeable(appt, now)
        if not new_slot_id:
            raise ValidationError("Please choose a new time slot.")
        if int(new_slot_id) == appt["slot_id"]:
            raise ValidationError("Please choose a different time slot.")
        try:
            with self.db.transaction() as conn:
                new = conn.execute(
                    "SELECT slot_id, slot_date, start_time, is_available FROM TimeSlots WHERE slot_id = ?",
                    (new_slot_id,),
                ).fetchone()
                if not new:
                    raise NotFound("Time slot not found.")
                if not new["is_available"]:
                    raise ConflictError("The new time slot is not available.")
                if slot_start(new) <= now:
                    raise ConflictError("The new time slot is in the past.")
                conn.execute(
                    "UPDATE Appointments SET slot_id = ? WHERE appointment_id = ?",
                    (new_slot_id, appointment_id),
                )
                conn.execute("UPDATE TimeSlots SET is_available = 1 WHERE slot_id = ?", (appt["slot_id"],))
                conn.execute("UPDATE TimeSlots SET is_available = 0 WHERE slot_id = ?", (new_slot_id,))
        except sqlite3.IntegrityError:
            raise ConflictError("The new time slot has just been booked. Please choose another one.")
