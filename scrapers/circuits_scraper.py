"""Scrape circuit lists from Wikipedia."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from scrapers.base import fetch_html, parse_wikitables_to_records

__version__ = "0.1.1"

# Broad list pages; adjust if Wikipedia titles change.
CIRCUIT_LIST_PAGES: list[tuple[str, str]] = [
    ("motor_racing_circuits", "https://en.wikipedia.org/wiki/List_of_motor_racing_circuits"),
]


def scrape_circuit_lists(raw_dir: Path, delay_s: float = 0.8) -> list[Path]:
    raw_dir.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    for slug, url in CIRCUIT_LIST_PAGES:
        html = fetch_html(url, delay_s=delay_s)
        records = parse_wikitables_to_records(html, url)
        df = pd.DataFrame(records) if records else pd.DataFrame([{"source_page": url}])
        out = raw_dir / f"circuits_{slug}.csv"
        df.to_csv(out, index=False, encoding="utf-8")
        written.append(out)
    return written


if __name__ == "__main__":
    scrape_circuit_lists(Path("data/raw"))
