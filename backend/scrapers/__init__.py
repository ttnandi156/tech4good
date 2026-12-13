"""Web scrapers and ingestion utilities for Tech4Good."""

from backend.scrapers.base import BaseScraper
from backend.scrapers.sources import (
    SCRAPER_REGISTRY,
    NihOiteScraper,
    NsfReuSiteScraper,
    PathwaysToScienceScraper,
)

__all__ = [
    "BaseScraper",
    "NihOiteScraper",
    "NsfReuSiteScraper",
    "PathwaysToScienceScraper",
    "SCRAPER_REGISTRY",
]
