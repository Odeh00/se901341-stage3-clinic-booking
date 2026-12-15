"""FR-1 — Registration and log-in (UC-1).

Rules (Stage 1 / Stage 2):
  * e-mail and phone must be unique
  * password of at least 8 characters, stored only as a salted hash (NFR-3)
  * after log-in each role is sent to its own main page
"""
import re
import sqlite3

from werkzeug.security import check_password_hash, generate_password_hash

from .errors import AuthError, ConflictError, ValidationError

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PHONE_RE = re.compile(r"^\+?[0-9]{9,15}$")
MIN_PASSWORD = 8

HOME_PAGE = {"patient": "book", "doctor": "visits", "admin": "slots"}


class AuthService:
    def __init__(self, db):
        self.db = db

    # ---- Create ---------------------------------------------------------
    def register_patient(self, full_name, email, phone, password):
        return self._create_user(full_name, email, phone, password, "patient")

    def _create_user(self, full_name, email, phone, password, role):
        full_name = (full_name or "").strip()
        email = (email or "").strip().lower()
        phone = (phone or "").strip().replace(" ", "")

        if len(full_name) < 3:
            raise ValidationError("Full name must be at least 3 characters.")
        if not EMAIL_RE.match(email):
            raise ValidationError("Please enter a valid e-mail address.")
        if not PHONE_RE.match(phone):
            raise ValidationError("Phone must contain 9–15 digits (optionally starting with +).")
        if len(password or "") < MIN_PASSWORD:
            raise ValidationError(f"Password must be at least {MIN_PASSWORD} characters.")

        if self.db.query_one("SELECT 1 FROM Users WHERE email = ?", (email,)):
            raise ConflictError("This e-mail is already registered.")
        if self.db.query_one("SELECT 1 FROM Users WHERE phone = ?", (phone,)):
            raise ConflictError("This phone number is already registered.")

        try:
            user_id, _ = self.db.execute(
                "INSERT INTO Users (full_name, email, phone, password_hash, role) "
                "VALUES (?, ?, ?, ?, ?)",
                (full_name, email, phone, generate_password_hash(password), role),
            )
        except sqlite3.IntegrityError:  # race with another registration
            raise ConflictError("E-mail or phone is already registered.")
        return user_id

    def create_doctor(self, full_name, email, phone, password, specialty):
        """Used by the seed script to create doctor accounts + Doctors profile."""
        specialty = (specialty or "").strip()
        if not specialty:
            raise ValidationError("Specialty is required.")
        user_id = self._create_user(full_name, email, phone, password, "doctor")
        doctor_id, _ = self.db.execute(
            "INSERT INTO Doctors (user_id, specialty) VALUES (?, ?)", (user_id, specialty)
        )
        return user_id, doctor_id

    def create_admin(self, full_name, email, phone, password):
        return self._create_user(full_name, email, phone, password, "admin")

    # ---- Read (log in) --------------------------------------------------
    def login(self, email, password):
        email = (email or "").strip().lower()
        user = self.db.query_one(
            "SELECT u.user_id, u.full_name, u.email, u.role, u.password_hash, d.doctor_id "
            "FROM Users u LEFT JOIN Doctors d ON d.user_id = u.user_id WHERE u.email = ?",
            (email,),
        )
        if not user or not check_password_hash(user["password_hash"], password or ""):
            # Same message for unknown e-mail and wrong password (no account enumeration)
            raise AuthError("Invalid e-mail or password.")
        user.pop("password_hash")
        return user

    def get_user(self, user_id):
        return self.db.query_one(
            "SELECT u.user_id, u.full_name, u.email, u.phone, u.role, d.doctor_id "
            "FROM Users u LEFT JOIN Doctors d ON d.user_id = u.user_id WHERE u.user_id = ?",
            (user_id,),
        )

    # ---- Update ---------------------------------------------------------
    def update_profile(self, actor, full_name, phone):
        full_name = (full_name or "").strip()
        phone = (phone or "").strip().replace(" ", "")
        if len(full_name) < 3:
            raise ValidationError("Full name must be at least 3 characters.")
        if not PHONE_RE.match(phone):
            raise ValidationError("Phone must contain 9–15 digits (optionally starting with +).")
        clash = self.db.query_one(
            "SELECT 1 FROM Users WHERE phone = ? AND user_id <> ?", (phone, actor["user_id"])
        )
        if clash:
            raise ConflictError("This phone number is already registered.")
        self.db.execute(
            "UPDATE Users SET full_name = ?, phone = ? WHERE user_id = ?",
            (full_name, phone, actor["user_id"]),
        )

    @staticmethod
    def home_page_for(role):
        return HOME_PAGE[role]
