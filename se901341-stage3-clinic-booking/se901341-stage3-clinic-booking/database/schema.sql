-- =====================================================================
-- Mini Medical Clinic Appointment Booking System — Stage 3 MVP
-- Tier-3 (Data): SQLite schema — 4 tables, matching the Stage 2 ER diagram
-- Team Succession · Software Engineering (901341) · Section S1
-- =====================================================================

PRAGMA foreign_keys = ON;

-- ---------------------------------------------------------------------
-- Users: every account (patient / doctor / admin)            — FR-1
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS Users (
    user_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name      VARCHAR(100) NOT NULL,
    email          VARCHAR(120) NOT NULL UNIQUE,          -- FR-1: unique e-mail
    phone          VARCHAR(20)  NOT NULL UNIQUE,          -- FR-1: unique phone
    password_hash  VARCHAR(255) NOT NULL,                 -- NFR-3: never plain text
    role           TEXT NOT NULL CHECK (role IN ('patient', 'doctor', 'admin'))
);

-- ---------------------------------------------------------------------
-- Doctors: 1:1 profile for users with role = 'doctor'        — FR-2
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS Doctors (
    doctor_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     INTEGER NOT NULL UNIQUE
                REFERENCES Users(user_id) ON DELETE RESTRICT,
    specialty   VARCHAR(80) NOT NULL
);

-- ---------------------------------------------------------------------
-- TimeSlots: the Resource offered by a doctor                — FR-2, FR-3
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS TimeSlots (
    slot_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    doctor_id     INTEGER NOT NULL
                  REFERENCES Doctors(doctor_id) ON DELETE RESTRICT,
    slot_date     DATE NOT NULL,                          -- 'YYYY-MM-DD' (Stage 1 "date")
    start_time    TIME NOT NULL,                          -- 'HH:MM'
    end_time      TIME NOT NULL,                          -- 'HH:MM'
    is_available  BOOLEAN NOT NULL DEFAULT 1 CHECK (is_available IN (0, 1)),
    CHECK (end_time > start_time),
    UNIQUE (doctor_id, slot_date, start_time)             -- extra guard against overlap (FR-2)
);

-- ---------------------------------------------------------------------
-- Appointments: the Transaction (also holds the visit log)   — FR-3..FR-5
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS Appointments (
    appointment_id  INTEGER PRIMARY KEY AUTOINCREMENT,    -- booking reference number
    patient_id      INTEGER NOT NULL
                    REFERENCES Users(user_id) ON DELETE RESTRICT,
    slot_id         INTEGER NOT NULL
                    REFERENCES TimeSlots(slot_id) ON DELETE RESTRICT,
    status          TEXT NOT NULL DEFAULT 'Booked'
                    CHECK (status IN ('Booked', 'Cancelled', 'Completed', 'No-Show')),
    visit_notes     TEXT,                                 -- NULL until the visit is recorded
    created_at      DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- NFR-4: at most ONE active (non-cancelled) appointment per slot.
-- Partial unique index = database-level guarantee of "no double booking".
CREATE UNIQUE INDEX IF NOT EXISTS ux_one_active_appointment_per_slot
    ON Appointments (slot_id)
    WHERE status <> 'Cancelled';

-- Read-performance indexes for slot search and history (NFR-2)
CREATE INDEX IF NOT EXISTS ix_slots_doctor_date ON TimeSlots (doctor_id, slot_date);
CREATE INDEX IF NOT EXISTS ix_appointments_patient ON Appointments (patient_id);
