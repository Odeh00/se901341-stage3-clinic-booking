"""FR-3 — Book an appointment (UC-3 «include» View Available Slots). Actor: Patient.

Rules:
  * only future, free slots are shown
  * one slot holds only one active appointment (no double booking — NFR-4)
  * after booking the slot becomes unavailable and the status is Booked
  * the patient receives a booking reference number (appointment_id)
"""
import sqlite3

from .common import now_or, parse_date, require_role
from .errors import ConflictError, NotFound, ValidationError

SLOT_START_SQL = "(t.slot_date || ' ' || t.start_time)"


class BookingService:
    def __init__(self, db):
        self.db = db

    # ---- Read: View Available Slots (included use case) ------------------
    def list_available_slots(self, specialty=None, doctor_id=None, slot_date=None, now=None):
        now = now_or(now)
        sql = (
            "SELECT t.slot_id, t.slot_date, t.start_time, t.end_time, t.doctor_id, "
            "u.full_name AS doctor_name, d.specialty "
            "FROM TimeSlots t JOIN Doctors d ON d.doctor_id = t.doctor_id "
            "JOIN Users u ON u.user_id = d.user_id "
            f"WHERE t.is_available = 1 AND {SLOT_START_SQL} > ?"
        )
        params = [now.strftime("%Y-%m-%d %H:%M")]
        if specialty:
            sql += " AND d.specialty = ?"
            params.append(specialty)
        if doctor_id:
            sql += " AND t.doctor_id = ?"
            params.append(int(doctor_id))
        if slot_date:
            sql += " AND t.slot_date = ?"
            params.append(parse_date(slot_date).isoformat())
        sql += " ORDER BY t.slot_date, t.start_time"
        return self.db.query_all(sql, params)

    def list_specialties(self):
        return [r["specialty"] for r in self.db.query_all(
            "SELECT DISTINCT specialty FROM Doctors ORDER BY specialty")]

    # ---- Create: Book Appointment ----------------------------------------
    def book(self, actor, slot_id, now=None):
        require_role(actor, "patient")
        if not slot_id:
            raise ValidationError("Please choose a time slot.")
        now_s = now_or(now).strftime("%Y-%m-%d %H:%M")
        try:
            with self.db.transaction() as conn:
                # 1) verify that the slot exists, is free and in the future
                slot = conn.execute(
                    f"SELECT t.slot_id, t.is_available, {SLOT_START_SQL} AS starts "
                    "FROM TimeSlots t WHERE t.slot_id = ?",
                    (slot_id,),
                ).fetchone()
                if not slot:
                    raise NotFound("Time slot not found.")
                if not slot["is_available"]:
                    raise ConflictError("Sorry, this time slot has just been booked. Please choose another one.")
                if slot["starts"] <= now_s:
                    raise ConflictError("This time slot is in the past.")
                # 2) create the appointment with status Booked
                cur = conn.execute(
                    "INSERT INTO Appointments (patient_id, slot_id, status) VALUES (?, ?, 'Booked')",
                    (actor["user_id"], slot_id),
                )
                # 3) mark the slot unavailable
                conn.execute("UPDATE TimeSlots SET is_available = 0 WHERE slot_id = ?", (slot_id,))
                reference = cur.lastrowid
        except sqlite3.IntegrityError:
            # partial UNIQUE index caught a concurrent double booking (NFR-4)
            raise ConflictError("Sorry, this time slot has just been booked. Please choose another one.")
        # 4) return the booking reference number
        return reference
