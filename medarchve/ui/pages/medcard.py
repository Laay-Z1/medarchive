"""Медицинская карта: личные данные, диагнозы, анализы и посещения."""

from __future__ import annotations

import tkinter as tk

from ... import repository
from ...validators import format_date, today_iso
from ..dialogs import AnalysisDialog, DiagnosisDialog, DoctorDialog, VisitDialog
from ..forms import show_error
from ..theme import COLORS, font
from ..widgets import Card, card_header, empty_state, list_row, make_button
from .base import BasePage, stat_row


class MedcardPage(BasePage):
    title = "Медицинская карта"
    subtitle = "Ваша медицинская история в одном месте"
    nav_key = "medcard"

    def render(self) -> None:
        user_id = int(self.user["id"])
        counts = repository.dashboard_counts(self.conn, user_id)
        stat_row(
            self.content,
            [
                {"icon": "plus", "value": counts["diagnoses"], "label": "Диагнозы"},
                {"icon": "flask", "value": counts["analyses"], "label": "Анализы"},
                {"icon": "stethoscope", "value": counts["visits"], "label": "Посещения"},
                {
                    "icon": "document",
                    "value": counts["documents"],
                    "label": "Документы",
                    "command": lambda: self.go("documents"),
                },
            ],
        )

        left, right = self.two_columns()
        self._personal_data(left)
        self._diagnoses(left)
        self._analyses(left)
        self._doctors(right)
        self._visits(right)
        self._documents(right)

    # -- левая колонка ----------------------------------------------------

    def _personal_data(self, parent: tk.Frame) -> None:
        card = Card(parent, padding=18)
        card.pack(fill="x", pady=(0, 16))
        card_header(
            card.body, "Личные данные", "Настройки →", lambda: self.go("settings")
        )
        for label, value in (
            ("ФИО", self.user["full_name"]),
            ("Дата рождения", format_date(self.user["birth_date"])),
            ("Телефон", self.user["phone"] or "—"),
        ):
            row = tk.Frame(card.body, bg=COLORS["card"])
            row.pack(fill="x", pady=3)
            tk.Label(
                row, text=label, bg=COLORS["card"], fg=COLORS["muted"],
                font=font(9), anchor="w", width=16
            ).pack(side="left")
            tk.Label(
                row, text=value or "—", bg=COLORS["card"], fg=COLORS["text"],
                font=font(10, "bold"), anchor="e"
            ).pack(side="right")

    def _diagnoses(self, parent: tk.Frame) -> None:
        user_id = int(self.user["id"])
        diagnoses = repository.list_diagnoses(self.conn, user_id)
        card = Card(parent, padding=18)
        card.pack(fill="x", pady=(0, 16))
        card_header(card.body, "Диагнозы", "+ Добавить", self._add_diagnosis)
        if not diagnoses:
            empty_state(card.body, "Диагнозы пока не добавлены.")
            return
        for diagnosis in diagnoses:
            subtitle_parts = [format_date(diagnosis["diagnosed_at"])]
            if diagnosis["description"]:
                subtitle_parts.append(diagnosis["description"])
            if diagnosis["doctor_name"]:
                subtitle_parts.append(diagnosis["doctor_name"])
            list_row(
                card.body,
                title=diagnosis["name"],
                subtitle=" · ".join(part for part in subtitle_parts if part),
                icon="plus",
                actions=[
                    ("edit", lambda d=diagnosis: self._edit_diagnosis(d)),
                    ("trash", lambda d=diagnosis: self._delete_diagnosis(d)),
                ],
            )

    def _analyses(self, parent: tk.Frame) -> None:
        user_id = int(self.user["id"])
        analyses = repository.list_analyses(self.conn, user_id)
        card = Card(parent, padding=18)
        card.pack(fill="x", pady=(0, 16))
        card_header(card.body, "Анализы", "+ Добавить", self._add_analysis)
        if not analyses:
            empty_state(card.body, "Результаты анализов пока не добавлены.")
            return

        rows_box = tk.Frame(card.body, bg=COLORS["card"])
        rows_box.pack(fill="x")
        hidden_rows: list[tk.Frame] = []
        for index, analysis in enumerate(analyses):
            result = analysis["result"] or "результат ожидается"
            row = list_row(
                rows_box,
                title=analysis["name"],
                subtitle=f"{format_date(analysis['analysis_date'])} · {analysis['place'] or 'место не указано'} · {result}",
                icon="flask",
                actions=[
                    ("edit", lambda a=analysis: self._edit_analysis(a)),
                    ("trash", lambda a=analysis: self._delete_analysis(a)),
                ],
            )
            if index >= 5:
                row.pack_forget()
                hidden_rows.append(row)

        if not hidden_rows:
            return

        expanded = bool(getattr(self, "_analyses_expanded", False))
        count = len(hidden_rows)
        if expanded:
            for row in hidden_rows:
                row.pack(fill="x", pady=2)

        def toggle() -> None:
            nonlocal expanded
            expanded = not expanded
            self._analyses_expanded = expanded
            if expanded:
                for row in hidden_rows:
                    row.pack(fill="x", pady=2)
                button.configure(text="Свернуть")
            else:
                for row in hidden_rows:
                    row.pack_forget()
                button.configure(text=f"Ещё {count}")

        button = make_button(
            card.body,
            "Свернуть" if expanded else f"Ещё {count}",
            toggle,
            style="ghost",
        )
        button.pack(anchor="w", pady=(4, 0))

    # -- правая колонка ---------------------------------------------------

    def _doctors(self, parent: tk.Frame) -> None:
        user_id = int(self.user["id"])
        doctors = repository.only_doctors_of_user(self.conn, user_id)
        card = Card(parent, padding=18)
        card.pack(fill="x", pady=(0, 16))
        card_header(card.body, "Лечащие врачи", "+ Врач", self._add_doctor)
        if not doctors:
            empty_state(card.body, "Врачи появятся после добавления посещения.")
            return
        for doctor in doctors:
            list_row(
                card.body,
                title=doctor["full_name"],
                subtitle=doctor["specialization"],
                icon="user",
                right=f"{doctor['visit_count']} посещ.",
                actions=[
                    ("edit", lambda d=doctor: self._edit_doctor(d)),
                    ("trash", lambda d=doctor: self._delete_doctor(d)),
                ],
            )

    def _visits(self, parent: tk.Frame) -> None:
        user_id = int(self.user["id"])
        visits = repository.list_visits(self.conn, user_id)
        card = Card(parent, padding=18)
        card.pack(fill="x", pady=(0, 16))
        card_header(card.body, "История посещений", "+ Посещение", self._add_visit)
        if not visits:
            empty_state(card.body, "Посещения пока не добавлены.")
            return
        for visit in visits:
            planned = (visit["visit_date"] or "") >= today_iso()
            subtitle_parts = [format_date(visit["visit_date"]), visit["doctor_name"]]
            if visit["conclusion"]:
                subtitle_parts.append(visit["conclusion"])
            list_row(
                card.body,
                title=visit["doctor_specialization"] or "Посещение врача",
                subtitle=" · ".join(subtitle_parts),
                icon="stethoscope",
                badge=("Запланировано", COLORS["amber_soft"], COLORS["amber"])
                if planned
                else None,
                actions=[
                    ("edit", lambda v=visit: self._edit_visit(v)),
                    ("trash", lambda v=visit: self._delete_visit(v)),
                ],
            )

    def _documents(self, parent: tk.Frame) -> None:
        user_id = int(self.user["id"])
        documents = repository.list_documents(self.conn, user_id)
        card = Card(parent, padding=18)
        card.pack(fill="x", pady=(0, 16))
        card_header(
            card.body, "Медицинские документы", "Все документы →", lambda: self.go("documents")
        )
        if not documents:
            empty_state(card.body, "Документы пока не добавлены.")
            return
        for document in documents[:3]:
            list_row(
                card.body,
                title=document["doc_type"],
                subtitle=f"{format_date(document['uploaded_at'])} · {document['description'] or 'без описания'}",
                icon="document",
                badge=("Файл", COLORS["soft"], COLORS["muted"])
                if document["file_size"]
                else None,
                on_click=lambda: self.go("documents"),
            )

    # -- действия ---------------------------------------------------------

    def _add_diagnosis(self) -> None:
        dialog = DiagnosisDialog(self, self.conn, int(self.user["id"]))
        if dialog.show():
            self.refresh()

    def _edit_diagnosis(self, diagnosis) -> None:
        dialog = DiagnosisDialog(
            self, self.conn, int(self.user["id"]), diagnosis=diagnosis
        )
        if dialog.show():
            self.refresh()

    def _delete_diagnosis(self, diagnosis) -> None:
        if not self.confirm_delete(f"Удалить диагноз «{diagnosis['name']}»?"):
            return
        try:
            repository.delete_diagnosis(
                self.conn, int(self.user["id"]), int(diagnosis["id"])
            )
        except repository.RepositoryError as exc:
            show_error(self, str(exc))
            return
        self.refresh()

    def _add_analysis(self) -> None:
        dialog = AnalysisDialog(self, self.conn, int(self.user["id"]))
        if dialog.show():
            self.refresh()

    def _edit_analysis(self, analysis) -> None:
        dialog = AnalysisDialog(
            self, self.conn, int(self.user["id"]), analysis=analysis
        )
        if dialog.show():
            self.refresh()

    def _delete_analysis(self, analysis) -> None:
        if not self.confirm_delete(f"Удалить анализ «{analysis['name']}»?"):
            return
        try:
            repository.delete_analysis(
                self.conn, int(self.user["id"]), int(analysis["id"])
            )
        except repository.RepositoryError as exc:
            show_error(self, str(exc))
            return
        self.refresh()

    def _add_doctor(self) -> None:
        dialog = DoctorDialog(self, self.conn)
        if dialog.show():
            self.refresh()

    def _edit_doctor(self, doctor) -> None:
        dialog = DoctorDialog(self, self.conn, doctor=doctor)
        if dialog.show():
            self.refresh()

    def _delete_doctor(self, doctor) -> None:
        if not self.confirm_delete(f"Удалить врача «{doctor['full_name']}»?"):
            return
        try:
            repository.delete_doctor(self.conn, int(doctor["id"]))
        except repository.RepositoryError as exc:
            show_error(self, str(exc))
            return
        self.refresh()

    def _add_visit(self) -> None:
        dialog = VisitDialog(self, self.conn, int(self.user["id"]))
        if dialog.show():
            self.refresh()

    def _edit_visit(self, visit) -> None:
        dialog = VisitDialog(self, self.conn, int(self.user["id"]), visit=visit)
        if dialog.show():
            self.refresh()

    def _delete_visit(self, visit) -> None:
        if not self.confirm_delete(
            f"Удалить посещение от {format_date(visit['visit_date'])}?\n"
            "Связанные диагнозы, анализы, документы и назначения тоже будут удалены."
        ):
            return
        try:
            repository.delete_visit(
                self.conn, int(self.user["id"]), int(visit["id"])
            )
        except repository.RepositoryError as exc:
            show_error(self, str(exc))
            return
        self.refresh()
