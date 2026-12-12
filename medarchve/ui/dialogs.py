"""Диалоги добавления и редактирования медицинских записей."""

from __future__ import annotations

import os
import tkinter as tk
from tkinter import filedialog

from .. import repository
from ..validators import format_date, today_iso
from .forms import Choice, FormDialog, form_entry, form_text, show_error
from .theme import COLORS, font
from .widgets import make_button

MAX_FILE_SIZE = 10 * 1024 * 1024


def _doctor_options(conn) -> list[tuple[int, str]]:
    return [
        (int(row["id"]), f"{row['full_name']} — {row['specialization']}")
        for row in repository.list_doctors(conn)
    ]


def _visit_options(conn, user_id: int) -> list[tuple[int, str]]:
    return [
        (
            int(row["id"]),
            f"{format_date(row['visit_date'])} — {row['doctor_name']}",
        )
        for row in repository.list_visits(conn, user_id)
    ]


def _medication_options(conn) -> list[tuple[int, str]]:
    return [
        (int(row["id"]), str(row["name"])) for row in repository.list_medications(conn)
    ]


class DoctorDialog(FormDialog):
    def __init__(self, parent: tk.Misc, conn, doctor=None):
        super().__init__(
            parent,
            "Редактирование врача" if doctor else "Новый врач",
            "Врач указывается в посещениях и заключениях.",
            width=480,
        )
        self.conn = conn
        self.doctor_id = int(doctor["id"]) if doctor else None
        self.name_entry = form_entry(
            self.form, doctor["full_name"] if doctor else ""
        )
        self.spec_entry = form_entry(
            self.form, doctor["specialization"] if doctor else ""
        )
        self.add_field("ФИО врача", self.name_entry, required=True)
        self.add_field("Специализация", self.spec_entry, required=True)

    def on_submit(self) -> None:
        name = self.name_entry.get()
        specialization = self.spec_entry.get()
        if self.doctor_id is None:
            self.result = repository.add_doctor(self.conn, name, specialization)
        else:
            repository.update_doctor(
                self.conn, self.doctor_id, name, specialization
            )
            self.result = self.doctor_id
        self.destroy()


class MedicationDialog(FormDialog):
    def __init__(self, parent: tk.Misc, conn, medication=None):
        super().__init__(
            parent,
            "Редактирование лекарства" if medication else "Новое лекарство",
            "Препарат появится в справочнике и станет доступен в назначениях.",
            width=480,
        )
        self.conn = conn
        self.medication_id = int(medication["id"]) if medication else None
        self.name_entry = form_entry(
            self.form, medication["name"] if medication else ""
        )
        self.description_entry = form_text(
            self.form, (medication["description"] or "") if medication else "", height=3
        )
        self.add_field("Название препарата", self.name_entry, required=True)
        self.add_field("Описание", self.description_entry)

    def on_submit(self) -> None:
        name = self.name_entry.get()
        description = self.description_entry.get("1.0", "end").strip()
        if self.medication_id is None:
            self.result = repository.add_medication(self.conn, name, description)
        else:
            repository.update_medication(
                self.conn, self.medication_id, name, description
            )
            self.result = self.medication_id
        self.destroy()


class VisitDialog(FormDialog):
    def __init__(self, parent: tk.Misc, conn, user_id: int, visit=None):
        super().__init__(
            parent,
            "Редактирование посещения" if visit else "Новое посещение",
            "Посещение связывает врача, диагнозы, анализы и назначения.",
            width=540,
        )
        self.conn = conn
        self.user_id = user_id
        self.visit_id = int(visit["id"]) if visit else None

        doctor_row = tk.Frame(self.form, bg=COLORS["card"])
        self.doctor_choice = Choice(
            doctor_row,
            _doctor_options(conn),
            int(visit["doctor_id"]) if visit else None,
        )
        self.doctor_choice.pack(side="left", fill="x", expand=True)
        make_button(doctor_row, "+ Врач", self._new_doctor, style="secondary").pack(
            side="right", padx=(6, 0)
        )

        self.date_entry = form_entry(
            self.form,
            format_date(visit["visit_date"]) if visit else format_date(today_iso()),
        )
        self.conclusion_entry = form_text(
            self.form, (visit["conclusion"] or "") if visit else "", height=3
        )
        self.recommendations_entry = form_text(
            self.form, (visit["recommendations"] or "") if visit else "", height=3
        )

        self.add_field("Врач", doctor_row, required=True)
        self.add_field("Дата посещения", self.date_entry, hint="ДД.ММ.ГГГГ", required=True)
        self.add_field("Заключение", self.conclusion_entry)
        self.add_field("Рекомендации", self.recommendations_entry)

    def _new_doctor(self) -> None:
        dialog = DoctorDialog(self, self.conn)
        new_id = dialog.show()
        if new_id:
            self.doctor_choice.set_options(_doctor_options(self.conn), current_id=new_id)

    def on_submit(self) -> None:
        doctor_id = self.doctor_choice.get_id()
        if doctor_id is None:
            self.set_error("Выберите врача или добавьте нового.")
            return
        data = dict(
            doctor_id=doctor_id,
            visit_date=self.date_entry.get(),
            conclusion=self.conclusion_entry.get("1.0", "end").strip(),
            recommendations=self.recommendations_entry.get("1.0", "end").strip(),
        )
        if self.visit_id is None:
            self.result = repository.add_visit(self.conn, self.user_id, **data)
        else:
            repository.update_visit(
                self.conn, self.user_id, self.visit_id, **data
            )
            self.result = self.visit_id
        self.destroy()


