"""Streamlit dashboard: explorer championnats, circuits, équipes."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

__version__ = "0.1.1"

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "database" / "motorsport.db"


@st.cache_data
def load_tables() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    if not DB_PATH.exists():
        return (
            pd.DataFrame(),
            pd.DataFrame(),
            pd.DataFrame(),
        )
    conn = sqlite3.connect(DB_PATH)
    try:
        ch = pd.read_sql("SELECT * FROM championships", conn)
        ci = pd.read_sql("SELECT * FROM circuits", conn)
        te = pd.read_sql(
            """
            SELECT teams.name, teams.country, teams.website,
                   championships.name AS championship_name, championships.category
            FROM teams
            LEFT JOIN championships ON teams.championship_id = championships.id
            """,
            conn,
        )
    finally:
        conn.close()
    return ch, ci, te


def main() -> None:
    st.set_page_config(page_title="Motorsport data", layout="wide")
    st.title("Motorsport data pipeline")
    st.caption(
        "Données issues du pipeline (SQLite). "
        "Sous Windows : `py -3 pipelines/build_dataset.py` — sous Linux/macOS : `python3 pipelines/build_dataset.py`."
    )

    ch, ci, te = load_tables()
    if ch.empty and ci.empty and te.empty:
        st.warning(f"Aucune donnée : exécutez le pipeline puis rechargez. Base attendue : `{DB_PATH}`")
        return

    with st.sidebar:
        st.caption(f"v{__version__}")
        st.header("Filtres")
        cats = sorted(ch["category"].dropna().unique().tolist()) if not ch.empty else []
        cat_pick = st.multiselect("Catégorie (championnats)", cats, default=cats[: min(3, len(cats))] if cats else [])
        country_pick = st.text_input("Pays (championnats, contient)", "")

    tab1, tab2, tab3 = st.tabs(["Championnats", "Circuits", "Équipes"])

    with tab1:
        dfc = ch.copy()
        if cat_pick:
            dfc = dfc[dfc["category"].isin(cat_pick)]
        if country_pick.strip():
            dfc = dfc[dfc["country"].astype(str).str.contains(country_pick, case=False, na=False)]
        st.subheader("Liste")
        st.dataframe(dfc, use_container_width=True)
        if not dfc.empty and dfc["category"].notna().any():
            fig = px.histogram(dfc, x="category", title="Championnats par catégorie (filtré)")
            st.plotly_chart(fig, use_container_width=True)

    with tab2:
        st.dataframe(ci, use_container_width=True)
        has_geo = not ci.empty and ci["latitude"].notna().any() and ci["longitude"].notna().any()
        if has_geo:
            figm = px.scatter_geo(
                ci.dropna(subset=["latitude", "longitude"]),
                lat="latitude",
                lon="longitude",
                hover_name="name",
                title="Circuits (lat/lon présents dans la base)",
            )
            st.plotly_chart(figm, use_container_width=True)
        else:
            st.info("Pas de latitude/longitude dans les données : carte désactivée. Les histogrammes par pays utilisent le champ pays si présent.")
        if not ci.empty and ci["country"].notna().any():
            cc = ci.groupby("country", dropna=False).size().reset_index(name="n")
            fig2 = px.bar(cc.sort_values("n", ascending=False).head(25), x="country", y="n", title="Top pays (circuits)")
            st.plotly_chart(fig2, use_container_width=True)

    with tab3:
        q = st.text_input("Recherche équipe (nom)", "")
        dft = te.copy()
        if q.strip():
            dft = dft[dft["name"].astype(str).str.contains(q, case=False, na=False)]
        st.dataframe(dft, use_container_width=True)


if __name__ == "__main__":
    main()
