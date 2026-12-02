"""Страницы приложения."""

from .documents import DocumentsPage
from .home import HomePage

PAGES = {
    "home": HomePage,
    "documents": DocumentsPage,
}
