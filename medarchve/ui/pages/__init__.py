"""Страницы приложения."""

from .home import HomePage
from .medcard import MedcardPage

PAGES = {
    "home": HomePage,
    "medcard": MedcardPage,
}