class DiagnosisDialog(FormDialog):
    def __init__(self, parent: tk.Misc, conn, user_id: int, diagnosis=None):
        super().__init__(
            parent,
            "Редактирование диагноза" if diagnosis else "Новый диагноз",
            "Диагноз можно связать с конкретным посещением врача.",
            width=520,
        )
        self.conn = conn
        self.user_id = user_id
        self.diagnosis_id = int(diagnosis["id"]) if diagnosis else None

        self.name_entry = form_entry(
            self.form, diagnosis["name"] if diagnosis else ""
        )
        self.date_entry = form_entry(
            self.form,
            format_date(diagnosis["diagnosed_at"])
            if diagnosis and diagnosis["diagnosed_at"]
            else format_date(today_iso()),
        )
        self.visit_choice = Choice(
            self.form,
            _visit_options(conn, user_id),
            int(diagnosis["visit_id"]) if diagnosis and diagnosis["visit_id"] else None,
            optional=True,
        )
        self.description_entry = form_text(
            self.form, (diagnosis["description"] or "") if diagnosis else "", height=3
        )

        self.add_field("Название диагноза", self.name_entry, required=True)
        self.add_field("Дата установки", self.date_entry, hint="ДД.ММ.ГГГГ")
        self.add_field("Посещение", self.visit_choice)
        self.add_field("Описание", self.description_entry)

    def on_submit(self) -> None:
        data = dict(
            name=self.name_entry.get(),
            diagnosed_at=self.date_entry.get(),
            description=self.description_entry.get("1.0", "end").strip(),
            visit_id=self.visit_choice.get_id(),
        )
        if self.diagnosis_id is None:
            self.result = repository.add_diagnosis(self.conn, self.user_id, **data)
        else:
            repository.update_diagnosis(
                self.conn, self.user_id, self.diagnosis_id, **data
            )
            self.result = self.diagnosis_id
        self.destroy()


class AnalysisDialog(FormDialog):
    def __init__(self, parent: tk.Misc, conn, user_id: int, analysis=None):
        super().__init__(
            parent,
            "Редактирование анализа" if analysis else "Новый анализ",
            "Сохранённые результаты анализов доступны в медицинской карте.",
            width=540,
        )
        self.conn = conn
        self.user_id = user_id
        self.analysis_id = int(analysis["id"]) if analysis else None

        self.name_entry = form_entry(
            self.form, analysis["name"] if analysis else ""
        )
        self.add_field("Название анализа", self.name_entry, required=True)

        place_column, date_column = self.inline_columns(2)
        self.place_entry = form_entry(
            place_column, (analysis["place"] or "") if analysis else ""
        )
        self.date_entry = form_entry(
            date_column,
            format_date(analysis["analysis_date"])
            if analysis and analysis["analysis_date"]
            else format_date(today_iso()),
        )
        self.add_field(
            "Место проведения",
            self.place_entry,
            "например, поликлиника №1",
            parent=place_column,
        )
        self.add_field(
            "Дата анализа",
            self.date_entry,
            "ДД.ММ.ГГГГ, можно не заполнять",
            parent=date_column,
        )

        self.visit_choice = Choice(
            self.form,
            _visit_options(conn, user_id),
            int(analysis["visit_id"]) if analysis and analysis["visit_id"] else None,
            optional=True,
        )
        self.result_entry = form_text(
            self.form, (analysis["result"] or "") if analysis else "", height=2
        )
        self.norm_entry = form_entry(
            self.form, (analysis["norm"] or "") if analysis else ""
        )

        self.add_field("Посещение", self.visit_choice)
        self.add_field("Результат", self.result_entry)
        self.add_field("Норма", self.norm_entry)

    def on_submit(self) -> None:
        data = dict(
            name=self.name_entry.get(),
            place=self.place_entry.get(),
            analysis_date=self.date_entry.get(),
            result=self.result_entry.get("1.0", "end").strip(),
            norm=self.norm_entry.get(),
            visit_id=self.visit_choice.get_id(),
        )
        if self.analysis_id is None:
            self.result = repository.add_analysis(self.conn, self.user_id, **data)
        else:
            repository.update_analysis(
                self.conn, self.user_id, self.analysis_id, **data
            )
            self.result = self.analysis_id
        self.destroy()


