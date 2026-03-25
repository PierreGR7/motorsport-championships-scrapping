"""Scrape championship list pages from English Wikipedia."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from scrapers.base import fetch_html, parse_wikitables_to_records

__version__ = "0.1.1"

# PRD URLs (List_of_* ) often 404 after Wikipedia moves — use equivalent pages with wikitables.
WIKI_CHAMPIONSHIP_LISTS: list[tuple[str, str]] = [
    ("motor_racing_overview", "https://en.wikipedia.org/wiki/Auto_racing"),
    ("endurance_wec", "https://en.wikipedia.org/wiki/FIA_World_Endurance_Championship"),
    ("world_rally_championship", "https://en.wikipedia.org/wiki/World_Rally_Championship"),
    ("karting_world_championship", "https://en.wikipedia.org/wiki/Karting_World_Championship"),
    # Aligné avec le scraper équipes pilote (`teams_scraper.super_gt_wiki`)
    ("super_gt", "https://en.wikipedia.org/wiki/Super_GT"),
]


def scrape_wiki_championship_lists(
    raw_dir: Path,
    delay_s: float = 0.8,
) -> list[Path]:
    """Fetch each list page, parse wikitables, save one CSV per page under raw_dir."""
    raw_dir.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    for slug, url in WIKI_CHAMPIONSHIP_LISTS:
        html = fetch_html(url, delay_s=delay_s)
        records = parse_wikitables_to_records(html, url)
        if not records:
            df = pd.DataFrame(
                [{"source_page": url, "note": "no_wikitable_found"}]
            )
        else:
            df = pd.DataFrame(records)
        out = raw_dir / f"wiki_{slug}.csv"
        df.to_csv(out, index=False, encoding="utf-8")
        written.append(out)
    return written


if __name__ == "__main__":
    scrape_wiki_championship_lists(Path("data/raw"))
