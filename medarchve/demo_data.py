"""Демонстрационный профиль, который создаётся при первом запуске.

Демо-доступ: логин «demo», пароль «demo123».
"""

from __future__ import annotations

import sqlite3
from datetime import date, timedelta

from .auth import hash_password

DEMO_LOGIN = "demo"
DEMO_PASSWORD = "demo123"


def _iso(days: int) -> str:
    return (date.today() + timedelta(days=days)).isoformat()


def seed_demo_data(conn: sqlite3.Connection) -> None:
    existing = conn.execute("SELECT 1 FROM users LIMIT 1").fetchone()
    if existing:
        return

    cursor = conn.execute(
        """
        INSERT INTO users (login, password_hash, full_name, birth_date, phone)
        VALUES (?, ?, ?, ?, ?)
        """,
        (
            DEMO_LOGIN,
            hash_password(DEMO_PASSWORD),
            "Иванов Иван Иванович",
            "1990-01-01",
            "+7 (999) 123-45-67",
        ),
    )
    user_id = int(cursor.lastrowid)

    doctor_ids: dict[str, int] = {}
    for full_name, specialization in [
        ("Иванова Анна Сергеевна", "Терапевт"),
        ("Петров Алексей Викторович", "Кардиолог"),
        ("Смирнова Ольга Павловна", "Дерматолог"),
        ("Соколов Дмитрий Андреевич", "Невролог"),
    ]:
        doctor_cursor = conn.execute(
            "INSERT INTO doctors (full_name, specialization) VALUES (?, ?)",
            (full_name, specialization),
        )
        doctor_ids[full_name] = int(doctor_cursor.lastrowid)

    therapy = doctor_ids["Иванова Анна Сергеевна"]
    cardio = doctor_ids["Петров Алексей Викторович"]
    derm = doctor_ids["Смирнова Ольга Павловна"]

    visits: list[tuple[int, str, str, str]] = [
        (therapy, _iso(-60), "Профилактический осмотр. Состояние удовлетворительное.",
         "Сдать общий анализ крови и проверить уровень витамина D."),
        (therapy, _iso(-40), "ОРВИ, период выздоровления.",
         "Соблюдать питьевой режим, принимать витамин C, повторить приём через две недели."),
        (cardio, _iso(-25), "Артериальная гипертензия 1 степени, риск 2.",
         "Контроль артериального давления дважды в день, ограничение соли, регулярная ходьба."),
        (derm, _iso(-12), "Аллергический дерматит, лёгкое течение.",
         "Исключить контакт с аллергеном, использовать увлажняющие средства."),
        (therapy, _iso(3), "", "Повторная консультация по результатам анализов."),
        (cardio, _iso(12), "", "Плановый контроль артериального давления."),
    ]

    visit_ids: list[int] = []
    for doctor_id, visit_date, conclusion, recommendations in visits:
        visit_cursor = conn.execute(
            """
            INSERT INTO visits (user_id, doctor_id, visit_date, conclusion, recommendations)
            VALUES (?, ?, ?, ?, ?)
            """,
            (user_id, doctor_id, visit_date, conclusion, recommendations),
        )
        visit_ids.append(int(visit_cursor.lastrowid))

    diagnoses = [
        (visit_ids[0], "Дефицит витамина D", _iso(-60), "Уровень 25(OH)D ниже нормы, требуется коррекция."),
        (visit_ids[1], "ОРВИ", _iso(-40), "Острая респираторная вирусная инфекция, лёгкое течение."),
        (visit_ids[2], "Артериальная гипертензия", _iso(-25), "Повышение давления до 150/95 мм рт. ст."),
        (visit_ids[3], "Аллергический дерматит", _iso(-12), "Реакция на бытовой аллерген."),
    ]
    conn.executemany(
        """
        INSERT INTO diagnoses (user_id, visit_id, name, diagnosed_at, description)
        VALUES (?, ?, ?, ?, ?)
        """,
        [(user_id, *row) for row in diagnoses],
    )

    analyses = [
        (visit_ids[0], "Общий анализ крови", "СПБ Поликлиника №52", _iso(-58),
         "Гемоглобин 138 г/л, лейкоциты 6,2×10⁹/л, СОЭ 8 мм/ч", "Гемоглобин 120–160 г/л"),
        (visit_ids[0], "Витамин D", "Лаборатория «Инвитро»", _iso(-57),
         "18 нг/мл", "30–100 нг/мл"),
        (visit_ids[2], "Электрокардиография", "Городская поликлиника №12", _iso(-25),
         "Ритм синусовый, ЧСС 72 уд/мин", "60–90 уд/мин"),
        (visit_ids[2], "Биохимический анализ крови", "Городская поликлиника №12", _iso(-23),
         "Холестерин 5,1 ммоль/л, глюкоза 4,8 ммоль/л", "Холестерин до 5,2 ммоль/л"),
        (visit_ids[4], "Общий анализ крови", "СПБ Поликлиника №52", _iso(6),
         "", "Гемоглобин 120–160 г/л"),
        (visit_ids[5], "Контроль артериального давления", "Городская поликлиника №12", _iso(12),
         "", "120–130 / 80 мм рт. ст."),
    ]
    conn.executemany(
        """
        INSERT INTO analyses
            (user_id, visit_id, name, place, analysis_date, result, norm)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        [(user_id, *row) for row in analyses],
    )

    medication_ids: dict[str, int] = {}
    for name in (
        "Аскорбиновая кислота",
        "Витамин D3",
        "Магний B6",
        "Ибупрофен",
        "Цетиризин",
        "Омепразол",
    ):
        row = conn.execute("SELECT id FROM medications WHERE name = ?", (name,)).fetchone()
        if row is None:
            medication_cursor = conn.execute(
                "INSERT INTO medications (name) VALUES (?)", (name,)
            )
            medication_ids[name] = int(medication_cursor.lastrowid)
        else:
            medication_ids[name] = int(row["id"])

    prescriptions = [
        (visit_ids[1], "Аскорбиновая кислота", "100 мг", "1 раз в день", _iso(-20), _iso(10), "После еды."),
        (visit_ids[2], "Омепразол", "20 мг", "1 раз в день", _iso(-40), _iso(-20), "Принимать утром до еды."),
        (visit_ids[2], "Магний B6", "2 таблетки", "2 раза в день", _iso(-15), _iso(5), "Во время приёма пищи."),
        (visit_ids[2], "Витамин D3", "50 000 МЕ", "1 раз в неделю", _iso(-30), _iso(30), "По назначению врача."),
        (visit_ids[3], "Цетиризин", "10 мг", "1 раз в день", _iso(-12), _iso(2), "На ночь."),
        (visit_ids[1], "Ибупрофен", "200 мг", "3 раза в день", _iso(-50), _iso(-45), "При боли, не более 5 дней."),
    ]
    conn.executemany(
        """
        INSERT INTO prescriptions
            (visit_id, medication_id, dose, frequency, start_date, end_date, description)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        [
            (visit_id, medication_ids[name], dose, frequency, start, end, description)
            for visit_id, name, dose, frequency, start, end, description in prescriptions
        ],
    )

    # Утренний приём магния уже отмечен — на странице видно прогресс за день.
    today = date.today().isoformat()
    conn.execute(
        """
        INSERT INTO intake_log (prescription_id, intake_date, slot_time)
        SELECT p.id, ?, '09:00'
        FROM prescriptions p
        JOIN visits v ON v.id = p.visit_id
        WHERE v.user_id = ? AND p.medication_id = ?
          AND p.start_date <= ? AND (p.end_date IS NULL OR p.end_date >= ?)
        """,
        (today, user_id, medication_ids["Магний B6"], today, today),
    )

    doc_text = (
        "МЕДИЦИНСКИЙ ДОКУМЕНТ\n"
        "Результат лабораторного исследования\n"
        "Пациент: Иванов Иван Иванович\n"
        "Учреждение: СПБ Поликлиника №52\n"
        "Показатель: гемоглобин — 138 г/л (норма 120–160 г/л).\n"
    ).encode("utf-8")

    documents = [
        (visit_ids[0], "Результат анализа", _iso(-57), "Общий анализ крови, результат.", "результат_анализа_крови.txt", doc_text),
        (visit_ids[0], "Заключение", _iso(-60), "Заключение профилактического осмотра.", "заключение_осмотра.txt", doc_text),
        (visit_ids[2], "Выписка", _iso(-25), "Выписка из амбулаторной карты.", "выписка_кардиолога.txt", doc_text),
        (visit_ids[3], "Рецепт", _iso(-12), "Рецепт на антигистаминный препарат.", None, None),
    ]
    conn.executemany(
        """
        INSERT INTO documents
            (visit_id, doc_type, uploaded_at, description, file_name, file_data)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        documents,
    )

    tasks = [
        ("Сдать общий анализ крови", _iso(6), 0, None),
        ("Измерить давление вечером", _iso(0), 0, None),
        ("Купить витамин D3", _iso(-2), 0, None),
        ("Записаться на повторный приём", _iso(3), 0, None),
        ("Пропить курс магния", _iso(-1), 1, _iso(-1)),
    ]
    conn.executemany(
        """
        INSERT INTO plan_tasks (user_id, title, due_date, done, completed_at)
        VALUES (?, ?, ?, ?, ?)
        """,
        [(user_id, title, due, done, completed) for title, due, done, completed in tasks],
    )

    conn.commit()
