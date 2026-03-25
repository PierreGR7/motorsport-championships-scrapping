"""Normalize countries, categories, and merge raw scrapes into processed DataFrames."""

from __future__ import annotations

import re
from pathlib import Path

import pandas as pd

__version__ = "0.1.1"

COUNTRY_ALIASES: dict[str, str] = {
    "uk": "UK",
    "united kingdom": "UK",
    "great britain": "UK",
    "england": "UK",
    "scotland": "UK",
    "wales": "UK",
    "u.k.": "UK",
    "usa": "US",
    "united states": "US",
    "united states of america": "US",
    "u.s.": "US",
    "u.s.a.": "US",
}


def normalize_country(value: str | float | None) -> str | None:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    s = str(value).strip()
    if not s:
        return None
    key = s.lower().rstrip(".")
    return COUNTRY_ALIASES.get(key, s)


def infer_category(series_name: str, source_slug: str) -> str:
    n = (series_name or "").lower()
    slug = source_slug.lower()
    if "rally" in slug or "rally" in n:
        return "Rally"
    if "kart" in slug or "kart" in n:
        return "Karting"
    if "endurance" in slug or "wec" in n or "le mans" in n:
        return "Endurance"
    if "gt3" in n or "gt4" in n or " gt" in n or n.startswith("gt"):
        return "GT"
    if "tcr" in n or "touring" in n:
        return "Touring"
    if "formula" in n or "f1" in n or "f2" in n or "f3" in n or "f4" in n:
        return "Single-seater"
    if "prototype" in n or "lmp" in n or "hypercar" in n:
        return "Prototype"
    if "one-make" in n or "cup" in n or "challenge" in n:
        return "One-make"
    return "Other"


def _pick_name_column(df: pd.DataFrame) -> str | None:
    meta = {"source_page", "table_index", "row_index", "wiki_url"}
    candidates = [
        "Series",
        "Championship",
        "Championships",
        "Name",
        "Series Name",
        "Motor racing series",
    ]
    for c in candidates:
        if c in df.columns:
            return c
    for c in df.columns:
        cl = c.lower()
        if c in meta:
            continue
        if any(x in cl for x in ("series", "championship", "name")):
            return c
    cols = [c for c in df.columns if c not in meta]
    return cols[0] if cols else None


def _pick_country_column(df: pd.DataFrame) -> str | None:
    for c in df.columns:
        cl = c.lower()
        if any(x in cl for x in ("region", "country", "nation", "location")):
            return c
    return None


def load_and_merge_wiki_championships(raw_dir: Path) -> pd.DataFrame:
    """Merge wiki_*.csv files into one championships DataFrame."""
    frames: list[pd.DataFrame] = []
    for path in sorted(raw_dir.glob("wiki_*.csv")):
        slug = path.stem.replace("wiki_", "")
        df = pd.read_csv(path, encoding="utf-8")
        if df.empty:
            continue
        name_col = _pick_name_column(df)
        if not name_col:
            continue
        country_col = _pick_country_column(df)
        name_raw = df[name_col]
        sub = pd.DataFrame(
            {
                "name": name_raw.map(lambda x: "" if pd.isna(x) else str(x).strip()),
                "country": df[country_col].map(normalize_country) if country_col else None,
                "wiki_url": df["wiki_url"] if "wiki_url" in df.columns else None,
                "source_url": df["source_page"] if "source_page" in df.columns else path.as_uri(),
                "source_slug": slug,
            }
        )
        sub = sub[sub["name"].str.len() > 0]
        sub = sub[~sub["name"].str.lower().isin(["nan", "none"])]
        sub = sub[~sub["name"].str.match(r"^\d{4}$", na=False)]
        sub = sub[~sub["name"].isin(["*", "†", "‡", "–", "—"])]
        sub["category"] = [infer_category(n, s) for n, s in zip(sub["name"], sub["source_slug"])]
        sub["type"] = sub["source_slug"].str.replace("_", " ")
        sub["level"] = None
        sub["website"] = None
        frames.append(sub)
    if not frames:
        return pd.DataFrame(
            columns=[
                "name",
                "type",
                "category",
                "level",
                "country",
                "website",
                "source_url",
                "wiki_url",
            ]
        )
    out = pd.concat(frames, ignore_index=True)
    out = out[out["name"].str.len() > 0]
    out = out[~out["name"].str.lower().isin(["nan", "none"])]
    out = out.drop_duplicates(subset=["name", "wiki_url"], keep="first")
    # Ligne d’ancrage pour le scraper équipes pilote (jointure sur wiki_url)
    anchor = pd.DataFrame(
        [
            {
                "name": "Super GT",
                "type": "super_gt",
                "category": "GT",
                "level": None,
                "country": "Japan",
                "website": None,
                "source_url": "https://en.wikipedia.org/wiki/Super_GT",
                "wiki_url": "https://en.wikipedia.org/wiki/Super_GT",
            }
        ]
    )
    out = pd.concat([out, anchor], ignore_index=True)
    out = out.drop_duplicates(subset=["wiki_url"], keep="first")
    return out[
        [
            "name",
            "type",
            "category",
            "level",
            "country",
            "website",
            "source_url",
            "wiki_url",
        ]
    ]


