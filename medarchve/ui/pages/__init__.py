"""Страницы приложения."""

from .home import HomePage
from .meds import MedsPage

PAGES = {
    "home": HomePage,
    "meds": MedsPage,
}
