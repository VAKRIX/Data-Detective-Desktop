"""Central registry for the desktop application's navigable pages."""

from desktop.pages.home import HomePage
from desktop.pages.data_overview import DataOverviewPage
from desktop.pages.issue_detection import IssueDetectionPage
from desktop.pages.data_cleaning import DataCleaningPage
from desktop.pages.validation import ValidationPage
from desktop.pages.reports import ReportsPage


PAGE_REGISTRY = {
    "Home": HomePage,
    "Data Overview": DataOverviewPage,
    "Issue Detection": IssueDetectionPage,
    "Data Cleaning": DataCleaningPage,
    "Validation": ValidationPage,
    "Reports": ReportsPage,
}

PAGE_NAMES = tuple(PAGE_REGISTRY)

__all__ = ["PAGE_NAMES", "PAGE_REGISTRY"]
