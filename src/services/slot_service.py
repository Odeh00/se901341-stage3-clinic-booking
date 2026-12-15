"""FR-2 — Manage doctor time slots (UC-2). Actors: Doctor, Clinic Admin.

Rules:
  * a slot has a doctor, date, start and end time (end > start)
  * slots of the same doctor must not overlap
  * a booked slot cannot be updated or deleted
  * a doctor manages only their own slots; the admin manages any doctor's slots
"""
import sqlite3
from datetime import datetime

from .common import now_or, parse_date, parse_time, require_role
from .errors import ConflictError, NotFound, PermissionDenied, ValidationError

ACTIVE = "status <> 'Cancelled'"


class SlotService:
    def __init__(self, db):
        self.db = db

    # ---- helpers --------------------------------------------------------
    def _resolve_doctor(self, actor, doctor_id):
        require_role(actor, "doctor", "admin")
        if actor["role"] == "doctor":
            if doctor_id is not None and int(doctor_id) != actor["doctor_id"]:
                raise PermissionDenied("Doctors can only manage their own time slots.")
            return actor["doctor_id"]
        if doctor_id in (None, ""):
            raise ValidationError("Please choose a doctor.")
        if not self.db.query_one("SELECT 1 FROM Doctors WHERE doctor_id = ?", (doctor_id,)):
            raise NotFound("Doctor not found.")
        return int(doctor_id)

    def _validate(self, slot_date, start_time, end_time, now):
        d, s, e = parse_date(slot_date), parse_time(start_time), parse_time(end_time)
        if e <= s:
            raise ValidationError("End time must be after start time.")
        if datetime.combine(d, s) <= now:
            raise ValidationError("A time slot must be in the future.")
        return d.isoformat(), s.strftime("%H:%M"), e.strftime("%H:%M")

    def _check_overlap(self, doctor_id, slot_date, start, end, exclude_id=None):
        clash = self.db.query_one(
            "SELECT slot_id, start_time, end_time FROM TimeSlots "
            "WHERE doctor_id = ? AND slot_date = ? AND start_time < ? AND end_time > ? "
            "AND slot_id <> ?",
            (doctor_id, slot_date, end, start, exclude_id or -1),
        )
        if clash:
            raise ConflictError(
                f"This slot overlaps an existing slot ({clash['start_time']}–{clash['end_time']})."
            )

    def _owned_slot(self, actor, slot_id):
        require_role(actor, "doctor", "admin")
        slot = self.get_slot(slot_id)
        if actor["role"] == "doctor" and slot["doctor_id"] != actor["doctor_id"]:
            raise PermissionDenied("Doctors can only manage their own time slots.")
        return slot

    def _has_active_appointment(self, slot_id):
        return self.db.query_one(
            f"SELECT 1 FROM Appointments WHERE slot_id = ? AND {ACTIVE}", (slot_id,)
        ) is not None

    # ---- Create ---------------------------------------------------------
    def create_slot(self, actor, slot_date, start_time, end_time, doctor_id=None, now=None):
        doctor_id = self._resolve_doctor(actor, doctor_id)
        d, s, e = self._validate(slot_date, start_time, end_time, now_or(now))
        self._check_overlap(doctor_id, d, s, e)
        try:
            slot_id, _ = self.db.execute(
                "INSERT INTO TimeSlots (doctor_id, slot_date, start_time, end_time, is_available) "
                "VALUES (?, ?, ?, ?, 1)",
                (doctor_id, d, s, e),
            )
        except sqlite3.IntegrityError:
            raise ConflictError("A slot already starts at this time for this doctor.")
        return slot_id

    # ---- Read -----------------------------------------------------------
    def get_slot(self, slot_id):
        slot = self.db.query_one("SELECT * FROM TimeSlots WHERE slot_id = ?", (slot_id,))
        if not slot:
            raise NotFound("Time slot not found.")
        return slot

    def list_slots(self, actor, doctor_id=None):
        require_role(actor, "doctor", "admin")
        if actor["role"] == "doctor":
            doctor_id = actor["doctor_id"]
        sql = (
            "SELECT t.*, u.full_name AS doctor_name, d.specialty "
            "FROM TimeSlots t JOIN Doctors d ON d.doctor_id = t.doctor_id "
            "JOIN Users u ON u.user_id = d.user_id"
        )
        params = ()
        if doctor_id:
            sql += " WHERE t.doctor_id = ?"
            params = (doctor_id,)
        return self.db.query_all(sql + " ORDER BY t.slot_date, t.start_time", params)

    def list_doctors(self):
        return self.db.query_all(
            "SELECT d.doctor_id, d.specialty, u.full_name FROM Doctors d "
            "JOIN Users u ON u.user_id = d.user_id ORDER BY u.full_name"
        )

    # ---- Update ---------------------------------------------------------
    def update_slot(self, actor, slot_id, slot_date, start_time, end_time, now=None):
        slot = self._owned_slot(actor, slot_id)
        if self._has_active_appointment(slot_id):
            raise ConflictError("A booked slot cannot be changed.")
        d, s, e = self._validate(slot_date, start_time, end_time, now_or(now))
        self._check_overlap(slot["doctor_id"], d, s, e, exclude_id=slot_id)
        try:
            self.db.execute(
                "UPDATE TimeSlots SET slot_date = ?, start_time = ?, end_time = ? WHERE slot_id = ?",
                (d, s, e, slot_id),
            )
        except sqlite3.IntegrityError:
            raise ConflictError("A slot already starts at this time for this doctor.")

    # ---- Delete ---------------------------------------------------------
    def delete_slot(self, actor, slot_id):
        self._owned_slot(actor, slot_id)
        with self.db.transaction() as conn:
            active = conn.execute(
                f"SELECT 1 FROM Appointments WHERE slot_id = ? AND {ACTIVE}", (slot_id,)
            ).fetchone()
            if active:
                raise ConflictError("A booked slot cannot be deleted.")
            # Only cancelled appointments can still point at this slot; they hold no visit data.
            conn.execute(
                "DELETE FROM Appointments WHERE slot_id = ? AND status = 'Cancelled'", (slot_id,)
            )
            conn.execute("DELETE FROM TimeSlots WHERE slot_id = ?", (slot_id,))
