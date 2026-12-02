from __future__ import annotations

from datetime import date, timedelta

import pytest

from medarchve import auth, repository
from medarchve.repository import NotFoundError, RepositoryError


def iso(days: int = 0) -> str:
    return (date.today() + timedelta(days=days)).isoformat()


def test_schema_contains_eight_tables(conn):
    rows = conn.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table'"
    ).fetchall()
    names = {row["name"] for row in rows}
    expected = {
        "users",
        "doctors",
        "visits",
        "analyses",
        "diagnoses",
        "documents",
        "medications",
        "prescriptions",
    }
    assert expected <= names


def test_visit_crud(conn, user, doctor):
    user_id = int(user["id"])
    visit_id = repository.add_visit(
        conn,
        user_id,
        int(doctor["id"]),
        visit_date="20.10.2026",
        conclusion="Первичный осмотр",
    )
    visit = repository.get_visit(conn, user_id, visit_id)
    assert visit["conclusion"] == "Первичный осмотр"
    assert visit["doctor_name"] == "Сидорова Анна Петровна"

    repository.update_visit(
        conn,
        user_id,
        visit_id,
        doctor_id=int(doctor["id"]),
        visit_date="21.10.2026",
        conclusion="Повторный осмотр",
        recommendations="Контроль через месяц.",
    )
    visit = repository.get_visit(conn, user_id, visit_id)
    assert visit["conclusion"] == "Повторный осмотр"
    assert visit["visit_date"] == "2026-10-21"

    repository.delete_visit(conn, user_id, visit_id)
    with pytest.raises(NotFoundError):
        repository.get_visit(conn, user_id, visit_id)


def test_records_are_isolated_between_users(conn, user, other_user, visit):
    other_id = int(other_user["id"])
    assert repository.list_visits(conn, other_id) == []
    assert repository.list_diagnoses(conn, other_id) == []
    assert repository.list_analyses(conn, other_id) == []

    with pytest.raises(NotFoundError):
        repository.get_visit(conn, other_id, int(visit["id"]))
    with pytest.raises(NotFoundError):
        repository.delete_visit(conn, other_id, int(visit["id"]))
    with pytest.raises(NotFoundError):
        repository.add_diagnosis(
            conn,
            other_id,
            "Чужой диагноз",
            visit_id=int(visit["id"]),
        )


def test_visit_deletion_cascades_and_detaches(conn, user, visit):
    user_id = int(user["id"])
    visit_id = int(visit["id"])
    medication = repository.list_medications(conn)[0]

    repository.add_diagnosis(conn, user_id, "Гастрит", visit_id=visit_id)
    repository.add_analysis(conn, user_id, "Общий анализ крови", visit_id=visit_id)
    repository.add_document(
        conn,
        user_id,
        visit_id,
        "Выписка",
        uploaded_at="01.11.2026",
        file_name="doc.txt",
        file_data=b"demo",
    )
    repository.add_prescription(
        conn,
        user_id,
        visit_id,
        int(medication["id"]),
        dose="1 таблетка",
        frequency="1 раз в день",
        start_date="01.11.2026",
    )

    repository.delete_visit(conn, user_id, visit_id)

    assert repository.list_diagnoses(conn, user_id) == []
    assert repository.list_documents(conn, user_id) == []
    assert repository.list_prescriptions(conn, user_id) == []

    analyses = repository.list_analyses(conn, user_id)
    assert len(analyses) == 1
    assert analyses[0]["visit_id"] is None


def test_document_file_roundtrip(conn, user, visit):
    user_id = int(user["id"])
    document_id = repository.add_document(
        conn,
        user_id,
        int(visit["id"]),
        "Результат анализа",
        uploaded_at="01.11.2026",
        description="Кровь",
        file_name="result.txt",
        file_data=b"hello-medarchive",
    )
    assert repository.get_document_file(conn, user_id, document_id) == (
        "result.txt",
        b"hello-medarchive",
    )
    assert repository.list_documents(conn, user_id)[0]["file_size"] > 0

    repository.update_document(
        conn,
        user_id,
        document_id,
        visit_id=int(visit["id"]),
        doc_type="Результат анализа",
        uploaded_at="01.11.2026",
        description="Обновлено",
    )
    assert repository.get_document_file(conn, user_id, document_id) == (
        "result.txt",
        b"hello-medarchive",
    )

    without_file = repository.list_documents(conn, user_id)
    assert without_file[0]["description"] == "Обновлено"


