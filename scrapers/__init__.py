"""Scrapers package."""

from scrapers.base import USER_AGENT, fetch_html, parse_wikitables_to_records

__version__ = "0.1.1"
__all__ = ["USER_AGENT", "fetch_html", "parse_wikitables_to_records"]