class PrescriptionDialog(FormDialog):
    def __init__(self, parent: tk.Misc, conn, user_id: int, prescription=None):
        super().__init__(
            parent,
            "Редактирование назначения" if prescription else "Новое назначение",
            "Назначение связывает лекарство с посещением и периодом приёма.",
            width=560,
        )
        self.conn = conn
        self.user_id = user_id
        self.prescription_id = int(prescription["id"]) if prescription else None

        visit_row = tk.Frame(self.form, bg=COLORS["card"])
        self.visit_choice = Choice(
            visit_row,
            _visit_options(conn, user_id),
            int(prescription["visit_id"])
            if prescription
            else None,
        )
        self.visit_choice.pack(side="left", fill="x", expand=True)
        make_button(
            visit_row, "Новое посещение", self._new_visit, style="secondary"
        ).pack(side="right", padx=(6, 0))

        medication_row = tk.Frame(self.form, bg=COLORS["card"])
        self.medication_choice = Choice(
            medication_row,
            _medication_options(conn),
            int(prescription["medication_id"]) if prescription else None,
        )
        self.medication_choice.pack(side="left", fill="x", expand=True)
        make_button(
            medication_row, "+ Лекарство", self._new_medication, style="secondary"
        ).pack(side="right", padx=(6, 0))

        self.add_field("Посещение", visit_row, required=True)
        self.add_field("Лекарство", medication_row, required=True)

        dose_column, frequency_column = self.inline_columns(2)
        self.dose_entry = form_entry(
            dose_column, prescription["dose"] if prescription else ""
        )
        self.frequency_entry = form_entry(
            frequency_column, prescription["frequency"] if prescription else ""
        )
        self.add_field(
            "Дозировка",
            self.dose_entry,
            "например, 100 мг",
            required=True,
            parent=dose_column,
        )
        self.add_field(
            "Кратность приёма",
            self.frequency_entry,
            "например, 1 раз в день",
            required=True,
            parent=frequency_column,
        )

        start_column, end_column = self.inline_columns(2)
        self.start_entry = form_entry(
            start_column,
            format_date(prescription["start_date"])
            if prescription
            else format_date(today_iso()),
        )
        self.end_entry = form_entry(
            end_column,
            format_date(prescription["end_date"])
            if prescription and prescription["end_date"]
            else "",
        )
        self.add_field(
            "Дата начала",
            self.start_entry,
            "ДД.ММ.ГГГГ",
            required=True,
            parent=start_column,
        )
        self.add_field(
            "Дата окончания",
            self.end_entry,
            "необязательно, ДД.ММ.ГГГГ",
            parent=end_column,
        )

        self.description_entry = form_text(
            self.form, (prescription["description"] or "") if prescription else "", height=2
        )
        self.add_field("Дополнительные указания", self.description_entry)

    def _new_visit(self) -> None:
        dialog = VisitDialog(self, self.conn, self.user_id)
        new_id = dialog.show()
        if new_id:
            self.visit_choice.set_options(
                _visit_options(self.conn, self.user_id), current_id=new_id
            )

    def _new_medication(self) -> None:
        dialog = MedicationDialog(self, self.conn)
        new_id = dialog.show()
        if new_id:
            self.medication_choice.set_options(
                _medication_options(self.conn), current_id=new_id
            )

    def on_submit(self) -> None:
        visit_id = self.visit_choice.get_id()
        medication_id = self.medication_choice.get_id()
        if visit_id is None:
            self.set_error("Выберите посещение или добавьте новое.")
            return
        if medication_id is None:
            self.set_error("Выберите лекарство.")
            return
        data = dict(
            visit_id=visit_id,
            medication_id=medication_id,
            dose=self.dose_entry.get(),
            frequency=self.frequency_entry.get(),
            start_date=self.start_entry.get(),
            end_date=self.end_entry.get(),
            description=self.description_entry.get("1.0", "end").strip(),
        )
        if self.prescription_id is None:
            self.result = repository.add_prescription(
                self.conn, self.user_id, **data
            )
        else:
            repository.update_prescription(
                self.conn, self.user_id, self.prescription_id, **data
            )
            self.result = self.prescription_id
        self.destroy()


