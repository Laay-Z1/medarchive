"""Переиспользуемые элементы интерфейса «МедАрхива»."""

from __future__ import annotations

import tkinter as tk
from pathlib import Path
from tkinter import ttk
from typing import Callable, Iterable

from .theme import COLORS, font

_ICONS_DIR = Path(__file__).resolve().parent / "assets" / "icons" / "png"

# Имена, которые исторически используются в интерфейсе, → файлы набора.
ICON_ASSETS = {
    "home": "icons_home",
    "mini-folder": "mini_folder",
    "folder": "folder",
    "pill": "pill",
    "calendar": "calendar",
    "clock": "calendar",
    "document": "icon_document",
    "settings": "settings",
    "gear": "settings",
    "heart": "main_icon",
    "plus": "plus",
    "flask": "analyzes",
    "analyzes": "analyzes",
    "stethoscope": "visits",
    "visits": "visits",
    "user": "visits",
    "destinations": "destinations",
    "save": "mini_folder",
    "bell": "pill",
    "check": "destinations",
}

# У этих иконок сохраняются авторские цвета (папка и логотип).
NATIVE_ICONS = {"folder", "main_icon"}

# Для мелких служебных стрелок в наборе нет SVG — используем текстовые знаки.
ICON_GLYPHS = {"chevron": "›", "arrow-left": "←"}

# Действия рисуются простыми линиями: готовых SVG для них в наборе нет.
ACTION_ICONS = {"edit", "trash", "open", "download"}

_ICON_CACHE: dict[tuple[str, int, str], tk.PhotoImage] = {}
_ICON_INDEX: dict[tuple[str, str], list[tuple[int, Path]]] | None = None


# ---------------------------------------------------------------------------
# Рисование
# ---------------------------------------------------------------------------


def _normalize_color(color: str) -> str:
    value = (color or "").strip()
    if value.startswith("#"):
        value = value[1:]
    return value.lower()


def _asset_index() -> dict[tuple[str, str], list[tuple[int, Path]]]:
    """Один раз собирает список готовых PNG по имени, размеру и цвету."""
    global _ICON_INDEX
    if _ICON_INDEX is None:
        index: dict[tuple[str, str], list[tuple[int, Path]]] = {}
        if _ICONS_DIR.is_dir():
            for path in _ICONS_DIR.glob("*.png"):
                try:
                    asset, size, color = path.stem.split("__")
                    index.setdefault((asset, color), []).append((int(size), path))
                except ValueError:
                    continue
            for items in index.values():
                items.sort()
        _ICON_INDEX = index
    return _ICON_INDEX


