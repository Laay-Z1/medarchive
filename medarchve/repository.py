"""Слой доступа к данным приложения «МедАрхив».

Все выборки медицинских записей ограничены текущим пользователем:
наружу отдаются только строки, связанные с его учётной записью.
"""

from __future__ import annotations

import re
import sqlite3
from datetime import date, datetime

from . import validators
from .validators import ValidationError

ACTIVE = "active"
PLANNED = "planned"
COMPLETED = "completed"

INTAKE_TAKEN = "taken"
INTAKE_DUE = "due"
INTAKE_MISSED = "missed"
INTAKE_UPCOMING = "upcoming"

# Время приёма по умолчанию для типичной кратности.
INTAKE_SLOTS = {
    1: ("09:00",),
    2: ("09:00", "21:00"),
    3: ("09:00", "15:00", "21:00"),
    4: ("09:00", "13:00", "17:00", "21:00"),
}

_TIME_RE = re.compile(r"\b([01]?\d|2[0-3]):([0-5]\d)\b")
_COUNT_RE = re.compile(r"(\d+)\s*(?:раз|раза|р\b)", re.IGNORECASE)
_SLOT_RE = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")

# Сколько времени даётся на приём, прежде чем он считается пропущенным.
DUE_WINDOW_MINUTES = 120


class RepositoryError(RuntimeError):
    """Ошибка операции с данными, текст показывается пользователю."""


class NotFoundError(RepositoryError):
    """Запись не найдена или принадлежит другому пользователю."""


# ---------------------------------------------------------------------------
# Вспомогательные проверки
# ---------------------------------------------------------------------------


def _require_row(row: sqlite3.Row | None, message: str) -> sqlite3.Row:
    if row is None:
        raise NotFoundError(message)
    return row


def _own_visit(conn: sqlite3.Connection, user_id: int, visit_id: int | None) -> sqlite3.Row | None:
    if visit_id is None:
        return None
    return _require_row(
        conn.execute(
            "SELECT * FROM visits WHERE id = ? AND user_id = ?", (visit_id, user_id)
        ).fetchone(),
        "Посещение не найдено.",
    )


def _visit_id_or_none(value: int | None) -> int | None:
    return int(value) if value else None


def _doctor_exists(conn: sqlite3.Connection, doctor_id: int) -> None:
    _require_row(
        conn.execute("SELECT id FROM doctors WHERE id = ?", (doctor_id,)).fetchone(),
        "Врач не найден.",
    )


def _medication_exists(conn: sqlite3.Connection, medication_id: int) -> None:
    _require_row(
        conn.execute("SELECT id FROM medications WHERE id = ?", (medication_id,)).fetchone(),
        "Лекарство не найдено.",
    )


# ---------------------------------------------------------------------------
# Врачи (общий справочник)
# ---------------------------------------------------------------------------


