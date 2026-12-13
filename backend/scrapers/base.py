from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime, timezone
from typing import Optional
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from backend.app.models import OpportunityCreate

DEFAULT_USER_AGENT = (
    "Tech4GoodBot/0.2 (+https://github.com/ttnandi156/tech4good; "
    "undergraduate-research-aggregator)"
)


def clean_whitespace(text: Optional[str]) -> str:
    """Collapse repeated whitespace in extracted HTML text."""
    if not text:
        return ""
    return " ".join(text.split())


def resolve_url(base_url: str, href: Optional[str]) -> str:
    """Resolve relative HTML links against the source page URL."""
    if not href:
        return base_url
    return urljoin(base_url, href.strip())


class BaseScraper(ABC):
    """Base class for polite Requests + BeautifulSoup opportunity scrapers."""

    source_name: str = "Unknown"
    default_url: str = ""

    def __init__(
        self,
        timeout_seconds: int = 15,
        session: Optional[requests.Session] = None,
    ) -> None:
        self.timeout_seconds = timeout_seconds
        self.session = session or requests.Session()
        self.session.headers.setdefault("User-Agent", DEFAULT_USER_AGENT)

    def fetch_html(self, url: Optional[str] = None) -> str:
        target = url or self.default_url
        if not target:
            raise ValueError("Scraper target URL must be provided.")
        response = self.session.get(target, timeout=self.timeout_seconds)
        response.raise_for_status()
        return response.text

    @abstractmethod
    def parse_html(
        self, html: str, source_url: Optional[str] = None
    ) -> list[OpportunityCreate]:
        """Extract OpportunityCreate items from raw HTML."""

    def scrape(self, url: Optional[str] = None) -> list[OpportunityCreate]:
        target = url or self.default_url
        html = self.fetch_html(target)
        return self.parse_html(html, source_url=target)

    @staticmethod
    def today_iso() -> str:
        return datetime.now(timezone.utc).date().isoformat()

    @staticmethod
    def make_soup(html: str) -> BeautifulSoup:
        return BeautifulSoup(html, "html.parser")
