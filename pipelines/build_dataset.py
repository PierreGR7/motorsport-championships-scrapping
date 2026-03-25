"""Run scrapers, clean data, write processed CSVs, load SQLite."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from database.db import load_processed_and_replace
from pipelines import cleaning
from scrapers.calendar_scraper import empty_events_dataframe
from scrapers.circuits_scraper import scrape_circuit_lists
from scrapers.teams_scraper import run_registered_team_scrapers
from scrapers.wiki_scraper import scrape_wiki_championship_lists

__version__ = "0.1.1"


def main() -> None:
    parser = argparse.ArgumentParser(description="Build motorsport processed datasets and SQLite DB.")
    parser.add_argument("--only", choices=("wiki", "circuits", "teams", "all"), default="all")
    parser.add_argument("--skip-teams", action="store_true")
    parser.add_argument("--skip-circuits", action="store_true")
    parser.add_argument("--delay", type=float, default=0.8, help="Delay between HTTP requests (seconds).")
    args = parser.parse_args()

    raw_dir = ROOT / "data" / "raw"
    processed_dir = ROOT / "data" / "processed"
    db_path = ROOT / "database" / "motorsport.db"
    processed_dir.mkdir(parents=True, exist_ok=True)

    if args.only in ("all", "wiki"):
        print("Scraping Wikipedia championship lists...")
        scrape_wiki_championship_lists(raw_dir, delay_s=args.delay)

    if args.only in ("all", "circuits") and not args.skip_circuits:
        print("Scraping Wikipedia circuit lists...")
        scrape_circuit_lists(raw_dir, delay_s=args.delay)

    if args.only in ("all", "teams") and not args.skip_teams:
        print("Scraping teams (registered pilots)...")
        run_registered_team_scrapers(raw_dir, delay_s=args.delay)

    print("Cleaning and writing processed CSVs...")
    ch = cleaning.load_and_merge_wiki_championships(raw_dir)
    ch.to_csv(processed_dir / "championships.csv", index=False, encoding="utf-8")

    ci = cleaning.load_circuits_raw(raw_dir)
    ci.to_csv(processed_dir / "circuits.csv", index=False, encoding="utf-8")

    te = cleaning.load_teams_raw(raw_dir)
    te.to_csv(processed_dir / "teams.csv", index=False, encoding="utf-8")

    ev = empty_events_dataframe()
    ev.to_csv(processed_dir / "events.csv", index=False, encoding="utf-8")

    print(f"Loading SQLite: {db_path}")
    load_processed_and_replace(db_path, processed_dir)
    print("Done.")


if __name__ == "__main__":
    main()
