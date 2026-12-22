"""Tableau de bord TV Drama (BigQuery en production, DuckDB en démo)."""
import os
from pathlib import Path

import plotly.express as px
import streamlit as st

SOURCE = os.getenv("DATA_SOURCE", "duckdb")
ROOT = Path(__file__).resolve().parents[1]

st.set_page_config(page_title="TV Drama Analytics", layout="wide")


@st.cache_data(ttl=3600)
def load():
    """Agrège dans l'entrepôt pour ne transférer que peu de lignes."""
    if SOURCE == "bigquery":
        prefix = f"`{os.environ['GCP_PROJECT_ID']}.tvdrama_analytics`."
    else:
        prefix = ""
    sql = f"""
        select extract(year from f.release_date) as year,
               f.secondary_genre as genre,
               s.title_type,
               count(*) as episodes,
               sum(f.average_rating) as rating_sum,
               count(f.average_rating) as rated
        from {prefix}fact_episodes f
        join {prefix}dim_series s on s.series_id = f.series_id
        group by 1, 2, 3
    """
    if SOURCE == "bigquery":
        from google.cloud import bigquery
        return bigquery.Client().query(sql).to_dataframe()
    import duckdb
    path = os.getenv("DUCKDB_PATH", str(ROOT / "data" / "local.duckdb"))
    with duckdb.connect(path, read_only=True) as con:
        return con.execute(sql).df()


st.title("📺 TV Drama : production et réception")
if SOURCE != "bigquery":
    st.warning("Mode démo : données FICTIVES, à ne pas interpréter.")

df = load()

first, last = int(df.year.min()), int(df.year.max())
years = st.sidebar.slider("Années", first, last, (first, last))
genres = st.sidebar.multiselect("Genre associé", sorted(df.genre.unique()))
types = st.sidebar.multiselect("Format", sorted(df.title_type.unique()))

df = df[df.year.between(*years)]
if genres:
    df = df[df.genre.isin(genres)]
if types:
    df = df[df.title_type.isin(types)]
if df.empty:
    st.info("Aucune donnée pour ces filtres.")
    st.stop()


def with_rating(keys):
    out = df.groupby(keys, as_index=False)[["episodes", "rating_sum", "rated"]].sum()
    out["note_moyenne"] = out.rating_sum / out.rated.where(out.rated > 0)
    return out


total, rated = df.episodes.sum(), df.rated.sum()
c1, c2, c3 = st.columns(3)
c1.metric("Épisodes", f"{int(total):,}".replace(",", " "))
c2.metric("Note moyenne", f"{df.rating_sum.sum() / rated:.2f}" if rated else "n/d")
c3.metric("Épisodes notés", f"{rated / total:.0%}")

by_year = with_rating("year")
st.plotly_chart(px.line(by_year, x="year", y="episodes", title="Épisodes par année"),
                width="stretch")

by_genre = with_rating("genre")
left, right = st.columns(2)
left.plotly_chart(px.bar(by_genre.sort_values("episodes"), x="episodes", y="genre",
                         orientation="h", title="Volume par genre associé"),
                  width="stretch")
right.plotly_chart(px.bar(by_genre.sort_values("note_moyenne"), x="note_moyenne", y="genre",
                          orientation="h", title="Note moyenne par genre associé"),
                   width="stretch")
