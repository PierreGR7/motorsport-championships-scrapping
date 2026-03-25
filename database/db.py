"""SQLite helpers: schema init and loading processed CSVs."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd

__version__ = "0.1.1"

SCHEMA_PATH = Path(__file__).resolve().parent / "schema.sql"

CHAMPIONSHIP_COLS = [
    "name",
    "type",
    "category",
    "level",
    "country",
    "website",
    "source_url",
    "wiki_url",
]
TEAM_OUT = ["name", "championship_id", "country", "website"]
CIRCUIT_COLS = ["name", "country", "city", "length_km", "latitude", "longitude", "source_url"]
EVENT_OUT = ["championship_id", "circuit_id", "event_date", "name"]


def connect(db_path: Path | str) -> sqlite3.Connection:
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path))
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_schema(conn: sqlite3.Connection) -> None:
    sql = SCHEMA_PATH.read_text(encoding="utf-8")
    conn.executescript(sql)
    conn.commit()


def _df_subset(df: pd.DataFrame, cols: list[str]) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(columns=cols)
    out = df.copy()
    for c in cols:
        if c not in out.columns:
            out[c] = None
    return out[cols]


def replace_from_dataframes(
    conn: sqlite3.Connection,
    championships: pd.DataFrame,
    teams: pd.DataFrame,
    circuits: pd.DataFrame,
    events: pd.DataFrame,
) -> None:
    """Truncate tables (respect FK order) and reload from DataFrames."""
    conn.executescript(
        """
        DELETE FROM events;
        DELETE FROM teams;
        DELETE FROM circuits;
        DELETE FROM championships;
        """
    )
    conn.commit()

    ch = _df_subset(championships, CHAMPIONSHIP_COLS)
    if not ch.empty:
        ch.to_sql("championships", conn, if_exists="append", index=False)

    ref = pd.read_sql(
        "SELECT id AS championship_id, COALESCE(wiki_url,'') AS wiki_url, name AS championship_name_ref FROM championships",
        conn,
    )

    if not teams.empty:
        t = teams.copy()
        if "championship_wiki_url" in t.columns:
            t = t.drop(columns=["championship_id"], errors="ignore")
            t = t.merge(
                ref[["championship_id", "wiki_url"]],
                left_on="championship_wiki_url",
                right_on="wiki_url",
                how="left",
            )
            t = t.drop(columns=["wiki_url"], errors="ignore")
        elif "championship_name" in t.columns and "championship_id" not in t.columns:
            t = t.merge(
                ref[["championship_id", "championship_name_ref"]],
                left_on="championship_name",
                right_on="championship_name_ref",
                how="left",
            )
            t = t.drop(columns=["championship_name_ref"], errors="ignore")
        t = _df_subset(t, TEAM_OUT)
        t.to_sql("teams", conn, if_exists="append", index=False)

    ci = _df_subset(circuits, CIRCUIT_COLS)
    if not ci.empty:
        ci.to_sql("circuits", conn, if_exists="append", index=False)

    if not events.empty:
        e = events.copy()
        if "championship_id" not in e.columns or e["championship_id"].isna().all():
            if "championship_name" in e.columns:
                r2 = pd.read_sql("SELECT id AS championship_id, name AS championship_name FROM championships", conn)
                e = e.merge(r2, on="championship_name", how="left")
        if "circuit_id" not in e.columns or e["circuit_id"].isna().all():
            if "circuit_name" in e.columns:
                r3 = pd.read_sql("SELECT id AS circuit_id, name AS circuit_name FROM circuits", conn)
                e = e.merge(r3, on="circuit_name", how="left")
        e = _df_subset(e, EVENT_OUT)
        e.to_sql("events", conn, if_exists="append", index=False)

    conn.commit()


def load_processed_and_replace(db_path: Path, processed_dir: Path) -> None:
    """Load championships.csv, teams.csv, circuits.csv, events.csv into DB."""

    def _read(name: str) -> pd.DataFrame:
        p = processed_dir / name
        if not p.exists():
            return pd.DataFrame()
        return pd.read_csv(p, encoding="utf-8")

    conn = connect(db_path)
    try:
        init_schema(conn)
        replace_from_dataframes(
            conn,
            _read("championships.csv"),
            _read("teams.csv"),
            _read("circuits.csv"),
            _read("events.csv"),
        )
    finally:
        conn.close()
