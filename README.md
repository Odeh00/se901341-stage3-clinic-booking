# Mini Medical Clinic Appointment Booking System — Stage 3 MVP

**Course:** Software Engineering (901341) · Al al-Bayt University · First Semester 2026/2027 · Section **S1**
**Team:** Succession · **Approved idea:** #2 (Healthcare)
**Stage:** 3 — Software Implementation and Testing (CRUD, Testing & GitHub)

A web application that lets **patients** book, reschedule and cancel clinic appointments online, lets **doctors** manage their time slots and record each visit, and lets the **clinic admin** manage slots and appointments from one place.

![Use case diagram](use_case_diagram.png)

---

## Team

| # | Name | ID | Role |
|---|------|----|------|
| 1 | Mohammad Jamal Bader Odeh (Leader) | 2300908149 | Analysis & use cases + Frontend UI |
| 2 | Laith Firas Ali Al-Asafra | 2350908002 | Backend CRUD & business logic |
| 3 | Omar Ibrahim Mohammad Al-Azzam | 2350908021 | Testing, QA & documentation |
| 4 | Abdulrahman Mazen Mahmoud Thawabi | 2200901264 | Architecture & database (ER) |

## Technology stack (3-tier)

| Tier | Technology | Folder |
|------|-----------|--------|
| Tier-1 Presentation | HTML / CSS (Jinja templates), responsive | `src/web/` |
| Tier-2 Business logic | Python 3.10+ · Flask | `src/services/` |
| Tier-3 Data | SQLite (4 tables) | `database/schema.sql`, `src/data/` |

The web tier only calls the services; the services are the only code that runs SQL. Every query uses `?` placeholders (prepared statements).

## Project structure

```text
├── README.md
├── requirements.txt
├── run.py                      # start the web app
├── use_case_diagram.png
├── database/
│   └── schema.sql              # 4 tables + constraints (Tier-3)
├── src/
│   ├── data/
│   │   ├── db.py               # connection + transactions
│   │   └── seed.py             # demo data
│   ├── services/               # Tier-2: one service per FR
│   │   ├── auth_service.py         FR-1  Registration & login
│   │   ├── slot_service.py         FR-2  Doctor time slots
│   │   ├── booking_service.py      FR-3  Book appointment
│   │   ├── appointment_service.py  FR-4  Modify / cancel
│   │   ├── visit_service.py        FR-5  Visit log & history
│   │   ├── report_service.py       FR-5  Admin summary report
│   │   ├── common.py               role guard, date/time helpers
│   │   └── errors.py
│   └── web/                    # Tier-1: Flask routes + 5 screens (UI-1 … UI-5) + admin report
│       ├── app.py
│       ├── templates/
│       └── static/style.css
└── tests/                      # pytest unit tests TC-01 … TC-05 + web access tests
```

## How to run

```bash
git clone <this-repo-url>
cd <repo-folder>
python -m venv venv
# Windows: venv\Scripts\activate      macOS/Linux: source venv/bin/activate
pip install -r requirements.txt

python run.py          # creates clinic.db with demo data on first run
# open http://127.0.0.1:5000
```

To reset the demo data: `python -m src.data.seed`

### Demo accounts

| Role | E-mail | Password |
|------|--------|----------|
| Admin | admin@clinic.jo | Admin@1234 |
| Doctor | sara@clinic.jo / omar@clinic.jo | Doctor@1234 |
| Patient | ahmad@example.com | Patient@1234 |

New patients can also register from the login page.

## How to run the tests

```bash
python -m pytest -v
```

Each test uses its own empty database and a fixed "current time", so results are repeatable.

## Requirements → code → tests

| FR | Screen | Service (Tier-2) | Tables | Tests |
|----|--------|------------------|--------|-------|
| FR-1 Registration & login | UI-1 `/login`, `/register` | `auth_service.py` | Users | `test_tc01_auth.py`, `test_web_access.py` |
| FR-2 Doctor time slots | UI-2 `/slots` | `slot_service.py` | TimeSlots, Doctors | `test_tc02_slots.py` |
| FR-3 Book appointment | UI-3 `/book` | `booking_service.py` | TimeSlots, Appointments | `test_tc03_booking.py` |
| FR-4 Modify / cancel | UI-4 `/appointments` | `appointment_service.py` | Appointments, TimeSlots | `test_tc04_modify_cancel.py` |
| FR-5 Visit log & history | UI-5 `/visits`, `/history` | `visit_service.py` | Appointments | `test_tc05_visits.py` |
| FR-5 Admin summary report | `/reports` | `report_service.py` | all 4 tables (read-only) | `test_tc05_reports.py` |

### Business rules implemented

- **No double booking (NFR-4):** booking runs in one `BEGIN IMMEDIATE` transaction, and a partial unique index `UNIQUE(slot_id) WHERE status <> 'Cancelled'` blocks a second active appointment at database level.
- **No overlapping slots (FR-2):** checked in `SlotService`, plus `UNIQUE(doctor_id, slot_date, start_time)`.
- **A booked slot cannot be edited or deleted (FR-2).**
- **2-hour limit (FR-4):** reschedule or cancel is allowed only while the appointment is at least 2 hours away.
- **Unique e-mail and phone, password ≥ 8 characters (FR-1).**

### Non-functional requirements

| NFR | How the code meets it |
|-----|-----------------------|
| NFR-1 Usability | 5 simple responsive screens, confirmation prompts, clear green/red messages; booking = filter → Book → confirm |
| NFR-2 Performance | Indexed lookups (`ix_slots_doctor_date`, `ix_appointments_patient`), single query per list, no loops over the database |
| NFR-3 Security | Salted password hashes (Werkzeug), role checks in every service + route (403), patients see only their own data, visit notes hidden from admin, parameterised SQL, CSRF token on every form, session expires after 30 min idle |
| NFR-4 Reliability | Transactions with rollback, partial unique index, foreign keys `ON DELETE RESTRICT`, CHECK constraints |

## Scope

MVP only, as approved in Stage 1: no online payment, prescriptions, SMS/e-mail notifications, multiple branches or mobile apps.
