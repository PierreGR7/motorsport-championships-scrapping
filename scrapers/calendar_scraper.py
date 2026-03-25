"""Placeholder for calendar / event scraping from official sites or season pages."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

__version__ = "0.1.1"


def scrape_calendars(_raw_dir: Path, _delay_s: float = 0.8) -> list[Path]:
    """Return empty dataset shape until a stable source is wired (see PRD Phase 5)."""
    return []


def empty_events_dataframe() -> pd.DataFrame:
    return pd.DataFrame(
        columns=["championship_name", "circuit_name", "event_date", "name"]
    )
