"""Экран лекарств и назначений."""

from __future__ import annotations

import tkinter as tk

from ... import repository
from ...validators import format_date
from ..dialogs import MedicationDialog, PrescriptionDialog
from ..forms import show_error
from ..theme import COLORS, INTAKE_BADGES, font
from ..widgets import Card, card_header, empty_state, expandable_rows, list_row
from .base import BasePage, stat_row

STATUS_STYLE = {
    repository.ACTIVE: ("Активно", COLORS["green_soft"], COLORS["green"]),
    repository.PLANNED: ("Запланировано", COLORS["amber_soft"], COLORS["amber"]),
    repository.COMPLETED: ("Завершено", COLORS["soft"], COLORS["muted"]),
}


class MedsPage(BasePage):
    title = "Лекарства"
    subtitle = "Ваши препараты и назначения"
    nav_key = "meds"

    def render(self) -> None:
        user_id = int(self.user["id"])
        prescriptions = repository.list_prescriptions(self.conn, user_id)
        active = [row for row in prescriptions if repository.prescription_status(row) == repository.ACTIVE]
        planned = [row for row in prescriptions if repository.prescription_status(row) == repository.PLANNED]
        completed = [row for row in prescriptions if repository.prescription_status(row) == repository.COMPLETED]
        medications = repository.list_medications(self.conn)
        schedule = repository.today_schedule(self.conn, user_id)
        intake = repository.intake_stats(self.conn, user_id)

        stat_row(
            self.content,
            [
                {"icon": "pill", "value": len(active), "label": "Активные назначения"},
                {
                    "icon": "check",
                    "value": f"{intake['taken']}/{intake['total']}",
                    "label": "Принято сегодня",
                },
                {"icon": "clock", "value": intake["missed"], "label": "Пропущено сегодня"},
                {
                    "icon": "bell",
                    "value": intake["next_time"] or "—",
                    "label": "Ближайший приём",
                },
            ],
        )

        left, right = self.two_columns()
        self._active_card(left, active, planned)
        self._completed_card(left, completed)
        self._reminders_card(right, schedule, intake)
        self._medications_card(right, medications)
        self._info_card(right)

    # -- левая колонка ----------------------------------------------------

    def _active_card(self, parent: tk.Frame, active: list, planned: list) -> None:
        card = Card(parent, padding=18)
        card.pack(fill="x", pady=(0, 16))
        card_header(card.body, "Активные назначения", "+ Назначение", self._add)
        if not active and not planned:
            empty_state(card.body, "Активных назначений нет.")
            return

        def render_active(holder: tk.Frame, row) -> None:
            self._prescription_row(holder, row)

        expandable_rows(card.body, active, render_active, limit=5)

        if planned:
            tk.Label(
                card.body,
                text="Запланированные курсы",
                bg=COLORS["card"],
                fg=COLORS["muted"],
                font=font(9, "bold"),
                anchor="w",
            ).pack(fill="x", pady=(10, 2))

            def render_planned(holder: tk.Frame, row) -> None:
                self._prescription_row(holder, row)

            expandable_rows(card.body, planned, render_planned, limit=5)

    def _completed_card(self, parent: tk.Frame, completed: list) -> None:
        card = Card(parent, padding=18)
        card.pack(fill="x", pady=(0, 16))
        card_header(card.body, "Завершённые курсы")
        if not completed:
            empty_state(card.body, "Завершённых курсов пока нет.")
            return

        def render_row(holder: tk.Frame, row) -> None:
            self._prescription_row(holder, row)

        expandable_rows(card.body, completed, render_row, limit=5)

    def _prescription_row(self, parent: tk.Frame, row) -> None:
        status = repository.prescription_status(row)
        label = STATUS_STYLE[status]
        end = format_date(row["end_date"], "бессрочно")
        subtitle = f"{row['dose']} · {row['frequency']} · до {end}"
        list_row(
            parent,
            title=row["medication_name"],
            subtitle=subtitle,
            icon="pill",
            badge=label,
            actions=[
                ("edit", lambda r=row: self._edit(r)),
                ("trash", lambda r=row: self._delete(r)),
            ],
        )

    # -- правая колонка ---------------------------------------------------

    def _reminders_card(self, parent: tk.Frame, schedule: list, intake: dict) -> None:
        card = Card(parent, padding=18)
        card.pack(fill="x", pady=(0, 16))
        card_header(card.body, "Расписание на сегодня")
        if not schedule:
            empty_state(card.body, "На сегодня приёмов нет — активных курсов не найдено.")
            return

        self._progress(card.body, intake)

        def render_row(holder: tk.Frame, item: dict) -> None:
            label = INTAKE_BADGES[item["status"]]
            list_row(
                holder,
                title=f"{item['time']} · {item['medication_name']}",
                subtitle=f"{item['dose']} · {item['frequency']}",
                icon="bell",
                badge=label,
                on_click=lambda i=item: self._toggle_intake(i),
            )

        expandable_rows(card.body, schedule, render_row, limit=6)
        tk.Label(
            card.body,
            text="Нажмите на строку, чтобы отметить приём.",
            bg=COLORS["card"],
            fg=COLORS["muted_light"],
            font=font(9),
            anchor="w",
        ).pack(fill="x", pady=(8, 0))

    def _progress(self, parent: tk.Misc, intake: dict) -> None:
        wrap = tk.Frame(parent, bg=COLORS["card"])
        wrap.pack(fill="x", pady=(0, 6))

        track = tk.Frame(wrap, bg=COLORS["soft"], height=8)
        track.pack(fill="x")
        track.pack_propagate(False)
        if intake["total"]:
            fill = tk.Frame(track, bg=COLORS["green"])
            fill.place(x=0, y=0, relwidth=intake["taken"] / intake["total"], relheight=1)

        tk.Label(
            wrap,
            text=f"Принято {intake['taken']} из {intake['total']} · {intake['percent']}%",
            bg=COLORS["card"],
            fg=COLORS["muted"],
            font=font(9),
            anchor="w",
        ).pack(fill="x", pady=(4, 0))

    def _medications_card(self, parent: tk.Frame, medications: list) -> None:
        card = Card(parent, padding=18)
        card.pack(fill="x", pady=(0, 16))
        card_header(card.body, "Справочник лекарств", "+ Лекарство", self._add_medication)
        if not medications:
            empty_state(card.body, "Справочник пуст.")
            return

        def render_row(holder: tk.Frame, medication) -> None:
            usage = int(medication["prescription_count"])
            list_row(
                holder,
                title=medication["name"],
                subtitle=medication["description"] or "без описания",
                icon="pill",
                right=f"{usage} назнач." if usage else "не используется",
                actions=[
                    ("edit", lambda m=medication: self._edit_medication(m)),
                    ("trash", lambda m=medication: self._delete_medication(m)),
                ],
            )

        expandable_rows(card.body, medications, render_row, limit=5)

    def _info_card(self, parent: tk.Frame) -> None:
        card = Card(parent, padding=18)
        card.pack(fill="x", pady=(0, 16))
        card_header(card.body, "Информация о назначениях")
        tk.Label(
            card.body,
            text=(
                "Соблюдайте дозировку и расписание, указанные врачом. "
                "Изменяйте назначения только после консультации со специалистом. "
                "Активные курсы автоматически завершаются по дате окончания. "
                "Напоминания работают, пока приложение открыто."
            ),
            bg=COLORS["card"],
            fg=COLORS["muted"],
            font=font(9),
            wraplength=330,
            justify="left",
            anchor="w",
        ).pack(fill="x")

    # -- действия ---------------------------------------------------------

    def _toggle_intake(self, item: dict) -> None:
        try:
            repository.toggle_intake(
                self.conn,
                int(self.user["id"]),
                int(item["prescription_id"]),
                item["time"],
            )
        except repository.RepositoryError as exc:
            show_error(self, str(exc))
            return
        self.refresh()

    def _add(self) -> None:
        dialog = PrescriptionDialog(self, self.conn, int(self.user["id"]))
        if dialog.show():
            self.refresh()

    def _edit(self, row) -> None:
        dialog = PrescriptionDialog(
            self, self.conn, int(self.user["id"]), prescription=row
        )
        if dialog.show():
            self.refresh()

    def _delete(self, row) -> None:
        if not self.confirm_delete(
            f"Удалить назначение «{row['medication_name']}»?"
        ):
            return
        try:
            repository.delete_prescription(
                self.conn, int(self.user["id"]), int(row["id"])
            )
        except repository.RepositoryError as exc:
            show_error(self, str(exc))
            return
        self.refresh()

    def _add_medication(self) -> None:
        dialog = MedicationDialog(self, self.conn)
        if dialog.show():
            self.refresh()

    def _edit_medication(self, medication) -> None:
        dialog = MedicationDialog(self, self.conn, medication=medication)
        if dialog.show():
            self.refresh()

    def _delete_medication(self, medication) -> None:
        if not self.confirm_delete(
            f"Удалить лекарство «{medication['name']}» из справочника?"
        ):
            return
        try:
            repository.delete_medication(self.conn, int(medication["id"]))
        except repository.RepositoryError as exc:
            show_error(self, str(exc))
            return
        self.refresh()
