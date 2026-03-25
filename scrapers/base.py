"""Shared HTTP + Wikipedia table parsing."""

from __future__ import annotations

import re
import time
from typing import Any

import requests
from bs4 import BeautifulSoup

__version__ = "0.1.1"

USER_AGENT = (
    "motorsport-data-pipeline/0.1.1 (+https://github.com; educational data pipeline)"
)


def fetch_html(url: str, delay_s: float = 0.8, timeout: int = 45) -> str:
    time.sleep(delay_s)
    resp = requests.get(
        url,
        headers={"User-Agent": USER_AGENT, "Accept-Language": "en"},
        timeout=timeout,
    )
    resp.raise_for_status()
    return resp.text


_ref_brackets = re.compile(r"\[\d+\]")


def clean_cell_text(text: str) -> str:
    t = text.replace("\xa0", " ").strip()
    t = _ref_brackets.sub("", t).strip()
    return t


def _header_cells(tr) -> list[str]:
    cells = tr.find_all(["th", "td"])
    out: list[str] = []
    for i, c in enumerate(cells):
        t = clean_cell_text(c.get_text(" ", strip=True))
        if not t:
            t = f"column_{i}"
        out.append(t)
    return out


def _row_cells(tr) -> list[str]:
    cells = tr.find_all(["td", "th"])
    return [clean_cell_text(c.get_text(" ", strip=True)) for c in cells]


def _first_link_href(td) -> str | None:
    if td is None:
        return None
    a = td.find("a", href=True)
    if not a:
        return None
    href = a["href"]
    if href.startswith("/wiki/"):
        return "https://en.wikipedia.org" + href.split("#")[0]
    if href.startswith("http"):
        return href.split("#")[0]
    return None


def parse_wikitables_to_records(html: str, page_url: str) -> list[dict[str, Any]]:
    """Parse all wikitable tables; each row is a dict with headers + metadata."""
    soup = BeautifulSoup(html, "lxml")
    tables = soup.find_all("table", class_=lambda c: c and "wikitable" in c.split())
    rows_out: list[dict[str, Any]] = []
    for ti, table in enumerate(tables):
        all_rows = table.find_all("tr")
        if not all_rows:
            continue
        header_row_idx = None
        headers: list[str] = []
        for ri, tr in enumerate(all_rows):
            if tr.find("th"):
                header_row_idx = ri
                headers = _header_cells(tr)
                break
        if header_row_idx is None:
            headers = [f"col_{j}" for j in range(len(_row_cells(all_rows[0])))]
            data_rows = all_rows
        else:
            data_rows = all_rows[header_row_idx + 1 :]
        for rj, tr in enumerate(data_rows):
            cells = _row_cells(tr)
            if not any(cells):
                continue
            row: dict[str, Any] = {
                "source_page": page_url,
                "table_index": ti,
                "row_index": rj,
            }
            for hi, h in enumerate(headers):
                key = h if h else f"col_{hi}"
                row[key] = cells[hi] if hi < len(cells) else ""
            if cells:
                row["wiki_url"] = _first_link_href(tr.find("td")) or _first_link_href(
                    tr.find("th")
                )
            rows_out.append(row)
    return rows_out
