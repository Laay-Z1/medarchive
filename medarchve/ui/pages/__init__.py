"""Страницы приложения."""

from .home import HomePage
from .medcard import MedcardPage
from .meds import MedsPage
from .plan import PlanPage

PAGES = {
    "home": HomePage,
    "medcard": MedcardPage,
    "meds": MedsPage,
    "plan": PlanPage,
}