_km_re = re.compile(r"([\d.]+)\s*km", re.I)


def _parse_length_km(text: str | float | None) -> float | None:
    if text is None or (isinstance(text, float) and pd.isna(text)):
        return None
    s = str(text)
    m = _km_re.search(s)
    if m:
        try:
            return float(m.group(1))
        except ValueError:
            return None
    try:
        return float(s.replace(",", "."))
    except ValueError:
        return None


def _pick_circuit_columns(df: pd.DataFrame) -> tuple[str | None, str | None, str | None]:
    meta = {"source_page", "table_index", "row_index", "wiki_url"}
    name_c = country_c = city_c = None
    for c in df.columns:
        if c in meta:
            continue
        cl = c.lower()
        if name_c is None and any(x in cl for x in ("circuit", "track", "venue", "course", "track name")):
            name_c = c
        if country_c is None and any(x in cl for x in ("country", "nation")):
            country_c = c
        if city_c is None and any(x in cl for x in ("city", "location", "place")):
            city_c = c
    if name_c is None:
        rest = [c for c in df.columns if c not in meta]
        generic = [c for c in rest if str(c).startswith("col_")]
        if generic:
            lengths = {c: df[c].astype(str).str.len().mean() for c in generic}
            name_c = max(lengths, key=lengths.get)
        elif rest:
            name_c = rest[-1]
    return name_c, country_c, city_c


def load_circuits_raw(raw_dir: Path) -> pd.DataFrame:
    frames: list[pd.DataFrame] = []
    for path in sorted(raw_dir.glob("circuits_*.csv")):
        df = pd.read_csv(path, encoding="utf-8")
        if df.empty:
            continue
        nc, cc, cityc = _pick_circuit_columns(df)
        if not nc:
            continue
        length_col = None
        for c in df.columns:
            if any(x in c.lower() for x in ("length", "km", "distance")):
                length_col = c
                break
        row = pd.DataFrame(
            {
                "name": df[nc].astype(str).str.strip(),
                "country": df[cc].map(normalize_country) if cc else None,
                "city": df[cityc].astype(str).str.strip() if cityc else None,
                "length_km": df[length_col].map(_parse_length_km) if length_col else None,
                "latitude": None,
                "longitude": None,
                "source_url": df["source_page"] if "source_page" in df.columns else str(path),
            }
        )
        row = row[row["name"].str.len() > 0]
        frames.append(row)
    if not frames:
        return pd.DataFrame(
            columns=["name", "country", "city", "length_km", "latitude", "longitude", "source_url"]
        )
    out = pd.concat(frames, ignore_index=True)
    out = out.drop_duplicates(subset=["name", "country"], keep="first")
    return out


def load_teams_raw(raw_dir: Path) -> pd.DataFrame:
    frames: list[pd.DataFrame] = []
    for path in sorted(raw_dir.glob("teams_*.csv")):
        df = pd.read_csv(path, encoding="utf-8")
        if df.empty or "name" not in df.columns:
            continue
        frames.append(df)
    if not frames:
        return pd.DataFrame(columns=["name", "country", "website", "championship_wiki_url"])
    out = pd.concat(frames, ignore_index=True)
    out["country"] = out["country"].map(normalize_country) if "country" in out.columns else None
    if "championship_wiki_url" not in out.columns:
        out["championship_wiki_url"] = None
    if "website" not in out.columns:
        out["website"] = None
    return out[["name", "country", "website", "championship_wiki_url"]].drop_duplicates()
