"""Переиспользуемые элементы интерфейса «МедАрхива»."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import Callable, Iterable

from .theme import COLORS, font


# ---------------------------------------------------------------------------
# Рисование
# ---------------------------------------------------------------------------


def rounded_rect(
    canvas: tk.Canvas,
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    radius: float,
    fill: str,
    outline: str = "",
    width: int = 1,
    tags: str = "",
) -> int:
    r = min(radius, abs(x2 - x1) / 2, abs(y2 - y1) / 2)
    points = [
        x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r,
        x2, y2 - r, x2, y2, x2 - r, y2, x1 + r, y2,
        x1, y2, x1, y2 - r, x1, y1 + r, x1, y1,
    ]
    return canvas.create_polygon(
        points,
        smooth=True,
        splinesteps=24,
        fill=fill,
        outline=outline or fill,
        width=width,
        tags=tags,
    )


def draw_icon(
    canvas: tk.Canvas,
    name: str,
    size: int,
    color: str,
    bg: str = "",
    offset_x: float = 0,
    offset_y: float = 0,
) -> None:
    """Рисует простую линейную иконку в левом верхнем углу canvas."""

    def px(value: float) -> float:
        return offset_x + value * size

    def py(value: float) -> float:
        return offset_y + value * size

    line_width = max(1.4, size * 0.075)
    kw = {
        "fill": color,
        "width": line_width,
        "capstyle": tk.ROUND,
        "joinstyle": tk.ROUND,
    }

    if name == "home":
        canvas.create_line(px(0.14), py(0.46), px(0.5), py(0.15), px(0.86), py(0.46), **kw)
        canvas.create_line(
            px(0.22), py(0.43), px(0.22), py(0.85), px(0.78), py(0.85), px(0.78), py(0.43), **kw
        )
        canvas.create_line(px(0.42), py(0.85), px(0.42), py(0.62), px(0.58), py(0.62), px(0.58), py(0.85), **kw)
    elif name == "folder":
        canvas.create_line(
            px(0.12), py(0.3), px(0.4), py(0.3), px(0.48), py(0.4),
            px(0.88), py(0.4), px(0.88), py(0.82), px(0.12), py(0.82),
            px(0.12), py(0.3), **kw
        )
    elif name == "pill":
        canvas.create_line(
            px(0.3), py(0.7), px(0.7), py(0.3),
            fill=color, width=size * 0.36, capstyle=tk.ROUND
        )
        canvas.create_line(
            px(0.36), py(0.36), px(0.64), py(0.64),
            fill=bg or COLORS["card"], width=max(1, size * 0.06)
        )
    elif name == "calendar":
        canvas.create_line(
            px(0.18), py(0.28), px(0.82), py(0.28), px(0.82), py(0.84),
            px(0.18), py(0.84), px(0.18), py(0.28), **kw
        )
        canvas.create_line(px(0.18), py(0.42), px(0.82), py(0.42), **kw)
        canvas.create_line(px(0.34), py(0.2), px(0.34), py(0.34), **kw)
        canvas.create_line(px(0.66), py(0.2), px(0.66), py(0.34), **kw)
        for cx, cy in ((0.34, 0.56), (0.5, 0.56), (0.66, 0.56), (0.34, 0.7), (0.5, 0.7), (0.66, 0.7)):
            canvas.create_oval(px(cx) - 1, py(cy) - 1, px(cx) + 1, py(cy) + 1, fill=color, outline=color)
    elif name == "document":
        canvas.create_line(
            px(0.26), py(0.15), px(0.62), py(0.15), px(0.76), py(0.3),
            px(0.76), py(0.85), px(0.26), py(0.85), px(0.26), py(0.15), **kw
        )
        canvas.create_line(px(0.62), py(0.15), px(0.62), py(0.3), px(0.76), py(0.3), **kw)
        canvas.create_line(px(0.36), py(0.46), px(0.66), py(0.46), **kw)
        canvas.create_line(px(0.36), py(0.58), px(0.66), py(0.58), **kw)
        canvas.create_line(px(0.36), py(0.7), px(0.56), py(0.7), **kw)
    elif name == "gear":
        canvas.create_oval(px(0.3), py(0.3), px(0.7), py(0.7), outline=color, width=line_width)
        canvas.create_oval(px(0.43), py(0.43), px(0.57), py(0.57), outline=color, width=line_width)
        for x1, y1, x2, y2 in (
            (0.5, 0.12, 0.5, 0.24), (0.5, 0.76, 0.5, 0.88),
            (0.12, 0.5, 0.24, 0.5), (0.76, 0.5, 0.88, 0.5),
            (0.23, 0.23, 0.31, 0.31), (0.69, 0.69, 0.77, 0.77),
            (0.23, 0.77, 0.31, 0.69), (0.69, 0.31, 0.77, 0.23),
        ):
            canvas.create_line(px(x1), py(y1), px(x2), py(y2), **kw)
    elif name == "heart":
        canvas.create_polygon(
            px(0.5), py(0.84), px(0.14), py(0.48), px(0.14), py(0.3),
            px(0.3), py(0.16), px(0.5), py(0.34), px(0.7), py(0.16),
            px(0.86), py(0.3), px(0.86), py(0.48),
            fill=color, outline=color, smooth=True, splinesteps=32,
        )
        canvas.create_line(
            px(0.24), py(0.52), px(0.38), py(0.52), px(0.45), py(0.4),
            px(0.54), py(0.62), px(0.61), py(0.52), px(0.76), py(0.52),
            fill=COLORS["white"], width=max(1.4, size * 0.07),
            capstyle=tk.ROUND, joinstyle=tk.ROUND,
        )
    elif name == "flask":
        canvas.create_line(
            px(0.38), py(0.16), px(0.62), py(0.16), px(0.62), py(0.42),
            px(0.8), py(0.82), px(0.2), py(0.82), px(0.38), py(0.42),
            px(0.38), py(0.16), **kw
        )
        canvas.create_line(px(0.3), py(0.64), px(0.7), py(0.64), **kw)
    elif name == "stethoscope":
        canvas.create_line(px(0.24), py(0.16), px(0.24), py(0.46), **kw)
        canvas.create_line(px(0.46), py(0.16), px(0.46), py(0.46), **kw)
        canvas.create_arc(
            px(0.18), py(0.34), px(0.52), py(0.66),
            start=180, extent=-180, style=tk.ARC, outline=color, width=line_width
        )
        canvas.create_line(px(0.52), py(0.5), px(0.52), py(0.62), px(0.64), py(0.68), **kw)
        canvas.create_oval(px(0.62), py(0.66), px(0.78), py(0.82), outline=color, width=line_width)
    elif name == "user":
        canvas.create_oval(px(0.34), py(0.16), px(0.66), py(0.48), outline=color, width=line_width)
        canvas.create_arc(
            px(0.18), py(0.5), px(0.82), py(1.05),
            start=0, extent=180, style=tk.ARC, outline=color, width=line_width
        )
    elif name == "plus":
        canvas.create_line(px(0.5), py(0.2), px(0.5), py(0.8), **kw)
        canvas.create_line(px(0.2), py(0.5), px(0.8), py(0.5), **kw)
    elif name == "minus":
        canvas.create_line(px(0.2), py(0.5), px(0.8), py(0.5), **kw)
    elif name == "check":
        canvas.create_line(px(0.2), py(0.52), px(0.43), py(0.74), px(0.8), py(0.28), **kw)
    elif name == "close":
        canvas.create_line(px(0.24), py(0.24), px(0.76), py(0.76), **kw)
        canvas.create_line(px(0.76), py(0.24), px(0.24), py(0.76), **kw)
    elif name == "chevron":
        canvas.create_line(px(0.38), py(0.24), px(0.64), py(0.5), px(0.38), py(0.76), **kw)
    elif name == "arrow-left":
        canvas.create_line(px(0.8), py(0.5), px(0.2), py(0.5), **kw)
        canvas.create_line(px(0.2), py(0.5), px(0.42), py(0.28), **kw)
        canvas.create_line(px(0.2), py(0.5), px(0.42), py(0.72), **kw)
    elif name == "edit":
        canvas.create_line(
            px(0.2), py(0.8), px(0.32), py(0.58), px(0.7), py(0.2),
            px(0.8), py(0.3), px(0.42), py(0.68), px(0.2), py(0.8), **kw
        )
    elif name == "trash":
        canvas.create_line(px(0.2), py(0.3), px(0.8), py(0.3), **kw)
        canvas.create_line(px(0.32), py(0.3), px(0.32), py(0.84), px(0.68), py(0.84), px(0.68), py(0.3), **kw)
        canvas.create_line(px(0.4), py(0.2), px(0.6), py(0.2), **kw)
        canvas.create_line(px(0.44), py(0.42), px(0.44), py(0.72), **kw)
        canvas.create_line(px(0.56), py(0.42), px(0.56), py(0.72), **kw)
    elif name == "search":
        canvas.create_oval(px(0.18), py(0.18), px(0.66), py(0.66), outline=color, width=line_width)
        canvas.create_line(px(0.62), py(0.62), px(0.84), py(0.84), **kw)
    elif name == "bell":
        canvas.create_arc(
            px(0.2), py(0.2), px(0.8), py(0.72),
            start=0, extent=180, style=tk.ARC, outline=color, width=line_width
        )
        canvas.create_line(px(0.2), py(0.46), px(0.2), py(0.7), px(0.8), py(0.7), px(0.8), py(0.46), **kw)
        canvas.create_oval(px(0.44), py(0.76), px(0.56), py(0.88), outline=color, width=line_width)
    elif name == "lock":
        canvas.create_line(
            px(0.26), py(0.46), px(0.74), py(0.46), px(0.74), py(0.84),
            px(0.26), py(0.84), px(0.26), py(0.46), **kw
        )
        canvas.create_arc(
            px(0.34), py(0.16), px(0.66), py(0.56),
            start=0, extent=180, style=tk.ARC, outline=color, width=line_width
        )
        canvas.create_oval(px(0.46), py(0.58), px(0.54), py(0.66), fill=color, outline=color)
    elif name == "clock":
        canvas.create_oval(px(0.16), py(0.16), px(0.84), py(0.84), outline=color, width=line_width)
        canvas.create_line(px(0.5), py(0.5), px(0.5), py(0.3), **kw)
        canvas.create_line(px(0.5), py(0.5), px(0.66), py(0.6), **kw)
    elif name == "open":
        canvas.create_line(
            px(0.16), py(0.7), px(0.3), py(0.4), px(0.82), py(0.4), px(0.68), py(0.7),
            px(0.16), py(0.7), **kw
        )
        canvas.create_line(px(0.16), py(0.7), px(0.16), py(0.28), px(0.52), py(0.28), **kw)
    elif name == "save":
        canvas.create_line(
            px(0.2), py(0.2), px(0.74), py(0.2), px(0.8), py(0.26), px(0.8), py(0.8),
            px(0.2), py(0.8), px(0.2), py(0.2), **kw
        )
        canvas.create_line(px(0.34), py(0.2), px(0.34), py(0.42), px(0.62), py(0.42), px(0.62), py(0.2), **kw)
        canvas.create_line(px(0.34), py(0.58), px(0.66), py(0.58), px(0.66), py(0.8), **kw)
    else:
        canvas.create_oval(px(0.25), py(0.25), px(0.75), py(0.75), outline=color, width=line_width)


def bind_tree(widget: tk.Misc, sequence: str, callback: Callable) -> None:
    widget.bind(sequence, callback)
    for child in widget.winfo_children():
        bind_tree(child, sequence, callback)


def shorten(text: str | None, limit: int = 80) -> str:
    value = (text or "").strip().replace("\n", " ")
    if len(value) <= limit:
        return value
    return value[: limit - 1].rstrip() + "…"


def initials(full_name: str) -> str:
    parts = [part for part in (full_name or "").split() if part]
    if not parts:
        return "?"
    if len(parts) == 1:
        return parts[0][:1].upper()
    return (parts[0][:1] + parts[1][:1]).upper()


# ---------------------------------------------------------------------------
# Базовые виджеты
# ---------------------------------------------------------------------------


class Icon(tk.Canvas):
    def __init__(
        self,
        master: tk.Misc,
        name: str,
        size: int = 20,
        color: str = COLORS["text"],
        bg: str | None = None,
        **kwargs,
    ):
        bg = bg or self._parent_bg(master)
        super().__init__(
            master,
            width=size,
            height=size,
            bg=bg,
            highlightthickness=0,
            bd=0,
            **kwargs,
        )
        self._name = name
        self._size = size
        self._color = color
        self._bg = bg
        self._draw()

    @staticmethod
    def _parent_bg(master: tk.Misc) -> str:
        try:
            return str(master.cget("bg"))
        except tk.TclError:
            return COLORS["content"]

    def _draw(self) -> None:
        self.delete("all")
        draw_icon(self, self._name, self._size, self._color, self._bg)

    def set_color(self, color: str) -> None:
        self._color = color
        self._draw()


class IconButton(tk.Canvas):
    def __init__(
        self,
        master: tk.Misc,
        name: str,
        command: Callable,
        size: int = 28,
        icon_size: int = 16,
        color: str = COLORS["muted"],
        bg: str | None = None,
        hover_bg: str = COLORS["soft"],
    ):
        bg = bg or Icon._parent_bg(master)
        super().__init__(
            master, width=size, height=size, bg=bg, highlightthickness=0, bd=0, cursor="hand2"
        )
        self._name = name
        self._icon_size = icon_size
        self._color = color
        self._bg = bg
        self._hover_bg = hover_bg
        self._command = command
        self._paint()
        self.bind("<Enter>", lambda _e: self._paint(hover=True))
        self.bind("<Leave>", lambda _e: self._paint())
        self.bind("<Button-1>", lambda _e: self._command())

    def _paint(self, hover: bool = False) -> None:
        self.delete("all")
        fill = self._hover_bg if hover else self._bg
        self.configure(bg=fill)
        rounded_rect(self, 1, 1, int(self["width"]) - 1, int(self["height"]) - 1, 7, fill=fill)
        pad = (int(self["width"]) - self._icon_size) / 2
        draw_icon(
            self,
            self._name,
            self._icon_size,
            self._color,
            fill,
            offset_x=pad,
            offset_y=pad,
        )


class Avatar(tk.Canvas):
    def __init__(self, master: tk.Misc, text: str, size: int = 46, bg: str | None = None):
        bg = bg or Icon._parent_bg(master)
        super().__init__(master, width=size, height=size, bg=bg, highlightthickness=0, bd=0)
        self._size = size
        self._bg = bg
        self._text = text
        self._draw()

    def _draw(self) -> None:
        self.delete("all")
        self.create_oval(1, 1, self._size - 1, self._size - 1, fill="#D9D9D9", outline="")
        self.create_text(
            self._size / 2,
            self._size / 2 + 1,
            text=self._text,
            fill=COLORS["text"],
            font=font(max(9, int(self._size * 0.27)), "bold"),
        )

    def set_text(self, text: str) -> None:
        self._text = text
        self._draw()


class Badge(tk.Label):
    def __init__(
        self,
        master: tk.Misc,
        text: str,
        background: str = COLORS["soft"],
        foreground: str = COLORS["muted"],
        **kwargs,
    ):
        super().__init__(
            master,
            text=text,
            bg=background,
            fg=foreground,
            font=font(9),
            padx=9,
            pady=3,
            **kwargs,
        )


class Card(tk.Canvas):
    """Белая карточка со скруглёнными углами и внутренним контейнером body."""

    def __init__(
        self,
        master: tk.Misc,
        padding: int = 18,
        radius: int = 16,
        fill: str = COLORS["card"],
        border: str = COLORS["border"],
        **kwargs,
    ):
        parent_bg = Icon._parent_bg(master)
        super().__init__(
            master,
            bg=parent_bg,
            highlightthickness=0,
            bd=0,
            width=100,
            height=200,
            **kwargs,
        )
        self._padding = padding
        self._radius = radius
        self._fill = fill
        self._border = border
        self._autosize = True
        self.body = tk.Frame(self, bg=fill)
        self._window = self.create_window(padding, padding, anchor="nw", window=self.body)
        self.bind("<Configure>", self._on_resize)
        self.body.bind("<Configure>", self._on_body)

    def _on_body(self, _event=None) -> None:
        if not self._autosize:
            return
        height = self.body.winfo_reqheight() + 2 * self._padding
        if abs(int(self["height"]) - height) > 1:
            self.configure(height=height)

    def _on_resize(self, event) -> None:
        width = max(2, event.width)
        height = max(2, event.height)
        self.itemconfigure(self._window, width=max(1, width - 2 * self._padding))
        self.delete("shape")
        rounded_rect(
            self,
            1,
            1,
            width - 1,
            height - 1,
            self._radius,
            fill=self._fill,
            outline=self._border,
            tags="shape",
        )
        self.tag_lower("shape")

    def set_autosize(self, value: bool, height: int | None = None) -> None:
        self._autosize = value
        if height is not None:
            self.configure(height=height)


class ScrollFrame(tk.Frame):
    def __init__(self, master: tk.Misc, bg: str = COLORS["content"]):
        super().__init__(master, bg=bg)
        self.canvas = tk.Canvas(self, bg=bg, highlightthickness=0, bd=0)
        self.scrollbar = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=self.scrollbar.set)
        self.scrollbar.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)
        self.inner = tk.Frame(self.canvas, bg=bg)
        self._window = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.inner.bind("<Configure>", self._on_inner)
        self.canvas.bind("<Configure>", self._on_canvas)
        self.canvas.bind("<Enter>", self._bind_wheel)
        self.canvas.bind("<Leave>", self._unbind_wheel)
        self._wheel_bound = False

    def _on_inner(self, _event=None) -> None:
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def _on_canvas(self, event) -> None:
        self.canvas.itemconfigure(self._window, width=event.width)

    def _bind_wheel(self, _event=None) -> None:
        self.canvas.bind_all("<MouseWheel>", self._on_wheel)
        self._wheel_bound = True

    def _unbind_wheel(self, _event=None) -> None:
        if self._wheel_bound:
            self.canvas.unbind_all("<MouseWheel>")
            self._wheel_bound = False

    def _on_wheel(self, event) -> None:
        self.canvas.yview_scroll(int(-event.delta / 120), "units")

    def scroll_to_top(self) -> None:
        self.canvas.yview_moveto(0)


# ---------------------------------------------------------------------------
# Кнопки и заголовки
# ---------------------------------------------------------------------------


def make_button(
    parent: tk.Misc,
    text: str,
    command: Callable | None = None,
    style: str = "primary",
    icon: str | None = None,
    **kwargs,
) -> tk.Button:
    palettes = {
        "primary": (COLORS["primary"], COLORS["white"], COLORS["primary_hover"]),
        "secondary": (COLORS["soft"], COLORS["text"], COLORS["soft_hover"]),
        "ghost": (kwargs.pop("bg", COLORS["card"]), COLORS["muted"], COLORS["soft"]),
        "danger": (COLORS["red_soft"], COLORS["red"], "#FADADA"),
    }
    bg, fg, active = palettes.get(style, palettes["primary"])
    return tk.Button(
        parent,
        text=text,
        command=command,
        bg=bg,
        fg=fg,
        activebackground=active,
        activeforeground=fg,
        font=font(10, "bold" if style == "primary" else "normal"),
        relief=tk.FLAT,
        bd=0,
        padx=14,
        pady=7,
        cursor="hand2",
        highlightthickness=0,
        **kwargs,
    )


def card_header(
    parent: tk.Misc,
    title: str,
    action_text: str | None = None,
    command: Callable | None = None,
) -> tk.Frame:
    row = tk.Frame(parent, bg=COLORS["card"])
    row.pack(fill="x", pady=(0, 10))
    tk.Label(
        row, text=title, bg=COLORS["card"], fg=COLORS["text"], font=font(13, "bold")
    ).pack(side="left")
    if action_text:
        link = tk.Label(
            row,
            text=action_text,
            bg=COLORS["card"],
            fg=COLORS["muted"],
            font=font(9),
            cursor="hand2" if command else "arrow",
        )
        link.pack(side="right")
        if command:
            link.bind("<Button-1>", lambda _e: command())
            link.bind("<Enter>", lambda _e: link.configure(fg=COLORS["text"]))
            link.bind("<Leave>", lambda _e: link.configure(fg=COLORS["muted"]))
    return row


def empty_state(parent: tk.Misc, text: str, bg: str = COLORS["card"]) -> None:
    tk.Label(
        parent,
        text=text,
        bg=bg,
        fg=COLORS["muted_light"],
        font=font(10),
        anchor="w",
        justify="left",
    ).pack(fill="x", pady=8)


def list_row(
    parent: tk.Misc,
    title: str,
    subtitle: str = "",
    right: str = "",
    icon: str | None = None,
    icon_bg: str = COLORS["soft"],
    badge: tuple[str, str, str] | None = None,
    actions: Iterable[tuple[str, Callable]] = (),
    on_click: Callable | None = None,
) -> tk.Frame:
    """Строка списка: иконка, заголовок, подпись, правая часть и действия."""
    row = tk.Frame(parent, bg=COLORS["card"], cursor="hand2" if on_click else "arrow")
    row.pack(fill="x", pady=2)
    inner = tk.Frame(row, bg=COLORS["card"])
    inner.pack(fill="x", padx=2, pady=6)

    if icon:
        icon_canvas = tk.Canvas(
            inner, width=30, height=30, bg=COLORS["card"], highlightthickness=0, bd=0
        )
        icon_canvas.pack(side="left", padx=(0, 10))
        rounded_rect(icon_canvas, 0, 0, 30, 30, 15, fill=icon_bg)
        draw_icon(icon_canvas, icon, 17, COLORS["text"], icon_bg, offset_x=6.5, offset_y=6.5)

    right_box = tk.Frame(inner, bg=COLORS["card"])
    right_box.pack(side="right", padx=(8, 0))
    for icon_name, action in actions:
        IconButton(right_box, icon_name, action, size=26, icon_size=14).pack(
            side="right", padx=(0, 2)
        )
    if badge:
        text, bg, fg = badge
        Badge(right_box, text, background=bg, foreground=fg).pack(side="right", padx=(6, 0))
    if right:
        tk.Label(
            right_box,
            text=right,
            bg=COLORS["card"],
            fg=COLORS["muted"],
            font=font(9),
            anchor="e",
        ).pack(side="right", padx=(6, 0))

    text_box = tk.Frame(inner, bg=COLORS["card"])
    text_box.pack(side="left", fill="x", expand=True)
    title_label = tk.Label(
        text_box,
        text=shorten(title, 55),
        bg=COLORS["card"],
        fg=COLORS["text"],
        font=font(10, "bold"),
        anchor="w",
        justify="left",
    )
    title_label.pack(fill="x")
    subtitle_label = None
    if subtitle:
        subtitle_label = tk.Label(
            text_box,
            text=shorten(subtitle, 55),
            bg=COLORS["card"],
            fg=COLORS["muted"],
            font=font(9),
            anchor="w",
            justify="left",
        )
        subtitle_label.pack(fill="x")

    if on_click:
        bind_tree(row, "<Button-1>", lambda _e: on_click())

    def hover(active: bool) -> None:
        color = COLORS["soft"] if active else COLORS["card"]
        for widget in (row, inner, text_box, right_box):
            widget.configure(bg=color)
        title_label.configure(bg=color)
        if subtitle_label is not None:
            subtitle_label.configure(bg=color)

    row.bind("<Enter>", lambda _e: hover(True))
    row.bind("<Leave>", lambda _e: hover(False))
    return row


def divider(parent: tk.Misc, pady: int = 4) -> None:
    tk.Frame(parent, bg=COLORS["border"], height=1).pack(fill="x", pady=pady)
