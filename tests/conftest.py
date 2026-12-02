from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from medarchve import auth, repository  # noqa: E402
from medarchve.database import connect, init_db  # noqa: E402


@pytest.fixture()
def conn(tmp_path):
    connection = connect(tmp_path / "test.db")
    init_db(connection, seed_demo=False)
    yield connection
    connection.close()


@pytest.fixture()
def user(conn):
    return auth.register(
        conn,
        login="test_user",
        password="secret1",
        password_repeat="secret1",
        full_name="Иванов Иван Иванович",
        birth_date="01.01.1990",
        phone="+7 (900) 123-45-67",
    )


@pytest.fixture()
def other_user(conn):
    return auth.register(
        conn,
        login="other_user",
        password="secret2",
        password_repeat="secret2",
        full_name="Петрова Мария Сергеевна",
    )


@pytest.fixture()
def doctor(conn):
    doctor_id = repository.add_doctor(conn, "Сидорова Анна Петровна", "Терапевт")
    return repository.list_doctors(conn)[0] if doctor_id else None


@pytest.fixture()
def visit(conn, user, doctor):
    visit_id = repository.add_visit(
        conn,
        int(user["id"]),
        int(doctor["id"]),
        visit_date="01.11.2026",
        conclusion="ОРВИ",
        recommendations="Пить больше жидкости.",
    )
    return repository.get_visit(conn, int(user["id"]), visit_id)
