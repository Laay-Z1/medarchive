"""Экран плана лечения: задачи пользователя и рекомендации врача."""

from __future__ import annotations

import tkinter as tk

from ... import repository
from ...validators import days_until, format_date, human_days
from ..dialogs import TaskDialog
from ..theme import COLORS, font
from ..widgets import (
    Card,
    card_header,
    empty_state,
    expandable_rows,
    list_row,
)
from .base import BasePage, stat_row


class PlanPage(BasePage):
    title = "План лечения"
    subtitle = "Задачи по лечению и рекомендации врача"
    nav_key = "plan"

    def render(self) -> None:
        user_id = int(self.user["id"])
        stats = repository.task_stats(self.conn, user_id)

        stat_row(
            self.content,
            [
                {"icon": "clock", "value": stats["active"], "label": "Активные задачи"},
                {"icon": "visits", "value": stats["overdue"], "label": "Просрочено"},
                {"icon": "check", "value": stats["done"], "label": "Выполнено"},
                {
                    "icon": "calendar",
                    "value": format_date(stats["nearest"], "—"),
                    "label": "Ближайший срок",
                },
            ],
        )

        left, right = self.two_columns()
        self._tasks(left, repository.list_tasks(self.conn, user_id), stats)
        self._recommendations(right, repository.list_recommendations(self.conn, user_id))
        self._help(right)

    # -- задачи -----------------------------------------------------------

    def _tasks(self, parent: tk.Frame, tasks: list, stats: dict) -> None:
        card = Card(parent, padding=18)
        card.pack(fill="x", pady=(0, 16))
        card_header(card.body, "Мои задачи", "+ Задача", self._add_task)

        if not tasks:
            empty_state(
                card.body,
                "Задач пока нет. Добавьте первую — например, «сдать анализ крови» "
                "или «записаться к врачу».",
            )
            return

        self._progress(card.body, stats)
        tk.Label(
            card.body,
            text="Нажмите на задачу, чтобы отметить её выполненной.",
            bg=COLORS["card"],
            fg=COLORS["muted_light"],
            font=font(8),
            anchor="w",
        ).pack(fill="x", pady=(0, 6))

        def render_row(holder: tk.Frame, task) -> None:
            done = bool(task["done"])
            due = task["due_date"]
            delta = days_until(due)

            if done:
                icon, icon_bg = "check", COLORS["green_soft"]
                badge = ("Выполнено", COLORS["green_soft"], COLORS["green"])
                subtitle = (
                    f"выполнено · {format_date(due)}" if due else "выполнено"
                )
            elif delta is not None and delta < 0:
                icon, icon_bg = "calendar", COLORS["red_soft"]
                badge = ("Просрочено", COLORS["red_soft"], COLORS["red"])
                subtitle = human_days(due)
            elif delta == 0:
                icon, icon_bg = "calendar", COLORS["amber_soft"]
                badge = ("Сегодня", COLORS["amber_soft"], COLORS["amber"])
                subtitle = "срок сегодня"
            elif due:
                icon, icon_bg = "calendar", COLORS["soft"]
                badge = None
                subtitle = human_days(due)
            else:
                icon, icon_bg = "clock", COLORS["soft"]
                badge = None
                subtitle = "без срока"

            list_row(
                holder,
                title=task["title"],
                subtitle=subtitle,
                right=format_date(due, "") if due else "",
                icon=icon,
                icon_bg=icon_bg,
                badge=badge,
                actions=[
                    ("edit", lambda current=task: self._edit_task(current)),
                    ("trash", lambda current=task: self._delete_task(current)),
                ],
                on_click=lambda current=task: self._toggle_task(current),
            )

        expandable_rows(card.body, tasks, render_row, limit=6)

    def _progress(self, parent: tk.Misc, stats: dict) -> None:
        wrap = tk.Frame(parent, bg=COLORS["card"])
        wrap.pack(fill="x", pady=(0, 6))

        track = tk.Frame(wrap, bg=COLORS["soft"], height=8)
        track.pack(fill="x")
        track.pack_propagate(False)
        if stats["total"]:
            fill = tk.Frame(track, bg=COLORS["green"])
            fill.place(
                x=0, y=0, relwidth=stats["done"] / stats["total"], relheight=1
            )

        tk.Label(
            wrap,
            text=(
                f"Выполнено {stats['done']} из {stats['total']} · "
                f"{stats['percent']}%"
            ),
            bg=COLORS["card"],
            fg=COLORS["muted"],
            font=font(9),
            anchor="w",
        ).pack(fill="x", pady=(4, 0))

    # -- рекомендации и справка -------------------------------------------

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

    def _help(self, parent: tk.Frame) -> None:
        card = Card(parent, padding=18)
        card.pack(fill="x", pady=(0, 16))
        card_header(card.body, "Как это работает")
        for text in (
            "Добавляйте задачи кнопкой «+ Задача»: сдать анализ, записаться "
            "к врачу, начать курс лекарств.",
            "Нажмите на задачу, чтобы отметить её выполненной. Повторное "
            "нажатие возвращает задачу в работу.",
            "Просроченные задачи подсвечиваются красным, а прогресс и "
            "ближайший срок считаются автоматически.",
        ):
            tk.Label(
                card.body,
                text=f"•  {text}",
                bg=COLORS["card"],
                fg=COLORS["muted"],
                font=font(9),
                wraplength=330,
                justify="left",
                anchor="w",
            ).pack(fill="x", pady=(0, 6))

    # -- действия ---------------------------------------------------------

    def _add_task(self) -> None:
        dialog = TaskDialog(self, self.conn, int(self.user["id"]))
        if dialog.show():
            self.refresh()

    def _edit_task(self, task) -> None:
        dialog = TaskDialog(self, self.conn, int(self.user["id"]), task)
        if dialog.show():
            self.refresh()

    def _delete_task(self, task) -> None:
        if not self.confirm_delete(f"Удалить задачу «{task['title']}»?"):
            return
        repository.delete_task(self.conn, int(self.user["id"]), int(task["id"]))
        self.refresh()

    def _toggle_task(self, task) -> None:
        repository.toggle_task(self.conn, int(self.user["id"]), int(task["id"]))
        self.refresh()
