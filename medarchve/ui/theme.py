"""Цвета, шрифты и стили приложения."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

FONT_FAMILY = "Segoe UI"

COLORS = {
    "content": "#FFFFFF",
    "sidebar": "#D9FBE3",
    "sidebar_hover": "#C8F7D7",
    "sidebar_active": "#A7F0C0",
    "card": "#FFFFFF",
    "border": "#E4E7EB",
    "text": "#111111",
    "muted": "#6F747B",
    "muted_light": "#9CA3AF",
    "soft": "#F3F4F6",
    "soft_hover": "#E9EBEE",
    "green": "#15803D",
    "green_soft": "#E7F8EE",
    "red": "#B91C1C",
    "red_soft": "#FDECEC",
    "amber": "#9A6700",
    "amber_soft": "#FEF3C7",
    "blue_soft": "#E8F1FD",
    "primary": "#111111",
    "primary_hover": "#2C2C2C",
    "white": "#FFFFFF",
}

# Подписи и цвета отметок о приёме лекарств.
INTAKE_BADGES = {
    "taken": ("Принято", COLORS["green_soft"], COLORS["green"]),
    "due": ("Пора принять", COLORS["amber_soft"], COLORS["amber"]),
    "missed": ("Пропущено", COLORS["red_soft"], COLORS["red"]),
    "upcoming": ("Ожидается", COLORS["soft"], COLORS["muted"]),
}


def font(size: int = 10, weight: str = "normal", family: str = FONT_FAMILY) -> tuple:
    return (family, size, weight)


def init_styles(root: tk.Misc) -> None:
    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass

    style.configure(
        "TCombobox",
        fieldbackground=COLORS["soft"],
        background=COLORS["soft"],
        bordercolor=COLORS["border"],
        lightcolor=COLORS["border"],
        darkcolor=COLORS["border"],
        arrowcolor=COLORS["text"],
        foreground=COLORS["text"],
        padding=6,
        relief="flat",
    )
    style.map(
        "TCombobox",
        fieldbackground=[("readonly", COLORS["soft"])],
        background=[("readonly", COLORS["soft"])],
        selectbackground=[("readonly", COLORS["soft"])],
        selectforeground=[("readonly", COLORS["text"])],
        bordercolor=[("focus", COLORS["text"])],
    )
    style.configure(
        "Form.TEntry",
        fieldbackground=COLORS["soft"],
        bordercolor=COLORS["border"],
        lightcolor=COLORS["border"],
        darkcolor=COLORS["border"],
        foreground=COLORS["text"],
        padding=7,
        relief="flat",
    )
    style.map(
        "Form.TEntry",
        bordercolor=[("focus", COLORS["text"])],
        lightcolor=[("focus", COLORS["text"])],
        darkcolor=[("focus", COLORS["text"])],
    )
    style.configure(
        "Vertical.TScrollbar",
        background="#D5D9DE",
        troughcolor=COLORS["content"],
        bordercolor=COLORS["content"],
        arrowcolor=COLORS["muted"],
        width=8,
    )
    style.map("Vertical.TScrollbar", background=[("active", "#B9BFC6")])
    style.configure("TCheckbutton", background=COLORS["card"], font=font(10))
