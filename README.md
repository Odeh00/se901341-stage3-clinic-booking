# Mini Medical Clinic Appointment Booking System — Final Release (MVP)

**Course:** Software Engineering (901341) · Al al-Bayt University · First Semester 2026/2027 · Section **S1**
**Team:** Succession · **Approved idea:** #2 (Healthcare)
**Stage:** 4 — Final Release (no defense) · builds on Stage 1 (Mini-SRS), Stage 2 (design) and Stage 3 (CRUD + tests)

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
└── tests/                      # pytest: TC-01 … TC-05, web access, Stage 4 polish (94 tests)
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

## Quick User Guide

Start the app (`python run.py`), open <http://127.0.0.1:5000> and log in with one of the demo accounts below. Each role lands on its own home page and only sees its own menu.

| Role | Home page after login | Can do |
|------|-----------------------|--------|
| **Patient** | Book | Register, search free slots, book, reschedule / cancel own appointments, view own visit history |
| **Doctor** | Today's Visits | Manage own time slots, see the day's appointments, record Completed / No-Show with notes |
| **Admin** (reception) | Time Slots | Manage every doctor's slots, see and change all appointments, view the summary report |

### 1. Sign in (FR-1)
1. Open the login page, enter e-mail and password, press **Log in**.
2. New patients press **Create an account**, fill name, e-mail, phone, password (8+ characters) and press **Create account**.

### 2. Search and book (FR-2, FR-3) — Patient
1. On **Book**, choose a **Specialty** and/or **Date**, press **Search**.
2. Press **Book** next to a free slot and confirm.
3. The confirmation page shows your **booking reference number** (e.g. `#12`).

### 3. Reschedule or cancel (FR-4) — Patient or Admin
1. Open **My Appointments** (admin: **Appointments**).
2. **Reschedule** → pick a new free slot of the same doctor → **Move appointment**.
3. **Cancel** → confirm. The slot becomes free for other patients.
4. Allowed only while the appointment is *Booked* and **at least 2 hours** before it starts.

### 4. Manage slots and record visits (FR-2, FR-5) — Doctor / Admin
1. **Time Slots**: enter date, start and end time → **Add slot**. Use **Edit** / **Delete** on free slots (booked slots are locked).
2. Doctor — **Today's Visits**: choose a day, write notes, press **Completed** or **No-Show**.
3. Patient — **Visit History** shows the outcome and the doctor's notes.

### 5. Reports (FR-5) — Admin
Open **Reports** to see today's appointments, free / booked upcoming slots, appointments by status and per doctor. Numbers are read live from the database.

### Messages you will see

| Situation | Message |
|-----------|---------|
| ✅ Logged in | "Welcome, *name*!" |
| ✅ Account created | "Account created. You can log in now." |
| ✅ Slot added / updated / deleted | "Time slot added." · "Time slot updated." · "Time slot deleted." |
| ✅ Booked | "Appointment booked" + reference number |
| ✅ Cancelled / moved | "Appointment #N cancelled. The time slot is free again." · "Appointment #N moved to the new time." |
| ✅ Visit saved | "Visit recorded." |
| ❌ Wrong login | "Invalid e-mail or password." |
| ❌ Already registered | "This e-mail is already registered." / "This phone number is already registered." |
| ❌ Bad input | e.g. "Password must be 8–128 characters.", "Full name must be 3–100 characters." |
| ❌ Overlapping slot | "This slot overlaps an existing slot (09:00–09:30)." |
| ❌ Slot taken by someone else | "Sorry, this time slot has just been booked. Please choose another one." |
| ❌ Too late to change | "Changes are allowed only up to 2 hours before the appointment." |
| ❌ Booked slot edit / delete | "A booked slot cannot be changed." / "A booked slot cannot be deleted." |
| ⛔ Wrong role | Error 403 — "You do not have permission to open this page." |
| ⛔ Not logged in | "Please log in first." |
| ⚠️ Unknown page | Error 404 — "This page does not exist. Use the menu to continue." |

---

## How to run the tests

```bash
python -m pytest -v
```

Each test uses its own empty database and a fixed "current time", so results are repeatable. Current result: **94 passed**.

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

## Stage 4 final polish

- Input length limits in Tier-2 match the database column sizes (name ≤ 100, e-mail ≤ 120, password 8–128, specialty ≤ 80).
- `schema.sql` CHECK constraints refuse invalid names, e-mails, phones and over-long visit notes even if the services are bypassed.
- Friendly 400 / 404 pages inside the clinic layout instead of the default server pages.
- Quick User Guide added (above). Tests: `tests/test_stage4_polish.py`.

## Scope

MVP only, as approved in Stage 1: no online payment, prescriptions, SMS/e-mail notifications, multiple branches or mobile apps.