def list_doctors(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    return conn.execute(
        """
        SELECT d.*, (SELECT COUNT(*) FROM visits v WHERE v.doctor_id = d.id) AS visit_count
        FROM doctors d
        ORDER BY d.full_name
        """
    ).fetchall()


def add_doctor(conn: sqlite3.Connection, full_name: str, specialization: str) -> int:
    name = validators.require_text(full_name, "ФИО врача", max_len=150)
    spec = validators.require_text(specialization, "Специализация", max_len=100)
    cursor = conn.execute(
        "INSERT INTO doctors (full_name, specialization) VALUES (?, ?)", (name, spec)
    )
    conn.commit()
    return int(cursor.lastrowid)


def update_doctor(
    conn: sqlite3.Connection, doctor_id: int, full_name: str, specialization: str
) -> None:
    name = validators.require_text(full_name, "ФИО врача", max_len=150)
    spec = validators.require_text(specialization, "Специализация", max_len=100)
    conn.execute(
        "UPDATE doctors SET full_name = ?, specialization = ? WHERE id = ?",
        (name, spec, doctor_id),
    )
    conn.commit()


def delete_doctor(conn: sqlite3.Connection, doctor_id: int) -> None:
    try:
        conn.execute("DELETE FROM doctors WHERE id = ?", (doctor_id,))
    except sqlite3.IntegrityError as exc:
        raise RepositoryError(
            "Нельзя удалить врача: он указан в посещениях."
        ) from exc
    conn.commit()


# ---------------------------------------------------------------------------
# Лекарства (справочник)
# ---------------------------------------------------------------------------


def list_medications(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    return conn.execute(
        """
        SELECT m.*, (SELECT COUNT(*) FROM prescriptions p WHERE p.medication_id = m.id)
               AS prescription_count
        FROM medications m
        ORDER BY m.name
        """
    ).fetchall()


def add_medication(conn: sqlite3.Connection, name: str, description: str = "") -> int:
    name = validators.require_text(name, "Название лекарства", max_len=150)
    desc = validators.optional_text(description, "Описание", max_len=1000)
    cursor = conn.execute(
        "INSERT INTO medications (name, description) VALUES (?, ?)", (name, desc)
    )
    conn.commit()
    return int(cursor.lastrowid)


def update_medication(
    conn: sqlite3.Connection, medication_id: int, name: str, description: str = ""
) -> None:
    name = validators.require_text(name, "Название лекарства", max_len=150)
    desc = validators.optional_text(description, "Описание", max_len=1000)
    conn.execute(
        "UPDATE medications SET name = ?, description = ? WHERE id = ?",
        (name, desc, medication_id),
    )
    conn.commit()


def delete_medication(conn: sqlite3.Connection, medication_id: int) -> None:
    try:
        conn.execute("DELETE FROM medications WHERE id = ?", (medication_id,))
    except sqlite3.IntegrityError as exc:
        raise RepositoryError(
            "Нельзя удалить лекарство: оно используется в назначениях."
        ) from exc
    conn.commit()


# ---------------------------------------------------------------------------
# Посещения
# ---------------------------------------------------------------------------

_VISIT_SELECT = """
    SELECT v.*, d.full_name AS doctor_name, d.specialization AS doctor_specialization
    FROM visits v
    JOIN doctors d ON d.id = v.doctor_id
"""


def list_visits(
    conn: sqlite3.Connection, user_id: int, upcoming: bool = False
) -> list[sqlite3.Row]:
    if upcoming:
        return conn.execute(
            _VISIT_SELECT
            + " WHERE v.user_id = ? AND v.visit_date >= ?"
            + " ORDER BY v.visit_date ASC, v.id ASC",
            (user_id, validators.today_iso()),
        ).fetchall()
    return conn.execute(
        _VISIT_SELECT + " WHERE v.user_id = ? ORDER BY v.visit_date DESC, v.id DESC",
        (user_id,),
    ).fetchall()


def get_visit(conn: sqlite3.Connection, user_id: int, visit_id: int) -> sqlite3.Row:
    return _require_row(
        conn.execute(
            _VISIT_SELECT + " WHERE v.id = ? AND v.user_id = ?",
            (visit_id, user_id),
        ).fetchone(),
        "Посещение не найдено.",
    )


def add_visit(
    conn: sqlite3.Connection,
    user_id: int,
    doctor_id: int,
    visit_date: str,
    conclusion: str = "",
    recommendations: str = "",
) -> int:
    _doctor_exists(conn, doctor_id)
    date_iso = validators.parse_date(visit_date, "Дата посещения")
    conclusion_text = validators.optional_text(conclusion, "Заключение", max_len=4000)
    recommendation_text = validators.optional_text(
        recommendations, "Рекомендации", max_len=4000
    )
    cursor = conn.execute(
        """
        INSERT INTO visits (user_id, doctor_id, visit_date, conclusion, recommendations)
        VALUES (?, ?, ?, ?, ?)
        """,
        (user_id, doctor_id, date_iso, conclusion_text, recommendation_text),
    )
    conn.commit()
    return int(cursor.lastrowid)


def update_visit(
    conn: sqlite3.Connection,
    user_id: int,
    visit_id: int,
    doctor_id: int,
    visit_date: str,
    conclusion: str = "",
    recommendations: str = "",
) -> None:
    _own_visit(conn, user_id, visit_id)
    _doctor_exists(conn, doctor_id)
    date_iso = validators.parse_date(visit_date, "Дата посещения")
    conclusion_text = validators.optional_text(conclusion, "Заключение", max_len=4000)
    recommendation_text = validators.optional_text(
        recommendations, "Рекомендации", max_len=4000
    )
    conn.execute(
        """
        UPDATE visits
        SET doctor_id = ?, visit_date = ?, conclusion = ?, recommendations = ?
        WHERE id = ? AND user_id = ?
        """,
        (
            doctor_id,
            date_iso,
            conclusion_text,
            recommendation_text,
            visit_id,
            user_id,
        ),
    )
    conn.commit()


def delete_visit(conn: sqlite3.Connection, user_id: int, visit_id: int) -> None:
    _own_visit(conn, user_id, visit_id)
    conn.execute("DELETE FROM visits WHERE id = ? AND user_id = ?", (visit_id, user_id))
    conn.commit()


def visits_without_conclusion(conn: sqlite3.Connection, user_id: int) -> int:
    row = conn.execute(
        """
        SELECT COUNT(*) AS cnt FROM visits
        WHERE user_id = ? AND visit_date < ?
          AND (conclusion IS NULL OR TRIM(conclusion) = '')
        """,
        (user_id, validators.today_iso()),
    ).fetchone()
    return int(row["cnt"])


# ---------------------------------------------------------------------------
# Диагнозы
# ---------------------------------------------------------------------------

_DIAGNOSIS_SELECT = """
    SELECT dg.*, v.visit_date AS visit_date, dv.full_name AS doctor_name
    FROM diagnoses dg
    LEFT JOIN visits v ON v.id = dg.visit_id
    LEFT JOIN doctors dv ON dv.id = v.doctor_id
"""


def list_diagnoses(
    conn: sqlite3.Connection, user_id: int, visit_id: int | None = None
) -> list[sqlite3.Row]:
    if visit_id is not None:
        return conn.execute(
            _DIAGNOSIS_SELECT
            + " WHERE dg.user_id = ? AND dg.visit_id = ?"
            + " ORDER BY COALESCE(dg.diagnosed_at, '') DESC, dg.id DESC",
            (user_id, visit_id),
        ).fetchall()
    return conn.execute(
        _DIAGNOSIS_SELECT
        + " WHERE dg.user_id = ? ORDER BY COALESCE(dg.diagnosed_at, '') DESC, dg.id DESC",
        (user_id,),
    ).fetchall()


def add_diagnosis(
    conn: sqlite3.Connection,
    user_id: int,
    name: str,
    diagnosed_at: str = "",
    description: str = "",
    visit_id: int | None = None,
) -> int:
    title = validators.require_text(name, "Название диагноза", max_len=200)
    date_iso = validators.parse_date(diagnosed_at, "Дата установки", optional=True)
    desc = validators.optional_text(description, "Описание", max_len=2000)
    _own_visit(conn, user_id, visit_id)
    cursor = conn.execute(
        """
        INSERT INTO diagnoses (user_id, visit_id, name, diagnosed_at, description)
        VALUES (?, ?, ?, ?, ?)
        """,
        (user_id, _visit_id_or_none(visit_id), title, date_iso, desc),
    )
    conn.commit()
    return int(cursor.lastrowid)


def update_diagnosis(
    conn: sqlite3.Connection,
    user_id: int,
    diagnosis_id: int,
    name: str,
    diagnosed_at: str = "",
    description: str = "",
    visit_id: int | None = None,
) -> None:
    _require_row(
        conn.execute(
            "SELECT id FROM diagnoses WHERE id = ? AND user_id = ?",
            (diagnosis_id, user_id),
        ).fetchone(),
        "Диагноз не найден.",
    )
    title = validators.require_text(name, "Название диагноза", max_len=200)
    date_iso = validators.parse_date(diagnosed_at, "Дата установки", optional=True)
    desc = validators.optional_text(description, "Описание", max_len=2000)
    _own_visit(conn, user_id, visit_id)
    conn.execute(
        """
        UPDATE diagnoses
        SET visit_id = ?, name = ?, diagnosed_at = ?, description = ?
        WHERE id = ? AND user_id = ?
        """,
        (_visit_id_or_none(visit_id), title, date_iso, desc, diagnosis_id, user_id),
    )
    conn.commit()


def delete_diagnosis(conn: sqlite3.Connection, user_id: int, diagnosis_id: int) -> None:
    cursor = conn.execute(
        "DELETE FROM diagnoses WHERE id = ? AND user_id = ?", (diagnosis_id, user_id)
    )
    if cursor.rowcount == 0:
        raise NotFoundError("Диагноз не найден.")
    conn.commit()


# ---------------------------------------------------------------------------
# Анализы
# ---------------------------------------------------------------------------

_ANALYSIS_SELECT = """
    SELECT a.*, v.visit_date AS visit_date, dv.full_name AS doctor_name
    FROM analyses a
    LEFT JOIN visits v ON v.id = a.visit_id
    LEFT JOIN doctors dv ON dv.id = v.doctor_id
"""


def list_analyses(
    conn: sqlite3.Connection, user_id: int, visit_id: int | None = None
) -> list[sqlite3.Row]:
    if visit_id is not None:
        return conn.execute(
            _ANALYSIS_SELECT
            + " WHERE a.user_id = ? AND a.visit_id = ?"
            + " ORDER BY COALESCE(a.analysis_date, '') DESC, a.id DESC",
            (user_id, visit_id),
        ).fetchall()
    return conn.execute(
        _ANALYSIS_SELECT
        + " WHERE a.user_id = ? ORDER BY COALESCE(a.analysis_date, '') DESC, a.id DESC",
        (user_id,),
    ).fetchall()


def get_analysis(conn: sqlite3.Connection, user_id: int, analysis_id: int) -> sqlite3.Row:
    return _require_row(
        conn.execute(
            _ANALYSIS_SELECT + " WHERE a.id = ? AND a.user_id = ?",
            (analysis_id, user_id),
        ).fetchone(),
        "Анализ не найден.",
    )


def add_analysis(
    conn: sqlite3.Connection,
    user_id: int,
    name: str,
    place: str = "",
    analysis_date: str = "",
    result: str = "",
    norm: str = "",
    visit_id: int | None = None,
) -> int:
    title = validators.require_text(name, "Название анализа", max_len=200)
    date_iso = validators.parse_date(analysis_date, "Дата анализа", optional=True)
    _own_visit(conn, user_id, visit_id)
    cursor = conn.execute(
        """
        INSERT INTO analyses (user_id, visit_id, name, place, analysis_date, result, norm)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            user_id,
            _visit_id_or_none(visit_id),
            title,
            validators.optional_text(place, "Место", max_len=200),
            date_iso,
            validators.optional_text(result, "Результат", max_len=2000),
            validators.optional_text(norm, "Норма", max_len=2000),
        ),
    )
    conn.commit()
    return int(cursor.lastrowid)


def update_analysis(
    conn: sqlite3.Connection,
    user_id: int,
    analysis_id: int,
    name: str,
    place: str = "",
    analysis_date: str = "",
    result: str = "",
    norm: str = "",
    visit_id: int | None = None,
) -> None:
    _require_row(
        conn.execute(
            "SELECT id FROM analyses WHERE id = ? AND user_id = ?",
            (analysis_id, user_id),
        ).fetchone(),
        "Анализ не найден.",
    )
    title = validators.require_text(name, "Название анализа", max_len=200)
    date_iso = validators.parse_date(analysis_date, "Дата анализа", optional=True)
    _own_visit(conn, user_id, visit_id)
    conn.execute(
        """
        UPDATE analyses
        SET visit_id = ?, name = ?, place = ?, analysis_date = ?, result = ?, norm = ?
        WHERE id = ? AND user_id = ?
        """,
        (
            _visit_id_or_none(visit_id),
            title,
            validators.optional_text(place, "Место", max_len=200),
            date_iso,
            validators.optional_text(result, "Результат", max_len=2000),
            validators.optional_text(norm, "Норма", max_len=2000),
            analysis_id,
            user_id,
        ),
    )
    conn.commit()


def delete_analysis(conn: sqlite3.Connection, user_id: int, analysis_id: int) -> None:
    cursor = conn.execute(
        "DELETE FROM analyses WHERE id = ? AND user_id = ?", (analysis_id, user_id)
    )
    if cursor.rowcount == 0:
        raise NotFoundError("Анализ не найден.")
    conn.commit()


# ---------------------------------------------------------------------------
# Документы
# ---------------------------------------------------------------------------

_DOCUMENT_SELECT = """
    SELECT d.id, d.visit_id, d.doc_type, d.uploaded_at, d.description, d.file_name,
           LENGTH(d.file_data) AS file_size,
           v.visit_date, dv.full_name AS doctor_name
    FROM documents d
    JOIN visits v ON v.id = d.visit_id
    LEFT JOIN doctors dv ON dv.id = v.doctor_id
"""


def list_documents(conn: sqlite3.Connection, user_id: int) -> list[sqlite3.Row]:
    return conn.execute(
        _DOCUMENT_SELECT
        + " WHERE v.user_id = ? ORDER BY d.uploaded_at DESC, d.id DESC",
        (user_id,),
    ).fetchall()


def add_document(
    conn: sqlite3.Connection,
    user_id: int,
    visit_id: int,
    doc_type: str,
    uploaded_at: str = "",
    description: str = "",
    file_name: str | None = None,
    file_data: bytes | None = None,
) -> int:
    _own_visit(conn, user_id, visit_id)
    doc_type_value = validators.require_text(doc_type, "Тип документа", max_len=100)
    uploaded_iso = validators.parse_date(
        uploaded_at or validators.format_date(validators.today_iso()),
        "Дата загрузки",
    )
    cursor = conn.execute(
        """
        INSERT INTO documents
            (visit_id, doc_type, uploaded_at, description, file_name, file_data)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            visit_id,
            doc_type_value,
            uploaded_iso,
            validators.optional_text(description, "Описание", max_len=2000),
            file_name,
            file_data,
        ),
    )
    conn.commit()
    return int(cursor.lastrowid)


def update_document(
    conn: sqlite3.Connection,
    user_id: int,
    document_id: int,
    visit_id: int,
    doc_type: str,
    uploaded_at: str,
    description: str = "",
    file_name: str | None = None,
    file_data: bytes | None = None,
) -> None:
    _own_document(conn, user_id, document_id)
    _own_visit(conn, user_id, visit_id)
    doc_type_value = validators.require_text(doc_type, "Тип документа", max_len=100)
    uploaded_iso = validators.parse_date(uploaded_at, "Дата загрузки")
    if file_data is None:
        conn.execute(
            """
            UPDATE documents
            SET visit_id = ?, doc_type = ?, uploaded_at = ?, description = ?
            WHERE id = ?
            """,
            (
                visit_id,
                doc_type_value,
                uploaded_iso,
                validators.optional_text(description, "Описание", max_len=2000),
                document_id,
            ),
        )
    else:
        conn.execute(
            """
            UPDATE documents
            SET visit_id = ?, doc_type = ?, uploaded_at = ?, description = ?,
                file_name = ?, file_data = ?
            WHERE id = ?
            """,
            (
                visit_id,
                doc_type_value,
                uploaded_iso,
                validators.optional_text(description, "Описание", max_len=2000),
                file_name,
                file_data,
                document_id,
            ),
        )
    conn.commit()


def _own_document(conn: sqlite3.Connection, user_id: int, document_id: int) -> sqlite3.Row:
    return _require_row(
        conn.execute(
            """
            SELECT d.* FROM documents d
            JOIN visits v ON v.id = d.visit_id
            WHERE d.id = ? AND v.user_id = ?
            """,
            (document_id, user_id),
        ).fetchone(),
        "Документ не найден.",
    )


def get_document(conn: sqlite3.Connection, user_id: int, document_id: int) -> sqlite3.Row:
    return _own_document(conn, user_id, document_id)


def get_document_file(conn: sqlite3.Connection, user_id: int, document_id: int) -> tuple[str, bytes] | None:
    row = _own_document(conn, user_id, document_id)
    if row["file_data"] is None:
        return None
    return row["file_name"] or f"document_{document_id}", bytes(row["file_data"])


def delete_document(conn: sqlite3.Connection, user_id: int, document_id: int) -> None:
    _own_document(conn, user_id, document_id)
    conn.execute("DELETE FROM documents WHERE id = ?", (document_id,))
    conn.commit()


# ---------------------------------------------------------------------------
# Назначения
# ---------------------------------------------------------------------------

_PRESCRIPTION_SELECT = """
    SELECT p.*, m.name AS medication_name, m.description AS medication_description,
           v.visit_date, dv.full_name AS doctor_name
    FROM prescriptions p
    JOIN medications m ON m.id = p.medication_id
    JOIN visits v ON v.id = p.visit_id
    LEFT JOIN doctors dv ON dv.id = v.doctor_id
"""


def list_prescriptions(
    conn: sqlite3.Connection, user_id: int, status: str | None = None
) -> list[sqlite3.Row]:
    rows = conn.execute(
        _PRESCRIPTION_SELECT
        + " WHERE v.user_id = ? ORDER BY p.start_date DESC, p.id DESC",
        (user_id,),
    ).fetchall()
    if status is None:
        return rows
    return [row for row in rows if prescription_status(row) == status]


def prescription_status(row: sqlite3.Row) -> str:
    today = validators.today_iso()
    start = row["start_date"] or ""
    end = row["end_date"]
    if start and start > today:
        return PLANNED
    if end and end < today:
        return COMPLETED
    return ACTIVE


def get_prescription(
    conn: sqlite3.Connection, user_id: int, prescription_id: int
) -> sqlite3.Row:
    return _require_row(
        conn.execute(
            _PRESCRIPTION_SELECT + " WHERE p.id = ? AND v.user_id = ?",
            (prescription_id, user_id),
        ).fetchone(),
        "Назначение не найдено.",
    )


def add_prescription(
    conn: sqlite3.Connection,
    user_id: int,
    visit_id: int,
    medication_id: int,
    dose: str,
    frequency: str,
    start_date: str,
    end_date: str = "",
    description: str = "",
) -> int:
    _own_visit(conn, user_id, visit_id)
    _medication_exists(conn, medication_id)
    dose_value = validators.require_text(dose, "Дозировка", max_len=100)
    frequency_value = validators.require_text(frequency, "Кратность приёма", max_len=100)
    start_iso = validators.parse_date(start_date, "Дата начала")
    end_iso = validators.parse_date(end_date, "Дата окончания", optional=True)
    validators.validate_period(start_iso, end_iso)
    cursor = conn.execute(
        """
        INSERT INTO prescriptions
            (visit_id, medication_id, dose, frequency, start_date, end_date, description)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            visit_id,
            medication_id,
            dose_value,
            frequency_value,
            start_iso,
            end_iso,
            validators.optional_text(description, "Описание", max_len=1000),
        ),
    )
    conn.commit()
    return int(cursor.lastrowid)


def update_prescription(
    conn: sqlite3.Connection,
    user_id: int,
    prescription_id: int,
    visit_id: int,
    medication_id: int,
    dose: str,
    frequency: str,
    start_date: str,
    end_date: str = "",
    description: str = "",
) -> None:
    _own_prescription(conn, user_id, prescription_id)
    _own_visit(conn, user_id, visit_id)
    _medication_exists(conn, medication_id)
    dose_value = validators.require_text(dose, "Дозировка", max_len=100)
    frequency_value = validators.require_text(frequency, "Кратность приёма", max_len=100)
    start_iso = validators.parse_date(start_date, "Дата начала")
    end_iso = validators.parse_date(end_date, "Дата окончания", optional=True)
    validators.validate_period(start_iso, end_iso)
    conn.execute(
        """
        UPDATE prescriptions
        SET visit_id = ?, medication_id = ?, dose = ?, frequency = ?,
            start_date = ?, end_date = ?, description = ?
        WHERE id = ?
        """,
        (
            visit_id,
            medication_id,
            dose_value,
            frequency_value,
            start_iso,
            end_iso,
            validators.optional_text(description, "Описание", max_len=1000),
            prescription_id,
        ),
    )
    conn.commit()


def _own_prescription(
    conn: sqlite3.Connection, user_id: int, prescription_id: int
) -> sqlite3.Row:
    return _require_row(
        conn.execute(
            """
            SELECT p.* FROM prescriptions p
            JOIN visits v ON v.id = p.visit_id
            WHERE p.id = ? AND v.user_id = ?
            """,
            (prescription_id, user_id),
        ).fetchone(),
        "Назначение не найдено.",
    )


def delete_prescription(
    conn: sqlite3.Connection, user_id: int, prescription_id: int
) -> None:
    _own_prescription(conn, user_id, prescription_id)
    conn.execute("DELETE FROM prescriptions WHERE id = ?", (prescription_id,))
    conn.commit()


# ---------------------------------------------------------------------------
# Напоминания о приёме
# ---------------------------------------------------------------------------


def _minutes(value: str) -> int:
    hours, minutes = value.split(":")
    return int(hours) * 60 + int(minutes)


def parse_intake_times(frequency: str) -> list[str]:
    """Время приёма из текста кратности.

    «2 раза в день» → 09:00 и 21:00, «08:00 и 20:00» → указанное время.
    """
    text = (frequency or "").strip()
    explicit = sorted(
        {f"{int(hours):02d}:{int(minutes):02d}" for hours, minutes in _TIME_RE.findall(text)}
    )
    if explicit:
        return explicit

    match = _COUNT_RE.search(text)
    count = int(match.group(1)) if match else 1
    count = max(1, min(count, 6))
    if count in INTAKE_SLOTS:
        return list(INTAKE_SLOTS[count])

    step = (14 * 60) // (count - 1)
    return [
        f"{(8 * 60 + index * step) // 60:02d}:{(8 * 60 + index * step) % 60:02d}"
        for index in range(count)
    ]


def today_schedule(
    conn: sqlite3.Connection,
    user_id: int,
    on_date: str | None = None,
    now: str | None = None,
) -> list[dict]:
    """Расписание приёмов на день: время, лекарство и статус отметки."""
    day = on_date or validators.today_iso()
    current = now or datetime.now().strftime("%H:%M")
    today = validators.today_iso()

    rows = conn.execute(
        _PRESCRIPTION_SELECT
        + """
        WHERE v.user_id = ? AND p.start_date <= ?
          AND (p.end_date IS NULL OR p.end_date >= ?)
        ORDER BY p.id
        """,
        (user_id, day, day),
    ).fetchall()

    taken = {
        (int(row["prescription_id"]), row["slot_time"]): row["taken_at"]
        for row in conn.execute(
            """
            SELECT il.prescription_id, il.slot_time, il.taken_at
            FROM intake_log il
            JOIN prescriptions p ON p.id = il.prescription_id
            JOIN visits v ON v.id = p.visit_id
            WHERE v.user_id = ? AND il.intake_date = ?
            """,
            (user_id, day),
        ).fetchall()
    }

    week_day = date.fromisoformat(day).weekday()
    schedule: list[dict] = []
    for row in rows:
        frequency = row["frequency"] or ""
        # Курс «раз в неделю» напоминает только в день начала, по дням недели.
        if "недел" in frequency.lower():
            if date.fromisoformat(row["start_date"]).weekday() != week_day:
                continue

        for slot in parse_intake_times(frequency):
            taken_at = taken.get((int(row["id"]), slot))
            if taken_at is not None:
                status = INTAKE_TAKEN
            elif day < today:
                status = INTAKE_MISSED
            elif day > today:
                status = INTAKE_UPCOMING
            elif _minutes(slot) <= _minutes(current):
                late = _minutes(current) - _minutes(slot)
                status = INTAKE_DUE if late <= DUE_WINDOW_MINUTES else INTAKE_MISSED
            else:
                status = INTAKE_UPCOMING

            schedule.append(
                {
                    "prescription_id": int(row["id"]),
                    "medication_name": row["medication_name"],
                    "dose": row["dose"],
                    "frequency": frequency,
                    "time": slot,
                    "status": status,
                    "taken_at": taken_at,
                }
            )

    schedule.sort(key=lambda item: (item["time"], item["medication_name"]))
    return schedule


def intake_stats(
    conn: sqlite3.Connection,
    user_id: int,
    on_date: str | None = None,
    now: str | None = None,
) -> dict:
    """Счётчики приёмов на день для сводок и главной страницы."""
    schedule = today_schedule(conn, user_id, on_date, now)
    total = len(schedule)
    taken = sum(1 for item in schedule if item["status"] == INTAKE_TAKEN)
    stats = {
        "total": total,
        "taken": taken,
        "due": sum(1 for item in schedule if item["status"] == INTAKE_DUE),
        "missed": sum(1 for item in schedule if item["status"] == INTAKE_MISSED),
        "upcoming": sum(1 for item in schedule if item["status"] == INTAKE_UPCOMING),
        "percent": round(taken * 100 / total) if total else 0,
        "next_time": None,
    }
    for status in (INTAKE_DUE, INTAKE_UPCOMING):
        nearest = next((item["time"] for item in schedule if item["status"] == status), None)
        if nearest is not None:
            stats["next_time"] = nearest
            break
    return stats


def _normalize_slot(slot_time: str) -> str:
    value = (slot_time or "").strip()
    if not _SLOT_RE.match(value):
        raise ValidationError("Время приёма должно быть в формате ЧЧ:ММ.")
    return value


def mark_intake(
    conn: sqlite3.Connection,
    user_id: int,
    prescription_id: int,
    slot_time: str,
    intake_date: str | None = None,
) -> None:
    """Отмечает приём лекарства. Повторная отметка не создаёт дубль."""
    _own_prescription(conn, user_id, prescription_id)
    conn.execute(
        """
        INSERT OR IGNORE INTO intake_log (prescription_id, intake_date, slot_time)
        VALUES (?, ?, ?)
        """,
        (prescription_id, intake_date or validators.today_iso(), _normalize_slot(slot_time)),
    )
    conn.commit()


def unmark_intake(
    conn: sqlite3.Connection,
    user_id: int,
    prescription_id: int,
    slot_time: str,
    intake_date: str | None = None,
) -> None:
    """Снимает отметку о приёме, возвращая слот в расписание."""
    _own_prescription(conn, user_id, prescription_id)
    conn.execute(
        """
        DELETE FROM intake_log
        WHERE prescription_id = ? AND intake_date = ? AND slot_time = ?
        """,
        (prescription_id, intake_date or validators.today_iso(), _normalize_slot(slot_time)),
    )
    conn.commit()


def toggle_intake(
    conn: sqlite3.Connection,
    user_id: int,
    prescription_id: int,
    slot_time: str,
    intake_date: str | None = None,
) -> bool:
    """Переключает отметку приёма. Возвращает True, если приём отмечен."""
    slot = _normalize_slot(slot_time)
    day = intake_date or validators.today_iso()
    row = conn.execute(
        """
        SELECT 1 FROM intake_log
        WHERE prescription_id = ? AND intake_date = ? AND slot_time = ?
        """,
        (prescription_id, day, slot),
    ).fetchone()
    if row is not None:
        unmark_intake(conn, user_id, prescription_id, slot, day)
        return False
    mark_intake(conn, user_id, prescription_id, slot, day)
    return True


def due_intakes(
    conn: sqlite3.Connection, user_id: int, now: str | None = None
) -> list[dict]:
    """Приёмы, время которых наступило, а отметки ещё нет."""
    return [
        item
        for item in today_schedule(conn, user_id, now=now)
        if item["status"] == INTAKE_DUE
    ]


# ---------------------------------------------------------------------------
# Сводки для экранов
# ---------------------------------------------------------------------------


def dashboard_counts(conn: sqlite3.Connection, user_id: int) -> dict[str, int]:
    row = conn.execute(
        """
        SELECT
            (SELECT COUNT(*) FROM diagnoses WHERE user_id = :uid) AS diagnoses,
            (SELECT COUNT(*) FROM analyses WHERE user_id = :uid) AS analyses,
            (SELECT COUNT(*) FROM visits WHERE user_id = :uid) AS visits,
            (SELECT COUNT(*) FROM documents d JOIN visits v ON v.id = d.visit_id
                WHERE v.user_id = :uid) AS documents,
            (SELECT COUNT(DISTINCT doctor_id) FROM visits WHERE user_id = :uid) AS doctors
        """,
        {"uid": user_id},
    ).fetchone()
    data = dict(row)
    data["active_prescriptions"] = len(list_prescriptions(conn, user_id, ACTIVE))
    data["completed_prescriptions"] = len(list_prescriptions(conn, user_id, COMPLETED))
    data["medications"] = int(
        conn.execute("SELECT COUNT(*) AS cnt FROM medications").fetchone()["cnt"]
    )
    return data


def recent_events(conn: sqlite3.Connection, user_id: int, limit: int = 4) -> list[dict]:
    today = validators.today_iso()
    events: list[dict] = []

    for row in conn.execute(
        _VISIT_SELECT
        + " WHERE v.user_id = ? AND v.visit_date <= ?"
        + " ORDER BY v.visit_date DESC, v.id DESC LIMIT ?",
        (user_id, today, limit),
    ).fetchall():
        events.append(
            {
                "id": row["id"],
                "kind": "visit",
                "icon": "stethoscope",
                "title": f"Приём у {row['doctor_name']}",
                "subtitle": row["doctor_specialization"],
                "date": row["visit_date"],
                "badge": "Заключение" if row["conclusion"] else "Запланировано",
                "page": "medcard",
            }
        )

    for row in conn.execute(
        _ANALYSIS_SELECT
        + " WHERE a.user_id = ? AND a.analysis_date <= ?"
        + " ORDER BY COALESCE(a.analysis_date, '') DESC LIMIT ?",
        (user_id, today, limit),
    ).fetchall():
        events.append(
            {
                "id": row["id"],
                "kind": "analysis",
                "icon": "flask",
                "title": row["name"],
                "subtitle": row["place"] or "Анализ",
                "date": row["analysis_date"],
                "badge": "Результат" if row["result"] else "Ожидается",
                "page": "medcard",
            }
        )

    for row in conn.execute(
        _DOCUMENT_SELECT
        + " WHERE v.user_id = ? AND d.uploaded_at <= ?"
        + " ORDER BY d.uploaded_at DESC LIMIT ?",
        (user_id, today, limit),
    ).fetchall():
        events.append(
            {
                "id": row["id"],
                "kind": "document",
                "icon": "document",
                "title": row["doc_type"],
                "subtitle": row["description"] or "Медицинский документ",
                "date": row["uploaded_at"],
                "badge": "Документ",
                "page": "documents",
            }
        )

    events.sort(key=lambda item: item["date"] or "", reverse=True)
    return events[:limit]


def upcoming_events(conn: sqlite3.Connection, user_id: int, limit: int = 4) -> list[dict]:
    today = validators.today_iso()
    events: list[dict] = []

    for row in conn.execute(
        _VISIT_SELECT
        + " WHERE v.user_id = ? AND v.visit_date >= ? ORDER BY v.visit_date ASC LIMIT ?",
        (user_id, today, limit),
    ).fetchall():
        events.append(
            {
                "id": row["id"],
                "kind": "visit",
                "icon": "stethoscope",
                "title": f"Приём: {row['doctor_name']}",
                "subtitle": row["doctor_specialization"],
                "date": row["visit_date"],
                "page": "medcard",
            }
        )

    for row in list_prescriptions(conn, user_id, ACTIVE):
        if row["end_date"] and row["end_date"] >= today:
            events.append(
                {
                    "id": row["id"],
                    "kind": "prescription",
                    "icon": "pill",
                    "title": f"Завершение курса: {row['medication_name']}",
                    "subtitle": f"{row['dose']} · {row['frequency']}",
                    "date": row["end_date"],
                    "page": "meds",
                }
            )

    for row in conn.execute(
        _ANALYSIS_SELECT
        + " WHERE a.user_id = ? AND a.analysis_date >= ? ORDER BY a.analysis_date ASC LIMIT ?",
        (user_id, today, limit),
    ).fetchall():
        events.append(
            {
                "id": row["id"],
                "kind": "analysis",
                "icon": "flask",
                "title": row["name"],
                "subtitle": row["place"] or "Обследование",
                "date": row["analysis_date"],
                "page": "medcard",
            }
        )

    events.sort(key=lambda item: item["date"] or "9999-12-31")
    return events[:limit]


# ---------------------------------------------------------------------------
# Задачи плана лечения
# ---------------------------------------------------------------------------


def list_tasks(conn: sqlite3.Connection, user_id: int) -> list[sqlite3.Row]:
    """Задачи пользователя: сначала активные по сроку, затем выполненные."""
    return conn.execute(
        """
        SELECT * FROM plan_tasks
        WHERE user_id = ?
        ORDER BY done ASC,
                 CASE WHEN done = 0
                      THEN COALESCE(NULLIF(due_date, ''), '9999-12-31')
                      ELSE ''
                 END ASC,
                 CASE WHEN done = 1 THEN COALESCE(completed_at, '') END DESC,
                 id DESC
        """,
        (user_id,),
    ).fetchall()


def add_task(
    conn: sqlite3.Connection,
    user_id: int,
    title: str,
    due_date: str | None = None,
    done: bool = False,
) -> int:
    name = validators.require_text(title, "Название задачи", max_len=200)
    due = validators.parse_date(due_date, "Срок", optional=True)
    cursor = conn.execute(
        """
        INSERT INTO plan_tasks (user_id, title, due_date, done, completed_at)
        VALUES (?, ?, ?, ?, ?)
        """,
        (
            user_id,
            name,
            due,
            int(bool(done)),
            validators.today_iso() if done else None,
        ),
    )
    conn.commit()
    return int(cursor.lastrowid)


def update_task(
    conn: sqlite3.Connection,
    user_id: int,
    task_id: int,
    title: str,
    due_date: str | None = None,
) -> None:
    name = validators.require_text(title, "Название задачи", max_len=200)
    due = validators.parse_date(due_date, "Срок", optional=True)
    cursor = conn.execute(
        "UPDATE plan_tasks SET title = ?, due_date = ? WHERE id = ? AND user_id = ?",
        (name, due, task_id, user_id),
    )
    if cursor.rowcount == 0:
        raise NotFoundError("Задача не найдена.")
    conn.commit()


def delete_task(conn: sqlite3.Connection, user_id: int, task_id: int) -> None:
    cursor = conn.execute(
        "DELETE FROM plan_tasks WHERE id = ? AND user_id = ?", (task_id, user_id)
    )
    if cursor.rowcount == 0:
        raise NotFoundError("Задача не найдена.")
    conn.commit()


def toggle_task(conn: sqlite3.Connection, user_id: int, task_id: int) -> bool:
    """Переключает задачу между «выполнена» и «активна», возвращает новое состояние."""
    row = _require_row(
        conn.execute(
            "SELECT done FROM plan_tasks WHERE id = ? AND user_id = ?",
            (task_id, user_id),
        ).fetchone(),
        "Задача не найдена.",
    )
    done = not bool(row["done"])
    conn.execute(
        "UPDATE plan_tasks SET done = ?, completed_at = ? WHERE id = ? AND user_id = ?",
        (
            int(done),
            validators.today_iso() if done else None,
            task_id,
            user_id,
        ),
    )
    conn.commit()
    return done


def task_stats(conn: sqlite3.Connection, user_id: int) -> dict:
    """Счётчики для верхних карточек: активные, выполненные, просроченные."""
    today = validators.today_iso()
    row = conn.execute(
        """
        SELECT
            COUNT(*) AS total,
            COALESCE(SUM(CASE WHEN done = 0 THEN 1 ELSE 0 END), 0) AS active,
            COALESCE(SUM(CASE WHEN done = 1 THEN 1 ELSE 0 END), 0) AS done,
            COALESCE(SUM(
                CASE WHEN done = 0 AND due_date <> '' AND due_date < ?
                     THEN 1 ELSE 0 END
            ), 0) AS overdue,
            MIN(
                CASE WHEN done = 0 AND due_date <> '' AND due_date >= ?
                     THEN due_date END
            ) AS nearest
        FROM plan_tasks
        WHERE user_id = ?
        """,
        (today, today, user_id),
    ).fetchone()
    total = int(row["total"] or 0)
    done = int(row["done"] or 0)
    return {
        "total": total,
        "active": int(row["active"] or 0),
        "done": done,
        "overdue": int(row["overdue"] or 0),
        "nearest": row["nearest"],
        "percent": int(round(done * 100 / total)) if total else 0,
    }


def list_recommendations(
    conn: sqlite3.Connection, user_id: int, limit: int = 20
) -> list[sqlite3.Row]:
    """Рекомендации врачей из посещений пользователя."""
    return conn.execute(
        """
        SELECT v.id, v.visit_date, v.recommendations, d.full_name AS doctor_name
        FROM visits v
        JOIN doctors d ON d.id = v.doctor_id
        WHERE v.user_id = ? AND v.recommendations IS NOT NULL
          AND TRIM(v.recommendations) <> ''
        ORDER BY v.visit_date DESC, v.id DESC
        LIMIT ?
        """,
        (user_id, limit),
    ).fetchall()


def only_doctors_of_user(conn: sqlite3.Connection, user_id: int) -> list[sqlite3.Row]:
    """Врачи, которые встречаются в посещениях пользователя."""
    return conn.execute(
        """
        SELECT DISTINCT d.id, d.full_name, d.specialization,
               (SELECT COUNT(*) FROM visits v2
                 WHERE v2.doctor_id = d.id AND v2.user_id = ?) AS visit_count
        FROM doctors d
        JOIN visits v ON v.doctor_id = d.id
        WHERE v.user_id = ?
        ORDER BY d.full_name
        """,
        (user_id, user_id),
    ).fetchall()


def update_profile(
    conn: sqlite3.Connection,
    user_id: int,
    full_name: str,
    birth_date: str = "",
    phone: str = "",
) -> None:
    name = validators.require_text(full_name, "ФИО", max_len=150)
    birth_iso = validators.parse_date(
        birth_date, "Дата рождения", optional=True, not_future=True
    )
    phone_value = validators.normalize_phone(phone, optional=True)
    conn.execute(
        "UPDATE users SET full_name = ?, birth_date = ?, phone = ? WHERE id = ?",
        (name, birth_iso, phone_value, user_id),
    )
    conn.commit()
