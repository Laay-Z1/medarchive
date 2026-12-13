"""Главная страница: сводка, события и напоминания."""

from __future__ import annotations

import tkinter as tk

from ... import repository
from ...validators import format_date, human_days
from ..dialogs import AnalysisDialog, DocumentDialog, PrescriptionDialog, VisitDialog
from ..forms import show_error
from ..theme import COLORS, INTAKE_BADGES, font
from ..widgets import (
    Card,
    card_header,
    draw_icon,
    empty_state,
    expandable_rows,
    list_row,
    make_button,
)
from .base import BasePage, stat_row


class HomePage(BasePage):
    title = "Главная"
    subtitle = "Краткая сводка медицинской информации"
    nav_key = "home"

    def page_title(self) -> str:
        parts = (self.user["full_name"] or "").split()
        name = parts[1] if len(parts) > 1 else (parts[0] if parts else self.user["login"])
        return f"Здравствуйте, {name}!"

    def page_subtitle(self) -> str:
        return "Ваш медицинский архив"

    def render(self) -> None:
        counts = repository.dashboard_counts(self.conn, int(self.user["id"]))
        recent = repository.recent_events(self.conn, int(self.user["id"]), limit=50)
        upcoming = repository.upcoming_events(self.conn, int(self.user["id"]), limit=50)

        stat_row(
            self.content,
            [
                {
                    "icon": "plus",
                    "value": counts["diagnoses"],
                    "label": "Диагнозы",
                    "weight": 9,
                    "command": lambda: self.go("medcard"),
                },
                {
                    "icon": "flask",
                    "value": counts["analyses"],
                    "label": "Анализы",
                    "command": lambda: self.go("medcard"),
                },
                {
                    "icon": "stethoscope",
                    "value": counts["visits"],
                    "label": "Посещения",
                    "command": lambda: self.go("medcard"),
                },
                {
                    "icon": "pill",
                    "value": counts["active_prescriptions"],
                    "label": "Активных назначений",
                    "weight": 13,
                    "command": lambda: self.go("meds"),
                },
            ],
        )

        left, right = self.two_columns()
        self._recent_card(left, recent)
        self._medcard_summary(left, counts)
        self._upcoming_card(right, upcoming)
        self._reminders_card(right)

    # -- блоки ------------------------------------------------------------

    def _recent_card(self, parent: tk.Frame, events: list[dict]) -> None:
        card = Card(parent, padding=18)
        card.pack(fill="x", pady=(0, 16))
        card_header(
            card.body, "Последние события", "Все события →", lambda: self.go("medcard")
        )
        if not events:
            empty_state(card.body, "Пока нет сохранённых событий.")
            return

        def render_row(holder: tk.Frame, event: dict) -> None:
            good = event["badge"] in ("Результат", "Заключение", "Документ")
            background = COLORS["green_soft"] if good else COLORS["amber_soft"]
            foreground = COLORS["green"] if good else COLORS["amber"]
            list_row(
                holder,
                title=event["title"],
                subtitle=f"{format_date(event['date'])} · {event['subtitle']}",
                icon=event["icon"],
                badge=(event["badge"], background, foreground),
                on_click=lambda clicked=event: self._edit_event(clicked),
            )

        expandable_rows(card.body, events, render_row, limit=4)

    def _medcard_summary(self, parent: tk.Frame, counts: dict) -> None:
        card = Card(parent, padding=18)
        card.pack(fill="x", pady=(0, 16))
        card_header(
            card.body,
            "Медицинская карта",
            "Посмотреть всю историю →",
            lambda: self.go("medcard"),
        )
        row = tk.Frame(card.body, bg=COLORS["card"])
        row.pack(fill="x", pady=(4, 0))

        folder = tk.Canvas(
            row, width=68, height=58, bg=COLORS["card"], highlightthickness=0
        )
        folder.pack(side="left", padx=(8, 16))
        draw_icon(folder, "folder", 68)

        lines = tk.Frame(row, bg=COLORS["card"])
        lines.pack(side="left", fill="x", expand=True, pady=4)
        for icon, text, value in (
            ("flask", "Анализы", counts["analyses"]),
            ("plus", "Диагнозы", counts["diagnoses"]),
            ("stethoscope", "Посещения", counts["visits"]),
        ):
            line = tk.Frame(lines, bg=COLORS["card"])
            line.pack(fill="x", pady=2)
            tk.Label(
                line, text="•", bg=COLORS["card"], fg=COLORS["text"], font=font(10)
            ).pack(side="left", padx=(0, 6))
            tk.Label(
                line, text=f"{text}: {value}", bg=COLORS["card"], fg=COLORS["text"],
                font=font(10), anchor="w"
            ).pack(side="left")

    def _upcoming_card(self, parent: tk.Frame, events: list[dict]) -> None:
        card = Card(parent, padding=18)
        card.pack(fill="x", pady=(0, 16))
        card_header(card.body, "Ближайшие события", "Медкарта →", lambda: self.go("medcard"))
        if not events:
            empty_state(card.body, "Ближайших событий нет.")
            return

        def render_row(holder: tk.Frame, event: dict) -> None:
            days = human_days(event["date"])
            near = days in ("сегодня", "завтра")
            list_row(
                holder,
                title=event["title"],
                subtitle=f"{format_date(event['date'])} · {event['subtitle']}",
                icon=event["icon"],
                badge=(
                    days,
                    COLORS["amber_soft"] if near else COLORS["soft"],
                    COLORS["amber"] if near else COLORS["muted"],
                ),
                on_click=lambda clicked=event: self._edit_event(clicked),
            )

        expandable_rows(card.body, events, render_row, limit=4)

    def _reminders_card(self, parent: tk.Frame) -> None:
        card = Card(parent, padding=18)
        card.pack(fill="x", pady=(0, 16))
        card_header(
            card.body,
            "Напоминания о приёме",
            "Расписание →",
            lambda: self.go("meds"),
        )

        user_id = int(self.user["id"])
        schedule = repository.today_schedule(self.conn, user_id)
        intake = repository.intake_stats(self.conn, user_id)

        if not schedule:
            empty_state(card.body, "На сегодня приёмов нет.")
        else:
            if intake["due"]:
                summary = (
                    f"Пора принять: {intake['due']} · "
                    f"принято {intake['taken']} из {intake['total']}"
                )
            else:
                summary = f"Сегодня принято {intake['taken']} из {intake['total']}"
                if intake["next_time"]:
                    summary += f" · ближайший приём {intake['next_time']}"

            tk.Label(
                card.body,
                text=summary,
                bg=COLORS["card"],
                fg=COLORS["muted"],
                font=font(9),
                anchor="w",
            ).pack(fill="x", pady=(0, 6))

            def render_row(holder: tk.Frame, item: dict) -> None:
                list_row(
                    holder,
                    title=f"{item['time']} · {item['medication_name']}",
                    subtitle=f"{item['dose']} · {item['frequency']}",
                    icon="bell",
                    badge=INTAKE_BADGES[item["status"]],
                    on_click=lambda: self.go("meds"),
                )

            expandable_rows(card.body, schedule, render_row, limit=3)

        make_button(
            card.body,
            "Открыть лекарства",
            lambda: self.go("meds"),
            style="secondary",
        ).pack(fill="x", pady=(10, 0))

    # -- редактирование события ------------------------------------------

    def _edit_event(self, event: dict) -> None:
        """Открывает форму редактирования записи, не покидая главную."""
        user_id = int(self.user["id"])
        kind = event["kind"]
        entity_id = int(event["id"])

        try:
            if kind == "visit":
                record = repository.get_visit(self.conn, user_id, entity_id)
            elif kind == "analysis":
                record = repository.get_analysis(self.conn, user_id, entity_id)
            elif kind == "document":
                record = repository.get_document(self.conn, user_id, entity_id)
            elif kind == "prescription":
                record = repository.get_prescription(self.conn, user_id, entity_id)
            else:
                raise repository.RepositoryError("Не удалось открыть запись.")
        except repository.RepositoryError as exc:
            show_error(self, str(exc))
            return

        if kind == "visit":
            dialog = VisitDialog(self, self.conn, user_id, visit=record)
        elif kind == "analysis":
            dialog = AnalysisDialog(self, self.conn, user_id, analysis=record)
        elif kind == "document":
            dialog = DocumentDialog(self, self.conn, user_id, document=record)
        else:
            dialog = PrescriptionDialog(
                self, self.conn, user_id, prescription=record
            )

        if dialog.show():
            self.refresh()
