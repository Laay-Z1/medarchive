"""Страницы приложения."""

from .documents import DocumentsPage
from .home import HomePage
from .medcard import MedcardPage
from .meds import MedsPage
from .plan import PlanPage
from .settings import SettingsPage

PAGES = {
    "home": HomePage,
    "medcard": MedcardPage,
    "meds": MedsPage,
    "plan": PlanPage,
    "documents": DocumentsPage,
    "settings": SettingsPage,
}