def test_document_without_file(conn, user, visit):
    user_id = int(user["id"])
    document_id = repository.add_document(
        conn, user_id, int(visit["id"]), "Рецепт", uploaded_at="01.11.2026"
    )
    assert repository.get_document_file(conn, user_id, document_id) is None


def test_prescription_statuses(conn, user, visit):
    user_id = int(user["id"])
    medication = repository.list_medications(conn)[0]
    active_id = repository.add_prescription(
        conn, user_id, int(visit["id"]), int(medication["id"]),
        dose="1 таблетка", frequency="1 раз в день",
        start_date=iso(-1), end_date=iso(1),
    )
    planned_id = repository.add_prescription(
        conn, user_id, int(visit["id"]), int(medication["id"]),
        dose="1 таблетка", frequency="1 раз в день",
        start_date=iso(2), end_date=iso(4),
    )
    completed_id = repository.add_prescription(
        conn, user_id, int(visit["id"]), int(medication["id"]),
        dose="1 таблетка", frequency="1 раз в день",
        start_date=iso(-10), end_date=iso(-2),
    )

    rows = {int(row["id"]): row for row in repository.list_prescriptions(conn, user_id)}
    assert repository.prescription_status(rows[active_id]) == repository.ACTIVE
    assert repository.prescription_status(rows[planned_id]) == repository.PLANNED
    assert repository.prescription_status(rows[completed_id]) == repository.COMPLETED

    assert {int(row["id"]) for row in repository.list_prescriptions(conn, user_id, repository.ACTIVE)} == {active_id}
    assert {int(row["id"]) for row in repository.list_prescriptions(conn, user_id, repository.COMPLETED)} == {completed_id}


def test_dashboard_counts_and_sections(conn, user, visit):
    user_id = int(user["id"])
    repository.add_diagnosis(conn, user_id, "ОРВИ", visit_id=int(visit["id"]))
    repository.add_analysis(
        conn, user_id, "Кровь", visit_id=int(visit["id"]), analysis_date="01.11.2026"
    )
    repository.add_document(
        conn, user_id, int(visit["id"]), "Справка", uploaded_at="01.11.2026"
    )
    medication = repository.list_medications(conn)[0]
    repository.add_prescription(
        conn, user_id, int(visit["id"]), int(medication["id"]),
        dose="1 таблетка", frequency="2 раза в день", start_date=iso(-1),
    )

    counts = repository.dashboard_counts(conn, user_id)
    assert counts["diagnoses"] == 1
    assert counts["analyses"] == 1
    assert counts["visits"] == 1
    assert counts["documents"] == 1
    assert counts["active_prescriptions"] == 1

    assert len(repository.recent_events(conn, user_id)) == 3
    assert repository.treatment_plan(conn, user_id)["active"]


def test_doctor_in_use_cannot_be_deleted(conn, user, doctor, visit):
    with pytest.raises(RepositoryError):
        repository.delete_doctor(conn, int(doctor["id"]))


def test_medication_in_use_cannot_be_deleted(conn, user, visit):
    user_id = int(user["id"])
    medication = repository.list_medications(conn)[0]
    repository.add_prescription(
        conn, user_id, int(visit["id"]), int(medication["id"]),
        dose="1 таблетка", frequency="1 раз в день", start_date=iso(-1),
    )
    with pytest.raises(RepositoryError):
        repository.delete_medication(conn, int(medication["id"]))


def test_invalid_prescription_period_is_rejected(conn, user, visit):
    medication = repository.list_medications(conn)[0]
    with pytest.raises(Exception):
        repository.add_prescription(
            conn,
            int(user["id"]),
            int(visit["id"]),
            int(medication["id"]),
            dose="1 таблетка",
            frequency="1 раз в день",
            start_date="10.01.2026",
            end_date="01.01.2026",
        )


def test_update_profile(conn, user):
    user_id = int(user["id"])
    repository.update_profile(
        conn, user_id, "Смирнов Пётр Алексеевич", "02.02.1985", "+7 (911) 222-33-44"
    )
    updated = auth.get_user(conn, user_id)
    assert updated["full_name"] == "Смирнов Пётр Алексеевич"
    assert updated["birth_date"] == "1985-02-02"
    assert updated["phone"] == "+7 (911) 222-33-44"

    with pytest.raises(Exception):
        repository.update_profile(conn, user_id, "Имя", "02.02.1985", "123")
