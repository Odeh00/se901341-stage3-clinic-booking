"""Create a fresh demo database with sample accounts and time slots.

Usage:  python -m src.data.seed            (creates clinic.db)
"""
import sys
from datetime import date, timedelta
from pathlib import Path

from src.data.db import Database
from src.services import Services

DEMO_PASSWORD = {"admin": "Admin@1234", "doctor": "Doctor@1234", "patient": "Patient@1234"}


def seed(db_path="clinic.db"):
    path = Path(db_path)
    if path.exists():
        path.unlink()
    db = Database(path)
    db.init_schema()
    s = Services(db)

    s.auth.create_admin("Clinic Reception", "admin@clinic.jo", "0790000001", DEMO_PASSWORD["admin"])
    _, sara = s.auth.create_doctor("Dr. Sara Haddad", "sara@clinic.jo", "0790000002",
                                   DEMO_PASSWORD["doctor"], "General Practice")
    _, omar = s.auth.create_doctor("Dr. Omar Khatib", "omar@clinic.jo", "0790000003",
                                   DEMO_PASSWORD["doctor"], "Pediatrics")
    s.auth.register_patient("Ahmad Saleh", "ahmad@example.com", "0791111111", DEMO_PASSWORD["patient"])

    admin = {"role": "admin", "user_id": 1}
    today = date.today()
    for day_offset in (0, 1, 2, 3):
        d = (today + timedelta(days=day_offset)).isoformat()
        for doctor_id in (sara, omar):
            for start, end in (("09:00", "09:30"), ("09:30", "10:00"), ("10:00", "10:30"),
                               ("11:00", "11:30"), ("16:00", "16:30"), ("23:00", "23:30")):
                try:
                    s.slots.create_slot(admin, d, start, end, doctor_id=doctor_id)
                except Exception:
                    pass  # today's past times are rejected by the "future slot" rule
    return db


if __name__ == "__main__":
    target = sys.argv[1] if len(sys.argv) > 1 else "clinic.db"
    seed(target)
    print(f"Demo database created: {target}")
    for role, pw in DEMO_PASSWORD.items():
        print(f"  {role:8s} password: {pw}")
