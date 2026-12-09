"""Экран плана лечения."""

from __future__ import annotations

import tkinter as tk

from ... import repository
from ...validators import format_date, human_days
from ..dialogs import AnalysisDialog
from ..theme import COLORS, font
from ..widgets import (
    Card,
    card_header,
    draw_circle,
    draw_icon,
    empty_state,
    expandable_rows,
    list_row,
)
from .base import BasePage, stat_row


class PlanPage(BasePage):
    title = "План лечения"
    subtitle = "Запланированные процедуры, обследования и рекомендации"
    nav_key = "plan"

    def render(self) -> None:
        user_id = int(self.user["id"])
        plan = repository.treatment_plan(self.conn, user_id)
        active_count = len(plan["upcoming_visits"]) + len(plan["active"])
        completed_count = len(plan["past_visits"]) + len(plan["completed"])

        stat_row(
            self.content,
            [
                {"icon": "clock", "value": active_count, "label": "Активные задачи"},
                {"icon": "check", "value": completed_count, "label": "Выполнено"},
                {
                    "icon": "calendar",
                    "value": format_date(plan["nearest"], "—"),
                    "label": "Ближайшее событие",
                },
                {"icon": "visits", "value": plan["overdue"], "label": "Просрочено"},
            ],
        )

        left, right = self.two_columns()
        self._nearest(left, plan)
        self._stages(left, plan["stages"])
        self._examinations(right, plan["examinations"])
        self._recommendations(right, plan["recommendations"])
        self._history(right, plan)

    # -- левая колонка ----------------------------------------------------

    def _nearest(self, parent: tk.Frame, plan: dict) -> None:
        card = Card(parent, padding=18)
        card.pack(fill="x", pady=(0, 16))
        card_header(
            card.body, "Ближайшее событие", "Календарь →", lambda: self.go("medcard")
        )
        if not plan["stages"]:
            empty_state(card.body, "Запланированных событий нет.")
            return
        stage = plan["stages"][0]
        row = tk.Frame(card.body, bg=COLORS["card"])
        row.pack(fill="x")

        icon_box = tk.Canvas(
            row, width=48, height=48, bg=COLORS["card"], highlightthickness=0
        )
        icon_box.pack(side="left", padx=(0, 12))
        draw_circle(icon_box, 48, COLORS["green_soft"])
        draw_icon(
            icon_box, stage["icon"], 24, COLORS["green"], COLORS["green_soft"],
            offset_x=12, offset_y=12
        )

        text_box = tk.Frame(row, bg=COLORS["card"])
        text_box.pack(side="left", fill="x", expand=True)
        tk.Label(
            text_box,
            text=stage["title"],
            bg=COLORS["card"],
            fg=COLORS["text"],
            font=font(11, "bold"),
            anchor="w",
        ).pack(fill="x")
        tk.Label(
            text_box,
            text=f"{format_date(stage['date'])} · {stage['subtitle']}",
            bg=COLORS["card"],
            fg=COLORS["muted"],
            font=font(9),
            anchor="w",
        ).pack(fill="x", pady=(2, 0))
        tk.Label(
            text_box,
            text=human_days(stage["date"]),
            bg=COLORS["card"],
            fg=COLORS["green"],
            font=font(9, "bold"),
            anchor="w",
        ).pack(fill="x", pady=(2, 0))

    def _stages(self, parent: tk.Frame, stages: list[dict]) -> None:
        card = Card(parent, padding=18)
        card.pack(fill="x", pady=(0, 16))
        card_header(card.body, "Этапы лечения")
        if not stages:
            empty_state(card.body, "Этапы лечения пока не запланированы.")
            return

        def render_row(holder: tk.Frame, stage) -> None:
            list_row(
                holder,
                title=stage["title"],
                subtitle=stage["subtitle"],
                icon=stage["icon"],
                right=format_date(stage["date"]),
            )

        expandable_rows(card.body, stages, render_row, limit=5)

    # -- правая колонка ---------------------------------------------------

    def _examinations(self, parent: tk.Frame, examinations: list) -> None:
        card = Card(parent, padding=18)
        card.pack(fill="x", pady=(0, 16))
        card_header(
            card.body, "Обследования", "+ Анализ", self._add_analysis
        )
        if not examinations:
            empty_state(card.body, "Все обследования завершены.")
            return

        def render_row(holder: tk.Frame, analysis) -> None:
            list_row(
                holder,
                title=analysis["name"],
                subtitle=analysis["place"] or "место не указано",
                icon="flask",
                right=format_date(analysis["analysis_date"], "без даты"),
            )

        expandable_rows(card.body, examinations, render_row, limit=5)

    def _recommendations(self, parent: tk.Frame, recommendations: list) -> None:
        card = Card(parent, padding=18)
        card.pack(fill="x", pady=(0, 16))
        card_header(
            card.body, "Рекомендации врача", "Все →", lambda: self.go("medcard")
        )
        if not recommendations:
            empty_state(card.body, "Рекомендаций пока нет.")
            return

        rendered = 0

        def render_row(holder: tk.Frame, row) -> None:
            nonlocal rendered
            if rendered:
                tk.Frame(holder, bg=COLORS["border"], height=1).pack(
                    fill="x", pady=7
                )
            rendered += 1
            head = tk.Frame(holder, bg=COLORS["card"])
            head.pack(fill="x")
            tk.Label(
                head,
                text=row["doctor_name"],
                bg=COLORS["card"],
                fg=COLORS["text"],
                font=font(9, "bold"),
                anchor="w",
            ).pack(side="left")
            tk.Label(
                head,
                text=format_date(row["visit_date"]),
                bg=COLORS["card"],
                fg=COLORS["muted_light"],
                font=font(8),
                anchor="e",
            ).pack(side="right")
            tk.Label(
                holder,
                text=row["recommendations"],
                bg=COLORS["card"],
                fg=COLORS["muted"],
                font=font(9),
                wraplength=330,
                justify="left",
                anchor="w",
            ).pack(fill="x", pady=(3, 0))

        expandable_rows(card.body, recommendations, render_row, limit=3)

    def _history(self, parent: tk.Frame, plan: dict) -> None:
        card = Card(parent, padding=18)
        card.pack(fill="x", pady=(0, 16))
        card_header(card.body, "История выполнения")

        events: list[dict] = []
        for visit in plan["past_visits"]:
            overdue = not (visit["conclusion"] or "").strip()
            events.append(
                {
                    "title": f"Приём: {visit['doctor_name']}",
                    "subtitle": visit["doctor_specialization"],
                    "date": visit["visit_date"],
                    "icon": "stethoscope",
                    "overdue": overdue,
                }
            )
        for row in plan["completed"]:
            events.append(
                {
                    "title": row["medication_name"],
                    "subtitle": f"{row['dose']} · {row['frequency']}",
                    "date": row["end_date"],
                    "icon": "pill",
                    "overdue": False,
                }
            )
        events.sort(key=lambda item: item["date"] or "", reverse=True)
        if not events:
            empty_state(card.body, "История выполнения пуста.")
            return

        def render_row(holder: tk.Frame, event: dict) -> None:
            if event["overdue"]:
                badge = ("Просрочено", COLORS["red_soft"], COLORS["red"])
            else:
                badge = ("Выполнено", COLORS["soft"], COLORS["muted"])
            list_row(
                holder,
                title=event["title"],
                subtitle=event["subtitle"],
                icon=event["icon"],
                right=format_date(event["date"]),
                badge=badge,
            )

        expandable_rows(card.body, events, render_row, limit=6)

    # -- действия ---------------------------------------------------------

    def _add_analysis(self) -> None:
        dialog = AnalysisDialog(self, self.conn, int(self.user["id"]))
        if dialog.show():
            self.refresh()
