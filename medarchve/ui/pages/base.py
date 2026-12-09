"""Общие элементы страниц: заголовок, карточки статистики, колонки."""

from __future__ import annotations

import tkinter as tk
from typing import Callable, Iterable

from ..forms import confirm
from ..theme import COLORS, font
from ..widgets import (
    Avatar,
    Card,
    ScrollFrame,
    Tooltip,
    bind_tree,
    draw_circle,
    draw_icon,
    initials,
    make_button,
)


class StatCard(Card):
    def __init__(
        self,
        master: tk.Misc,
        icon: str,
        value: str | int,
        label: str,
        command: Callable | None = None,
    ):
        super().__init__(master, padding=14)
        inner = tk.Frame(self.body, bg=COLORS["card"])
        inner.pack(fill="x")

        circle = tk.Canvas(
            inner, width=44, height=44, bg=COLORS["card"], highlightthickness=0
        )
        circle.pack(side="left", padx=(0, 10))
        draw_circle(circle, 44, COLORS["soft"])
        draw_icon(circle, icon, 23, COLORS["text"], COLORS["soft"], offset_x=10.5, offset_y=10.5)

        if command:
            chevron = tk.Canvas(
                inner, width=16, height=16, bg=COLORS["card"], highlightthickness=0
            )
            chevron.pack(side="right")
            draw_icon(chevron, "chevron", 16, COLORS["muted_light"])
            bind_tree(self, "<Button-1>", lambda _e: command())
            Tooltip(self, "Открыть раздел")

        text_box = tk.Frame(inner, bg=COLORS["card"])
        text_box.pack(side="left", fill="x", expand=True)
        tk.Label(
            text_box, text=str(value), bg=COLORS["card"], fg=COLORS["text"],
            font=font(19, "bold"), anchor="w"
        ).pack(fill="x")
        label_widget = tk.Label(
            text_box, text=label, bg=COLORS["card"], fg=COLORS["muted"],
            font=font(9), anchor="w", justify="left"
        )
        label_widget.pack(fill="x")

        def _wrap(event: tk.Event) -> None:
            width = max(event.width, 40)
            if label_widget.cget("wraplength") != width:
                label_widget.configure(wraplength=width)

        text_box.bind("<Configure>", _wrap)


def stat_row(parent: tk.Misc, items: Iterable[dict]) -> tk.Frame:
    frame = tk.Frame(parent, bg=COLORS["content"])
    frame.pack(fill="x", pady=(0, 16))
    for index, item in enumerate(items):
        frame.columnconfigure(
            index, weight=item.get("weight", 10), uniform="stat"
        )
        card = StatCard(
            frame,
            item["icon"],
            item["value"],
            item["label"],
            item.get("command"),
        )
        card.grid(row=0, column=index, sticky="nsew", padx=(0 if index == 0 else 6, 0))
    return frame


class BasePage(tk.Frame):
    title = ""
    subtitle = ""
    nav_key = ""

    def __init__(self, master: tk.Misc, app):
        super().__init__(master, bg=COLORS["content"])
        self.app = app
        self.conn = app.conn
        self.user = app.current_user

        self.scroll = ScrollFrame(self, bg=COLORS["content"])
        self.scroll.pack(fill="both", expand=True)

        self.inner = tk.Frame(self.scroll.inner, bg=COLORS["content"])
        self.inner.pack(fill="both", expand=True, padx=36, pady=(26, 30))

        header = tk.Frame(self.inner, bg=COLORS["content"])
        header.pack(fill="x", pady=(0, 18))
        titles = tk.Frame(header, bg=COLORS["content"])
        titles.pack(side="left", fill="x", expand=True)
        tk.Label(
            titles, text=self.page_title(), bg=COLORS["content"], fg=COLORS["text"],
            font=font(24, "bold"), anchor="w"
        ).pack(fill="x")
        if self.page_subtitle():
            tk.Label(
                titles, text=self.page_subtitle(), bg=COLORS["content"], fg=COLORS["muted"],
                font=font(10), anchor="w"
            ).pack(fill="x", pady=(2, 0))
        self.avatar = Avatar(
            header,
            initials(self.user["full_name"]),
            size=46,
            bg=COLORS["content"],
            tooltip=self.user["full_name"],
        )
        self.avatar.pack(side="right", pady=(2, 0))
        self.content = tk.Frame(self.inner, bg=COLORS["content"])
        self.content.pack(fill="both", expand=True)

        self.refresh()

    def refresh(self) -> None:
        for child in self.content.winfo_children():
            child.destroy()
        self.render()
        self.scroll.scroll_to_top()

    def render(self) -> None:  # pragma: no cover - переопределяется
        raise NotImplementedError

    def page_title(self) -> str:
        return self.title

    def page_subtitle(self) -> str:
        return self.subtitle

    def go(self, key: str) -> None:
        """Переход в другой раздел приложения."""
        self.app.screen.navigate(key)

    def update_identity(self) -> None:
        """Обновляет данные пользователя после редактирования профиля."""
        from ... import auth as auth_module

        user = auth_module.get_user(self.app.conn, int(self.user["id"]))
        if user is not None:
            self.user = user
            self.app.current_user = user
            self.avatar.set_text(initials(user["full_name"]))
            self.avatar.set_tooltip(user["full_name"])

    # -- помощники --------------------------------------------------------

    def two_columns(self) -> tuple[tk.Frame, tk.Frame]:
        grid = tk.Frame(self.content, bg=COLORS["content"])
        grid.pack(fill="both", expand=True)
        grid.columnconfigure(0, weight=1, uniform="column")
        grid.columnconfigure(1, weight=1, uniform="column")
        left = tk.Frame(grid, bg=COLORS["content"])
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        right = tk.Frame(grid, bg=COLORS["content"])
        right.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        return left, right

    def confirm_delete(self, message: str) -> bool:
        return confirm(self, "Подтверждение удаления", message)

    def add_button(
        self, parent: tk.Misc, text: str, command: Callable, style: str = "primary"
    ) -> tk.Button:
        return make_button(parent, text, command, style=style)