def _load_icon(asset: str, size: int, color: str) -> tk.PhotoImage | None:
    key = (asset, size, color)
    cached = _ICON_CACHE.get(key)
    if cached is not None:
        return cached

    index = _asset_index()
    variants = index.get((asset, color))
    if not variants:
        # Запасной вариант: тот же рисунок в другом цвете.
        colors = sorted({color_name for (name, color_name) in index if name == asset})
        if not colors:
            return None
        variants = index[(asset, colors[0])]

    chosen_size, chosen_path = min(variants, key=lambda item: abs(item[0] - size))
    photo = tk.PhotoImage(file=str(chosen_path))
    if photo.width() != size:
        if photo.width() > size and photo.width() % size == 0:
            photo = photo.subsample(photo.width() // size)
        elif photo.width() < size and size % photo.width() == 0:
            photo = photo.zoom(size // photo.width())

    _ICON_CACHE[key] = photo
    return photo


class Tooltip:
    """Всплывающая подсказка при наведении на элемент."""

    def __init__(self, widget: tk.Misc, text: str, delay: int = 450):
        self.widget = widget
        self.text = text
        self.delay = delay
        self._after_id: str | None = None
        self._window: tk.Toplevel | None = None
        widget.bind("<Enter>", self._schedule, add="+")
        widget.bind("<Leave>", self._hide, add="+")
        widget.bind("<ButtonPress>", self._hide, add="+")
        widget.bind("<Destroy>", self._hide, add="+")

    def set_text(self, text: str) -> None:
        self.text = text
        if self._window is not None:
            self._hide()
            self._schedule()

    def _schedule(self, _event=None) -> None:
        self._cancel()
        self._after_id = self.widget.after(self.delay, self._show)

    def _show(self) -> None:
        self._after_id = None
        if self._window is not None or not self.text:
            return
        try:
            if not self.widget.winfo_exists():
                return
        except tk.TclError:
            return
        x = self.widget.winfo_pointerx() + 14
        y = self.widget.winfo_pointery() + 16
        window = tk.Toplevel(self.widget)
        window.wm_overrideredirect(True)
        window.attributes("-topmost", True)
        window.configure(bg=COLORS["border"])
        tk.Label(
            window,
            text=self.text,
            bg=COLORS["text"],
            fg=COLORS["white"],
            font=font(8),
            padx=8,
            pady=4,
        ).pack(padx=1, pady=1)
        window.update_idletasks()
        width = window.winfo_reqwidth()
        screen_width = window.winfo_screenwidth()
        if x + width > screen_width - 8:
            x = max(8, screen_width - width - 8)
        window.wm_geometry(f"+{x}+{y}")
        self._window = window

    def _hide(self, _event=None) -> None:
        self._cancel()
        if self._window is not None:
            try:
                self._window.destroy()
            except tk.TclError:
                pass
            self._window = None

    def _cancel(self) -> None:
        if self._after_id is not None:
            try:
                self.widget.after_cancel(self._after_id)
            except tk.TclError:
                pass
            self._after_id = None


def draw_circle(
    canvas: tk.Canvas,
    size: int,
    color: str,
    offset_x: float = 0,
    offset_y: float = 0,
) -> None:
    """Рисует ровный круг с готовым сглаженным краем."""
    key = _normalize_color(color)
    variants = _asset_index().get(("circle", key))
    if variants:
        photo = _load_icon("circle", size, key)
        if photo is not None and photo.width() == size:
            canvas.create_image(offset_x, offset_y, image=photo, anchor="nw")
            return
    canvas.create_oval(
        offset_x,
        offset_y,
        offset_x + size,
        offset_y + size,
        fill=color,
        outline=color,
    )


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


def _draw_action_icon(
    canvas: tk.Canvas,
    name: str,
    size: int,
    color: str,
    offset_x: float,
    offset_y: float,
) -> None:
    """Рисует маленькую иконку действия простыми линиями."""

    def px(value: float) -> float:
        return offset_x + value * size

    def py(value: float) -> float:
        return offset_y + value * size

    width = max(1.2, size * 0.09)
    kw = {
        "fill": color,
        "width": width,
        "capstyle": tk.ROUND,
        "joinstyle": tk.ROUND,
    }

    if name == "edit":
        canvas.create_line(
            px(0.18), py(0.82), px(0.30), py(0.78), px(0.22), py(0.70),
            px(0.18), py(0.82), **kw
        )
        canvas.create_line(px(0.30), py(0.78), px(0.82), py(0.26), **kw)
        canvas.create_line(px(0.22), py(0.70), px(0.74), py(0.18), **kw)
        canvas.create_line(px(0.74), py(0.18), px(0.86), py(0.30), **kw)
        canvas.create_line(px(0.82), py(0.26), px(0.86), py(0.30), **kw)
        canvas.create_line(px(0.66), py(0.26), px(0.78), py(0.38), **kw)
    elif name == "trash":
        canvas.create_line(px(0.18), py(0.28), px(0.82), py(0.28), **kw)
        canvas.create_line(px(0.38), py(0.16), px(0.62), py(0.16), **kw)
        canvas.create_line(
            px(0.28), py(0.28), px(0.34), py(0.84),
            px(0.66), py(0.84), px(0.72), py(0.28), **kw
        )
        canvas.create_line(px(0.43), py(0.42), px(0.45), py(0.70), **kw)
        canvas.create_line(px(0.57), py(0.42), px(0.55), py(0.70), **kw)
    elif name == "open":
        canvas.create_line(
            px(0.20), py(0.38), px(0.20), py(0.82),
            px(0.64), py(0.82), px(0.64), py(0.60), **kw
        )
        canvas.create_line(px(0.48), py(0.50), px(0.82), py(0.16), **kw)
        canvas.create_line(px(0.82), py(0.16), px(0.60), py(0.16), **kw)
        canvas.create_line(px(0.82), py(0.16), px(0.82), py(0.38), **kw)
    elif name == "download":
        canvas.create_line(px(0.50), py(0.14), px(0.50), py(0.62), **kw)
        canvas.create_line(
            px(0.34), py(0.46), px(0.50), py(0.62), px(0.66), py(0.46), **kw
        )
        canvas.create_line(
            px(0.18), py(0.74), px(0.18), py(0.86),
            px(0.82), py(0.86), px(0.82), py(0.74), **kw
        )


def draw_icon(
    canvas: tk.Canvas,
    name: str,
    size: int,
    color: str = COLORS["text"],
    bg: str = "",
    offset_x: float = 0,
    offset_y: float = 0,
) -> None:
    """Показывает иконку из набора в левом верхнем углу canvas.

    Размер `size` — сторона квадрата, в который вписывается рисунок.
    Параметр `bg` оставлен для совместимости: PNG уже прозрачные.
    """
    if name in ACTION_ICONS:
        _draw_action_icon(canvas, name, size, color, offset_x, offset_y)
        return

    glyph = ICON_GLYPHS.get(name)
    if glyph:
        canvas.create_text(
            offset_x + size / 2,
            offset_y + size / 2 + 1,
            text=glyph,
            fill=color,
            font=font(max(10, int(size * 0.95))),
            anchor="center",
        )
        return

    asset = ICON_ASSETS.get(name)
    if asset is None:
        return

    color_key = "native" if asset in NATIVE_ICONS else _normalize_color(color)
    photo = _load_icon(asset, size, color_key)
    if photo is None:
        return

    x = offset_x + (size - photo.width()) / 2
    y = offset_y + (size - photo.height()) / 2
    canvas.create_image(x, y, image=photo, anchor="nw")


def bind_tree(widget: tk.Misc, sequence: str, callback: Callable) -> None:
    widget.bind(sequence, callback, add="+")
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
    """Мини-кнопка с иконкой действия: карандаш, корзина, открыть, сохранить."""

    def __init__(
        self,
        master: tk.Misc,
        name: str,
        command: Callable,
        size: int = 24,
        icon_size: int = 13,
        bg: str | None = None,
        tooltip: str | None = None,
    ):
        bg = bg or Icon._parent_bg(master)
        super().__init__(
            master,
            width=size,
            height=size,
            bg=bg,
            highlightthickness=0,
            bd=0,
            cursor="hand2",
            takefocus=0,
        )
        self._name = name
        self._command = command
        self._size = size
        self._icon_size = icon_size
        self._bg = bg
        self._hover = False
        self.bind("<Button-1>", self._on_click)
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        if tooltip:
            self._tooltip = Tooltip(self, tooltip)
        self._draw()

    def _draw(self) -> None:
        self.delete("all")
        fill = self._bg
        if self._hover:
            fill = COLORS["soft_hover"]
            draw_circle(self, self._size, fill)
        if self._name == "trash":
            color = COLORS["red"] if self._hover else COLORS["muted"]
        else:
            color = COLORS["text"] if self._hover else COLORS["muted"]
        draw_icon(
            self,
            self._name,
            self._icon_size,
            color,
            fill,
            offset_x=(self._size - self._icon_size) / 2,
            offset_y=(self._size - self._icon_size) / 2,
        )

    def set_bg(self, bg: str) -> None:
        if self._bg == bg:
            return
        self._bg = bg
        self._draw()

    def _on_click(self, _event) -> str:
        self._command()
        return "break"

    def _on_enter(self, _event) -> None:
        self._hover = True
        self._draw()

    def _on_leave(self, _event) -> None:
        self._hover = False
        self._draw()


class Avatar(tk.Canvas):
    def __init__(
        self,
        master: tk.Misc,
        text: str,
        size: int = 46,
        bg: str | None = None,
        tooltip: str | None = None,
    ):
        bg = bg or Icon._parent_bg(master)
        super().__init__(master, width=size, height=size, bg=bg, highlightthickness=0, bd=0)
        self._size = size
        self._bg = bg
        self._text = text
        self._tooltip = Tooltip(self, tooltip) if tooltip else None
        self._draw()

    def _draw(self) -> None:
        self.delete("all")
        draw_circle(self, self._size, "#D9D9D9")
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

    def set_tooltip(self, text: str) -> None:
        if self._tooltip is not None:
            self._tooltip.set_text(text)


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
    inner.pack(fill="x", padx=2, pady=5)

    icon_canvas = None
    if icon:
        icon_canvas = tk.Canvas(
            inner, width=30, height=30, bg=COLORS["card"], highlightthickness=0, bd=0
        )
        icon_canvas.pack(side="left", padx=(0, 10))
        draw_circle(icon_canvas, 30, icon_bg)
        draw_icon(icon_canvas, icon, 17, COLORS["text"], icon_bg, offset_x=6.5, offset_y=6.5)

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

    meta = tk.Frame(text_box, bg=COLORS["card"])
    meta.pack(fill="x")

    right_box = tk.Frame(meta, bg=COLORS["card"])
    right_box.pack(side="right", padx=(8, 0))
    action_buttons: list[IconButton] = []
    action_tooltips = {
        "edit": "Изменить запись",
        "trash": "Удалить запись",
        "open": "Открыть файл",
        "download": "Сохранить файл",
    }
    for action_name, action in reversed(list(actions)):
        button = IconButton(
            right_box,
            action_name,
            action,
            bg=COLORS["card"],
            tooltip=action_tooltips.get(action_name),
        )
        button.pack(side="right", padx=(2, 0))
        action_buttons.append(button)
    if badge:
        text, bg, fg = badge
        Badge(right_box, text, background=bg, foreground=fg).pack(side="right", padx=(6, 0))
    right_label = None
    if right:
        right_label = tk.Label(
            right_box,
            text=right,
            bg=COLORS["card"],
            fg=COLORS["muted"],
            font=font(9),
            anchor="e",
        )
        right_label.pack(side="right", padx=(6, 0))

    subtitle_label = None
    if subtitle:
        subtitle_label = tk.Label(
            meta,
            text=shorten(subtitle, 55),
            bg=COLORS["card"],
            fg=COLORS["muted"],
            font=font(9),
            anchor="w",
            justify="left",
        )
        subtitle_label.pack(side="left", fill="x", expand=True)

    if on_click:
        bind_tree(row, "<Button-1>", lambda _e: on_click())

    def hover(active: bool) -> None:
        color = COLORS["soft"] if active else COLORS["card"]
        for widget in (row, inner, text_box, meta, right_box):
            widget.configure(bg=color)
        title_label.configure(bg=color)
        if subtitle_label is not None:
            subtitle_label.configure(bg=color)
        if icon_canvas is not None:
            icon_canvas.configure(bg=color)
        if right_label is not None:
            right_label.configure(
                bg=color, fg=COLORS["text"] if active else COLORS["muted"]
            )
        for button in action_buttons:
            button.set_bg(color)

    row.bind("<Enter>", lambda _e: hover(True))
    row.bind("<Leave>", lambda _e: hover(False))
    return row


def divider(parent: tk.Misc, pady: int = 4) -> None:
    tk.Frame(parent, bg=COLORS["border"], height=1).pack(fill="x", pady=pady)


def expandable_rows(
    parent: tk.Misc,
    items: Iterable,
    render_row: Callable[[tk.Misc, object], object],
    limit: int = 5,
    style: str = "ghost",
) -> tk.Button | None:
    """Рендерит список и сворачивает его до limit строк с кнопкой «Ещё».

    render_row(holder, item) должен сам создать и упаковать строку внутри holder.
    Если строк не больше limit, кнопка не добавляется.
    """
    items = list(items)
    box = tk.Frame(parent, bg=COLORS["card"])
    box.pack(fill="x")

    hidden: list[tk.Frame] = []
    for index, item in enumerate(items):
        holder = tk.Frame(box, bg=COLORS["card"])
        holder.pack(fill="x")
        render_row(holder, item)
        if index >= limit:
            holder.pack_forget()
            hidden.append(holder)

    if not hidden:
        return None

    count = len(hidden)
    expanded = False

    def toggle() -> None:
        nonlocal expanded
        expanded = not expanded
        if expanded:
            for holder in hidden:
                holder.pack(fill="x")
            button.configure(text="Свернуть")
        else:
            for holder in hidden:
                holder.pack_forget()
            button.configure(text=f"Ещё {count}")

    button = make_button(parent, f"Ещё {count}", toggle, style=style)
    button.pack(anchor="w", pady=(4, 0))
    return button
