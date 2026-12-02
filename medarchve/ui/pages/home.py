"""Заглушка главной страницы (наполняется на следующем этапе)."""

from __future__ import annotations

import tkinter as tk

from ..theme import COLORS, font
from .base import BasePage


class HomePage(BasePage):
    title = "Главная"
    subtitle = "Краткая сводка медицинской информации"
    nav_key = "home"

    def render(self) -> None:
        tk.Label(
            self.content,
            text="Главная страница находится в разработке.",
            bg=COLORS["content"],
            fg=COLORS["muted"],
            font=font(11),
        ).pack(anchor="w")