class TaskDialog(FormDialog):
    def __init__(self, parent: tk.Misc, conn, user_id: int, task=None):
        super().__init__(
            parent,
            "Редактирование задачи" if task else "Новая задача",
            "Задача — это дело по лечению: сдать анализ, записаться к врачу, "
            "начать курс. Срок можно не указывать.",
            width=520,
        )
        self.conn = conn
        self.user_id = user_id
        self.task_id = int(task["id"]) if task else None

        self.title_entry = form_entry(self.form, task["title"] if task else "")
        self.add_field(
            "Что нужно сделать",
            self.title_entry,
            "например, сдать анализ крови",
            required=True,
        )

        self.due_entry = form_entry(
            self.form,
            format_date(task["due_date"], "")
            if task and task["due_date"]
            else "",
        )
        self.add_field("Срок", self.due_entry, "необязательно, ДД.ММ.ГГГГ")

    def on_submit(self) -> None:
        data = dict(
            title=self.title_entry.get(),
            due_date=self.due_entry.get(),
        )
        if self.task_id is None:
            self.result = repository.add_task(self.conn, self.user_id, **data)
        else:
            repository.update_task(
                self.conn, self.user_id, self.task_id, **data
            )
            self.result = self.task_id
        self.destroy()


class DocumentDialog(FormDialog):
    def __init__(self, parent: tk.Misc, conn, user_id: int, document=None):
        super().__init__(
            parent,
            "Редактирование документа" if document else "Новый документ",
            "Документ хранится в базе данных вместе с вложенным файлом.",
            width=540,
        )
        self.conn = conn
        self.user_id = user_id
        self.document_id = int(document["id"]) if document else None
        self.new_file_name: str | None = None
        self.new_file_data: bytes | None = None

        self.type_entry = form_entry(
            self.form, document["doc_type"] if document else ""
        )
        self.date_entry = form_entry(
            self.form,
            format_date(document["uploaded_at"])
            if document
            else format_date(today_iso()),
        )
        self.visit_choice = Choice(
            self.form,
            _visit_options(conn, user_id),
            int(document["visit_id"]) if document else None,
        )
        self.description_entry = form_text(
            self.form, (document["description"] or "") if document else "", height=2
        )

        file_row = tk.Frame(self.form, bg=COLORS["card"])
        self.file_label = tk.Label(
            file_row,
            text=document["file_name"] if document and document["file_name"] else "Файл не выбран",
            bg=COLORS["card"],
            fg=COLORS["muted"],
            font=font(9),
            anchor="w",
        )
        self.file_label.pack(side="left", fill="x", expand=True)
        make_button(file_row, "Выбрать файл", self._choose_file, style="secondary").pack(
            side="right"
        )

        self.add_field("Тип документа", self.type_entry, required=True)
        self.add_field("Дата загрузки", self.date_entry, hint="ДД.ММ.ГГГГ", required=True)
        self.add_field("Посещение", self.visit_choice, required=True)
        self.add_field("Описание", self.description_entry)
        self.add_field("Вложение", file_row)

    def _choose_file(self) -> None:
        path = filedialog.askopenfilename(parent=self)
        if not path:
            return
        try:
            size = os.path.getsize(path)
            if size > MAX_FILE_SIZE:
                show_error(self, "Размер файла не должен превышать 10 МБ.")
                return
            with open(path, "rb") as handle:
                self.new_file_data = handle.read()
        except OSError as exc:
            show_error(self, f"Не удалось прочитать файл: {exc}")
            return
        self.new_file_name = os.path.basename(path)
        self.file_label.configure(text=self.new_file_name)

    def on_submit(self) -> None:
        visit_id = self.visit_choice.get_id()
        if visit_id is None:
            self.set_error("Выберите посещение для документа.")
            return
        data = dict(
            visit_id=visit_id,
            doc_type=self.type_entry.get(),
            uploaded_at=self.date_entry.get(),
            description=self.description_entry.get("1.0", "end").strip(),
            file_name=self.new_file_name,
            file_data=self.new_file_data,
        )
        if self.document_id is None:
            self.result = repository.add_document(self.conn, self.user_id, **data)
        else:
            repository.update_document(
                self.conn, self.user_id, self.document_id, **data
            )
            self.result = self.document_id
        self.destroy()
