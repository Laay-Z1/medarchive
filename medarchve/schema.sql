-- Схема базы данных приложения «МедАрхив».
-- Основные таблицы по техническому заданию и служебные таблицы приложения.
-- Идентификаторы английские, соответствие полям ТЗ описано в README.

CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    login         TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    full_name     TEXT NOT NULL,
    birth_date    TEXT,
    phone         TEXT,
    created_at    TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS doctors (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name      TEXT NOT NULL,
    specialization TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS medications (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT NOT NULL,
    description TEXT
);

CREATE TABLE IF NOT EXISTS visits (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id         INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    doctor_id       INTEGER NOT NULL REFERENCES doctors(id) ON DELETE RESTRICT,
    visit_date      TEXT,
    conclusion      TEXT,
    recommendations TEXT
);

CREATE TABLE IF NOT EXISTS diagnoses (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id      INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    visit_id     INTEGER REFERENCES visits(id) ON DELETE CASCADE,
    name         TEXT NOT NULL,
    diagnosed_at TEXT,
    description  TEXT
);

CREATE TABLE IF NOT EXISTS analyses (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id       INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    visit_id      INTEGER REFERENCES visits(id) ON DELETE SET NULL,
    name          TEXT NOT NULL,
    place         TEXT,
    analysis_date TEXT,
    result        TEXT,
    norm          TEXT
);

CREATE TABLE IF NOT EXISTS documents (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    visit_id    INTEGER NOT NULL REFERENCES visits(id) ON DELETE CASCADE,
    doc_type    TEXT NOT NULL,
    uploaded_at TEXT NOT NULL,
    description TEXT,
    file_name   TEXT,
    file_data   BLOB
);

CREATE TABLE IF NOT EXISTS prescriptions (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    visit_id      INTEGER NOT NULL REFERENCES visits(id) ON DELETE CASCADE,
    medication_id INTEGER NOT NULL REFERENCES medications(id) ON DELETE RESTRICT,
    dose          TEXT NOT NULL,
    frequency     TEXT NOT NULL,
    start_date    TEXT NOT NULL,
    end_date      TEXT,
    description   TEXT
);

CREATE TABLE IF NOT EXISTS plan_tasks (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id      INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title        TEXT NOT NULL,
    due_date     TEXT,
    done         INTEGER NOT NULL DEFAULT 0 CHECK (done IN (0, 1)),
    completed_at TEXT
);

CREATE INDEX IF NOT EXISTS idx_visits_user ON visits(user_id);
CREATE INDEX IF NOT EXISTS idx_visits_doctor ON visits(doctor_id);
CREATE INDEX IF NOT EXISTS idx_visits_date ON visits(visit_date);
CREATE INDEX IF NOT EXISTS idx_diagnoses_user ON diagnoses(user_id);
CREATE INDEX IF NOT EXISTS idx_diagnoses_visit ON diagnoses(visit_id);
CREATE INDEX IF NOT EXISTS idx_analyses_user ON analyses(user_id);
CREATE INDEX IF NOT EXISTS idx_analyses_visit ON analyses(visit_id);
CREATE INDEX IF NOT EXISTS idx_documents_visit ON documents(visit_id);
CREATE INDEX IF NOT EXISTS idx_prescriptions_visit ON prescriptions(visit_id);
CREATE INDEX IF NOT EXISTS idx_prescriptions_medication ON prescriptions(medication_id);
CREATE TABLE IF NOT EXISTS intake_log (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    prescription_id INTEGER NOT NULL REFERENCES prescriptions(id) ON DELETE CASCADE,
    intake_date     TEXT NOT NULL,
    slot_time       TEXT NOT NULL,
    taken_at        TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE (prescription_id, intake_date, slot_time)
);

CREATE INDEX IF NOT EXISTS idx_tasks_user ON plan_tasks(user_id);
CREATE INDEX IF NOT EXISTS idx_tasks_due ON plan_tasks(due_date);
CREATE INDEX IF NOT EXISTS idx_intake_prescription ON intake_log(prescription_id);
CREATE INDEX IF NOT EXISTS idx_intake_date ON intake_log(intake_date);
