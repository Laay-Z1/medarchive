"""Страницы приложения."""

from .home import HomePage
from .medcard import MedcardPage
from .meds import MedsPage

PAGES = {
    "home": HomePage,
    "medcard": MedcardPage,
    "meds": MedsPage,
}
