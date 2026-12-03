"""Формы и диалоги ввода."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import Callable, Iterable, Sequence

from ..auth import AuthError
from ..repository import RepositoryError
from ..validators import ValidationError
from .theme import COLORS, font
from .widgets import make_button


class FormDialog(tk.Toplevel):
    """Модальное окно с формой: заголовок, поля, ошибка и кнопки."""

    def __init__(
        self,
        parent: tk.Misc,
        title: str,
        subtitle: str = "",
        width: int = 500,
        save_text: str = "Сохранить",
    ):
        super().__init__(parent)
        self.withdraw()
        self.title(f"{title} — МедАрхив")
        self.configure(bg=COLORS["card"])
        self.resizable(False, False)
        self.transient(parent.winfo_toplevel())
        self.result = None
        self._width = width

        wrapper = tk.Frame(self, bg=COLORS["card"], padx=26, pady=22)
        wrapper.pack(fill="both", expand=True)

        tk.Label(
            wrapper, text=title, bg=COLORS["card"], fg=COLORS["text"],
            font=font(17, "bold"), anchor="w"
        ).pack(fill="x")
        if subtitle:
            tk.Label(
                wrapper, text=subtitle, bg=COLORS["card"], fg=COLORS["muted"],
                font=font(9), anchor="w", justify="left", wraplength=width - 52
            ).pack(fill="x", pady=(3, 0))

        self.form = tk.Frame(wrapper, bg=COLORS["card"])
        self.form.pack(fill="x", pady=(16, 0))

        self.error_label = tk.Label(
            wrapper, text="", bg=COLORS["card"], fg=COLORS["red"], font=font(9),
            anchor="w", justify="left", wraplength=width - 52
        )
        self.error_label.pack(fill="x")

        buttons = tk.Frame(wrapper, bg=COLORS["card"])
        buttons.pack(fill="x", pady=(14, 0))
        make_button(buttons, save_text, self.submit, style="primary").pack(side="right")
        make_button(buttons, "Отмена", self.destroy, style="secondary").pack(
            side="right", padx=(0, 8)
        )

        self.bind("<Escape>", lambda _e: self.destroy())
        self.protocol("WM_DELETE_WINDOW", self.destroy)

    # -- построение формы -------------------------------------------------

    def add_field(
        self,
        label: str,
        widget: tk.Widget,
        hint: str | None = None,
        required: bool = False,
    ) -> tk.Widget:
        block = tk.Frame(self.form, bg=COLORS["card"])
        block.pack(fill="x", pady=(0, 10))
        title_row = tk.Frame(block, bg=COLORS["card"])
        title_row.pack(fill="x")
        tk.Label(
            title_row,
            text=f"{label}{' *' if required else ''}",
            bg=COLORS["card"],
            fg=COLORS["text"],
            font=font(9, "bold"),
            anchor="w",
        ).pack(side="left")
        if hint:
            tk.Label(
                title_row,
                text=hint,
                bg=COLORS["card"],
                fg=COLORS["muted_light"],
                font=font(8),
                anchor="e",
            ).pack(side="right")
        widget.pack(fill="x", pady=(4, 0))
        return widget

    def add_inline_fields(self, items: Sequence[tuple[str, tk.Widget, str | None]]) -> None:
        block = tk.Frame(self.form, bg=COLORS["card"])
        block.pack(fill="x", pady=(0, 10))
        for index, (label, widget, hint) in enumerate(items):
            column = tk.Frame(block, bg=COLORS["card"])
            column.grid(row=0, column=index, sticky="ew", padx=(0, 8) if index == 0 else (8, 0))
            block.columnconfigure(index, weight=1, uniform="inline")
            title_row = tk.Frame(column, bg=COLORS["card"])
            title_row.pack(fill="x")
            tk.Label(
                title_row, text=label, bg=COLORS["card"], fg=COLORS["text"],
                font=font(9, "bold"), anchor="w"
            ).pack(side="left")
            if hint:
                tk.Label(
                    title_row, text=hint, bg=COLORS["card"],
                    fg=COLORS["muted_light"], font=font(8), anchor="e"
                ).pack(side="right")
            widget.pack(fill="x", pady=(4, 0))

    # -- показ и сохранение ----------------------------------------------

    def set_error(self, message: str) -> None:
        self.error_label.configure(text=message)

    def submit(self) -> None:
        self.set_error("")
        try:
            self.on_submit()
        except (ValidationError, AuthError, RepositoryError) as exc:
            self.set_error(str(exc))
        except Exception as exc:  # pragma: no cover - защита от неожиданных ошибок
            self.set_error(f"Не удалось сохранить изменения: {exc}")

    def on_submit(self) -> None:  # pragma: no cover - переопределяется
        raise NotImplementedError

    def show(self):
        self.update_idletasks()
        parent = self.master.winfo_toplevel()
        width = max(self._width, self.winfo_reqwidth())
        height = self.winfo_reqheight()
        x = parent.winfo_rootx() + max(0, (parent.winfo_width() - width) // 2)
        y = parent.winfo_rooty() + max(0, (parent.winfo_height() - height) // 3)
        self.geometry(f"{width}x{height}+{x}+{y}")
        self.deiconify()
        self.grab_set()
        self.focus_set()
        self.wait_window(self)
        return self.result


# ---------------------------------------------------------------------------
# Поля формы
# ---------------------------------------------------------------------------


def form_entry(parent: tk.Misc, value: str = "", width: int | None = None) -> ttk.Entry:
    entry = ttk.Entry(parent, style="Form.TEntry", font=font(10))
    if width:
        entry.configure(width=width)
    if value:
        entry.insert(0, value)
    return entry


def form_text(parent: tk.Misc, value: str = "", height: int = 3) -> tk.Text:
    widget = tk.Text(
        parent,
        height=height,
        wrap="word",
        bg=COLORS["soft"],
        fg=COLORS["text"],
        insertbackground=COLORS["text"],
        relief="flat",
        bd=0,
        highlightthickness=1,
        highlightbackground=COLORS["border"],
        highlightcolor=COLORS["text"],
        font=font(10),
        padx=8,
        pady=6,
    )
    if value:
        widget.insert("1.0", value)
    return widget


class PlaceholderEntry(ttk.Entry):
    """Поле ввода с подсказкой, исчезающей при фокусе."""

    def __init__(
        self,
        parent: tk.Misc,
        placeholder: str,
        value: str = "",
        style: str = "Form.TEntry",
    ):
        super().__init__(parent, style=style, font=font(10))
        self._placeholder = placeholder
        self._showing_placeholder = False
        self.bind("<FocusIn>", self._on_focus_in)
        self.bind("<FocusOut>", self._on_focus_out)
        self.set_value(value)

    def _on_focus_in(self, _event=None) -> None:
        if self._showing_placeholder:
            self.delete(0, tk.END)
            self.configure(foreground=COLORS["text"])
            self._showing_placeholder = False

    def _on_focus_out(self, _event=None) -> None:
        if not self.get().strip():
            self._show_placeholder()

    def _show_placeholder(self) -> None:
        self.delete(0, tk.END)
        self.insert(0, self._placeholder)
        self.configure(foreground=COLORS["muted_light"])
        self._showing_placeholder = True

    def set_value(self, value: str = "") -> None:
        self.delete(0, tk.END)
        self._showing_placeholder = False
        self.configure(foreground=COLORS["text"])
        if value:
            self.insert(0, value)
        else:
            self._show_placeholder()

    def value(self) -> str:
        return "" if self._showing_placeholder else self.get().strip()


class Choice(ttk.Combobox):
    """Выпадающий список «подпись → идентификатор»."""

    def __init__(
        self,
        parent: tk.Misc,
        options: Iterable[tuple[int | None, str]],
        current_id: int | None = None,
        optional: bool = False,
        optional_label: str = "— не выбрано —",
    ):
        self.options = list(options)
        if optional:
            self.options.insert(0, (None, optional_label))
        super().__init__(
            parent,
            values=[label for _, label in self.options],
            state="readonly",
            font=font(10),
            width=30,
        )
        if self.options:
            index = 0
            if current_id is not None:
                for position, (item_id, _label) in enumerate(self.options):
                    if item_id == current_id:
                        index = position
                        break
            self.current(index)

    def get_id(self) -> int | None:
        index = self.current()
        if index < 0:
            return None
        return self.options[index][0]

    def set_options(
        self,
        options: Iterable[tuple[int | None, str]],
        current_id: int | None = None,
        optional: bool = False,
        optional_label: str = "— не выбрано —",
    ) -> None:
        self.options = list(options)
        if optional:
            self.options.insert(0, (None, optional_label))
        self.configure(values=[label for _, label in self.options])
        index = 0
        if current_id is not None:
            for position, (item_id, _label) in enumerate(self.options):
                if item_id == current_id:
                    index = position
                    break
        if self.options:
            self.current(index)


def confirm(parent: tk.Misc, title: str, message: str) -> bool:
    from tkinter import messagebox

    return bool(messagebox.askyesno(title, message, parent=parent.winfo_toplevel()))


def show_error(parent: tk.Misc, message: str, title: str = "Ошибка") -> None:
    from tkinter import messagebox

    messagebox.showerror(title, message, parent=parent.winfo_toplevel())


def show_info(parent: tk.Misc, message: str, title: str = "МедАрхив") -> None:
    from tkinter import messagebox

    messagebox.showinfo(title, message, parent=parent.winfo_toplevel())
