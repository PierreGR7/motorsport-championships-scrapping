"""Modular team scrapers: registry + Wikipedia pilot (Super GT teams table)."""

from __future__ import annotations

from pathlib import Path
from typing import Callable

import pandas as pd

from scrapers.base import fetch_html, parse_wikitables_to_records

__version__ = "0.1.1"


def _table_records_to_team_rows(
    records: list[dict],
    championship_wiki_url: str,
    name_keys: tuple[str, ...] = ("Team", "Constructor", "Name", "Team Name"),
) -> pd.DataFrame:
    rows: list[dict] = []
    for rec in records:
        name_val = ""
        for k in name_keys:
            if k in rec and rec[k]:
                name_val = str(rec[k]).strip()
                break
        if not name_val:
            first_cols = [k for k in rec if k not in ("source_page", "table_index", "row_index", "wiki_url")]
            if first_cols:
                v = rec.get(first_cols[0], "")
                name_val = str(v).strip() if v else ""
        if not name_val or name_val.lower() in ("team", "constructor"):
            continue
        rows.append(
            {
                "name": name_val,
                "country": rec.get("Country") or rec.get("Nation") or rec.get("Nationality"),
                "website": None,
                "championship_wiki_url": championship_wiki_url,
            }
        )
    return pd.DataFrame(rows)


def scrape_super_gt_teams_wiki(raw_dir: Path, delay_s: float = 0.8) -> Path | None:
    """Pilot: Super GT Wikipedia page — teams appear in wikitables."""
    url = "https://en.wikipedia.org/wiki/Super_GT"
    html = fetch_html(url, delay_s=delay_s)
    records = parse_wikitables_to_records(html, url)
    if not records:
        return None
    team_like = [r for r in records if any(k in r for k in ("Team", "Constructor", "Manufacturer"))]
    df = _table_records_to_team_rows(team_like, championship_wiki_url=url)
    if df.empty:
        df = _table_records_to_team_rows(records, championship_wiki_url=url)
    raw_dir.mkdir(parents=True, exist_ok=True)
    out = raw_dir / "teams_super_gt_wiki.csv"
    df.to_csv(out, index=False, encoding="utf-8")
    return out


TeamScraperFn = Callable[[Path, float], Path | None]

TEAM_SCRAPERS: dict[str, TeamScraperFn] = {
    "super_gt_wiki": scrape_super_gt_teams_wiki,
}


def run_registered_team_scrapers(raw_dir: Path, keys: list[str] | None = None, delay_s: float = 0.8) -> list[Path]:
    """Run selected team scrapers (default: all)."""
    written: list[Path] = []
    use = keys if keys is not None else list(TEAM_SCRAPERS.keys())
    for k in use:
        fn = TEAM_SCRAPERS.get(k)
        if not fn:
            continue
        p = fn(raw_dir, delay_s=delay_s)
        if p:
            written.append(p)
    return written
