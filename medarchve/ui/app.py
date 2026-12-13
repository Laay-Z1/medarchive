"""Приложение и главное окно с боковой навигацией."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox

from .auth_screen import AuthScreen
from .notify import ReminderNotifier
from .pages import PAGES
from .theme import COLORS, font, init_styles
from .widgets import Avatar, Icon, draw_icon, initials, rounded_rect


class NavItem(tk.Canvas):
    WIDTH = 214
    HEIGHT = 42

    def __init__(self, master: tk.Misc, label: str, icon_name: str, command):
        super().__init__(
            master,
            width=self.WIDTH,
            height=self.HEIGHT,
            bg=COLORS["sidebar"],
            highlightthickness=0,
            bd=0,
            cursor="hand2",
        )
        self._label = label
        self._icon = icon_name
        self._command = command
        self._active = False
        self._hover = False
        self._draw()
        self.bind("<Enter>", lambda _e: self._set_hover(True))
        self.bind("<Leave>", lambda _e: self._set_hover(False))
        self.bind("<Button-1>", lambda _e: self._command())

    def _set_hover(self, value: bool) -> None:
        self._hover = value
        self._draw()

    def set_active(self, value: bool) -> None:
        self._active = value
        self._draw()

    def _draw(self) -> None:
        self.delete("all")
        if self._active:
            background = COLORS["sidebar_active"]
        elif self._hover:
            background = COLORS["sidebar_hover"]
        else:
            background = COLORS["sidebar"]
        if background != COLORS["sidebar"]:
            rounded_rect(
                self, 0, 1, self.WIDTH, self.HEIGHT - 1, 11, fill=background
            )
        color = COLORS["text"] if (self._active or self._hover) else "#41464D"
        draw_icon(self, self._icon, 18, color, background, offset_x=15, offset_y=12)
        self.create_text(
            44,
            self.HEIGHT / 2,
            text=self._label,
            anchor="w",
            fill=color,
            font=font(10, "bold" if self._active else "normal"),
        )


class MainScreen(tk.Frame):
    def __init__(self, master: tk.Misc, app: "MedArchiveApp"):
        super().__init__(master, bg=COLORS["content"])
        self.app = app
        self.current_key: str | None = None
        self.page: tk.Frame | None = None
        self.nav_items: dict[str, NavItem] = {}

        sidebar = tk.Frame(self, bg=COLORS["sidebar"], width=248)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        self._build_logo(sidebar)

        nav = tk.Frame(sidebar, bg=COLORS["sidebar"])
        nav.pack(fill="x", padx=16)
        for key, label, icon_name in [
            ("home", "Главная", "home"),
            ("medcard", "Медицинская карта", "mini-folder"),
            ("meds", "Лекарства", "pill"),
            ("plan", "План лечения", "calendar"),
            ("documents", "Документы", "document"),
            ("settings", "Настройки", "gear"),
        ]:
            item = NavItem(nav, label, icon_name, lambda k=key: self.navigate(k))
            item.pack(fill="x", pady=1)
            self.nav_items[key] = item

        bottom = tk.Frame(sidebar, bg=COLORS["sidebar"])
        bottom.pack(side="bottom", fill="x", padx=16, pady=(10, 18))
        tk.Frame(bottom, bg="#BFEBCE", height=1).pack(fill="x", pady=(0, 10))
        tk.Label(
            bottom,
            text=f"Вы вошли как {app.current_user['login']}",
            bg=COLORS["sidebar"],
            fg="#4B5563",
            font=font(8),
            anchor="w",
        ).pack(fill="x", padx=12, pady=(0, 4))
        logout = NavItem(bottom, "Выйти из аккаунта", "arrow-left", self.app.logout)
        logout.pack(fill="x")

        self.content = tk.Frame(self, bg=COLORS["content"])
        self.content.pack(side="left", fill="both", expand=True)
        self.navigate("home")

    def _build_logo(self, sidebar: tk.Frame) -> None:
        logo_block = tk.Frame(sidebar, bg=COLORS["sidebar"])
        logo_block.pack(fill="x", pady=(30, 22))
        canvas = tk.Canvas(
            logo_block, width=54, height=54, bg=COLORS["sidebar"], highlightthickness=0
        )
        canvas.pack()
        draw_icon(canvas, "heart", 54, "#F87171")
        tk.Label(
            logo_block, text="МедАрхив", bg=COLORS["sidebar"], fg=COLORS["text"],
            font=font(19, "bold")
        ).pack(pady=(2, 0))
        tk.Label(
            logo_block,
            text="Ваша медицинская\nистория всегда под рукой",
            bg=COLORS["sidebar"],
            fg="#5B6470",
            font=font(8),
            justify="center",
        ).pack()

    def navigate(self, key: str) -> None:
        page_class = PAGES.get(key)
        if page_class is None:
            messagebox.showinfo("МедАрхив", "Раздел пока недоступен.", parent=self)
            return
        if self.current_key == key and self.page is not None:
            self.page.refresh()
            return
        if self.page is not None:
            self.page.destroy()
        self.current_key = key
        for nav_key, item in self.nav_items.items():
            item.set_active(nav_key == key)
        self.page = page_class(self.content, self.app)
        self.page.pack(fill="both", expand=True)

    def refresh(self) -> None:
        if self.page is not None:
            self.page.refresh()


class MedArchiveApp(tk.Tk):
    def __init__(self, conn):
        super().__init__()
        self.conn = conn
        self.current_user = None
        self.screen: tk.Frame | None = None
        self.notifier: ReminderNotifier | None = None

        self.title("МедАрхив — личная медицинская история")
        self.configure(bg=COLORS["content"])
        init_styles(self)
        self.minsize(1080, 720)
        self._center(1210, 800)
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.show_auth()

    def _center(self, width: int, height: int) -> None:
        self.update_idletasks()
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        x = max(0, (screen_width - width) // 2)
        y = max(0, (screen_height - height) // 2 - 20)
        self.geometry(f"{width}x{height}+{x}+{y}")

    def _swap(self, screen: tk.Frame) -> None:
        if self.screen is not None:
            self.screen.destroy()
        self.screen = screen
        screen.pack(fill="both", expand=True)

    def show_auth(self) -> None:
        self.current_user = None
        self._swap(AuthScreen(self, self))

    def on_login(self, user) -> None:
        self.current_user = user
        self._swap(MainScreen(self, self))
        self.notifier = ReminderNotifier(self, self.conn, int(user["id"]))

    def logout(self) -> None:
        if self.notifier is not None:
            self.notifier.stop()
            self.notifier = None
        if self.screen is not None:
            self.screen.destroy()
            self.screen = None
        self.show_auth()

    def _on_close(self) -> None:
        if self.notifier is not None:
            self.notifier.stop()
            self.notifier = None
        try:
            self.conn.close()
        finally:
            self.destroy()
