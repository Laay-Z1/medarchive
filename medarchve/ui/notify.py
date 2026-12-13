"""Всплывающее напоминание о приёме лекарства.

Проверка расписания идёт раз в минуту, пока приложение открыто. Когда
время приёма наступило, в правом нижнем углу появляется небольшое окно
с кнопками «Принял» и «Позже». Окно не блокирует работу с приложением.
"""

from __future__ import annotations

import tkinter as tk
from datetime import datetime, timedelta

from .. import repository
from .theme import COLORS, font
from .widgets import make_button

CHECK_INTERVAL = 60_000  # проверка расписания раз в минуту
FIRST_CHECK = 5_000  # первая проверка после входа
REPEAT_MINUTES = 10  # повторное напоминание, если приём не отмечен
VISIBLE_MS = 20_000  # сколько окно висит само


class ReminderPopup(tk.Toplevel):
    """Небольшое окно поверх приложения, не забирающее фокус."""

    def __init__(self, master: tk.Misc, item: dict, on_take, on_later):
        super().__init__(master)
        self.item = item
        self._on_take = on_take
        self._on_later = on_later
        self._after_id: str | None = None

        self.title("МедАрхив")
        self.overrideredirect(True)
        self.attributes("-topmost", True)
        self.configure(bg=COLORS["border"])

        body = tk.Frame(self, bg=COLORS["card"], padx=16, pady=14)
        body.pack(fill="both", expand=True, padx=1, pady=1)

        header = tk.Frame(body, bg=COLORS["card"])
        header.pack(fill="x")
        tk.Label(
            header,
            text="Пора принять лекарство",
            bg=COLORS["card"],
            fg=COLORS["text"],
            font=font(11, "bold"),
            anchor="w",
        ).pack(side="left")

        close = tk.Label(
            header,
            text="✕",
            bg=COLORS["card"],
            fg=COLORS["muted_light"],
            font=font(10),
            cursor="hand2",
        )
        close.pack(side="right")
        close.bind("<Button-1>", lambda _e: self._later())

        tk.Label(
            body,
            text=f"{item['medication_name']} · {item['dose']}",
            bg=COLORS["card"],
            fg=COLORS["text"],
            font=font(12, "bold"),
            anchor="w",
        ).pack(fill="x", pady=(8, 0))
        tk.Label(
            body,
            text=f"Время приёма: {item['time']}",
            bg=COLORS["card"],
            fg=COLORS["muted"],
            font=font(9),
            anchor="w",
        ).pack(fill="x", pady=(2, 10))

        buttons = tk.Frame(body, bg=COLORS["card"])
        buttons.pack(fill="x")
        make_button(buttons, "Принял", self._take).pack(side="left")
        make_button(buttons, "Позже", self._later, style="secondary").pack(
            side="left", padx=(8, 0)
        )

        self.update_idletasks()
        width = max(self.winfo_reqwidth(), 300)
        height = self.winfo_reqheight()
        x = self.winfo_screenwidth() - width - 28
        y = self.winfo_screenheight() - height - 70
        self.geometry(f"{width}x{height}+{max(x, 0)}+{max(y, 0)}")
        self._after_id = self.after(VISIBLE_MS, self._later)

    def _cancel(self) -> None:
        if self._after_id is not None:
            try:
                self.after_cancel(self._after_id)
            except tk.TclError:
                pass
            self._after_id = None

    def _take(self, _event=None) -> None:
        self._cancel()
        self._on_take(self.item)
        self.destroy()

    def _later(self, _event=None) -> None:
        self._cancel()
        self._on_later(self.item)
        self.destroy()


class ReminderNotifier:
    """Периодически проверяет расписание и показывает напоминания."""

    def __init__(self, app: tk.Misc, conn, user_id: int):
        self.app = app
        self.conn = conn
        self.user_id = user_id
        self._after_id: str | None = None
        self._popups: list[ReminderPopup] = []
        self._next_show: dict[tuple[int, str], datetime] = {}
        self._schedule(FIRST_CHECK)

    def _schedule(self, delay: int) -> None:
        try:
            self._after_id = self.app.after(delay, self.check)
        except tk.TclError:
            self._after_id = None

    def check(self) -> None:
        self._after_id = None
        try:
            if not self.app.winfo_exists():
                return
        except tk.TclError:
            return

        now = datetime.now()
        try:
            due = repository.due_intakes(self.conn, self.user_id)
        except Exception:  # база закрыта при выходе — просто ждём следующего раза
            due = []

        for item in due:
            key = (int(item["prescription_id"]), item["time"])
            if now < self._next_show.get(key, now):
                continue
            self._show(item, now)

        self._schedule(CHECK_INTERVAL)

    def _show(self, item: dict, now: datetime) -> None:
        key = (int(item["prescription_id"]), item["time"])
        self._next_show[key] = now + timedelta(minutes=REPEAT_MINUTES)
        self._popups = [popup for popup in self._popups if popup.winfo_exists()]
        self._popups.append(
            ReminderPopup(self.app, item, on_take=self._take, on_later=self._later)
        )

    def _take(self, item: dict) -> None:
        try:
            repository.mark_intake(
                self.conn,
                self.user_id,
                int(item["prescription_id"]),
                item["time"],
            )
        except repository.RepositoryError:
            return
        self._refresh_screen()

    def _later(self, item: dict) -> None:
        # Повтор появится сам через REPEAT_MINUTES.
        self._refresh_screen()

    def _refresh_screen(self) -> None:
        screen = getattr(self.app, "screen", None)
        refresh = getattr(screen, "refresh", None)
        if callable(refresh):
            try:
                refresh()
            except tk.TclError:
                pass

    def stop(self) -> None:
        if self._after_id is not None:
            try:
                self.app.after_cancel(self._after_id)
            except tk.TclError:
                pass
            self._after_id = None
        for popup in self._popups:
            try:
                popup.destroy()
            except tk.TclError:
                pass
        self._popups = []
