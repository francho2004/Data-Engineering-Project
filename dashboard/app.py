"""Book ratings dashboard (Part 5): key metrics of the data mart, read from the reporting schema.

    docker compose -f src/docker-compose.yml --profile dashboard up -d dashboard   ->  http://localhost:8501
"""

from __future__ import annotations

import os

import altair as alt
import pandas as pd
import psycopg
import streamlit as st

st.set_page_config(page_title="Book ratings dashboard", layout="wide")


def conninfo() -> str:
    env = os.environ
    return psycopg.conninfo.make_conninfo(
        host=env.get("PGHOST", "localhost"), port=env.get("PGPORT", "5432"),
        user=env.get("PGUSER", "de_user"), password=env.get("PGPASSWORD", "de_password"),
        dbname=env.get("PGDATABASE", "books_dw"),
    )


@st.cache_data(ttl=600, show_spinner=False)
def query(sql: str, params: tuple = ()) -> pd.DataFrame:
    with psycopg.connect(conninfo()) as conn, conn.cursor() as cur:
        cur.execute(sql, params)
        return pd.DataFrame(cur.fetchall(), columns=[d.name for d in cur.description])


def weighted_avg(df: pd.DataFrame, by: str) -> pd.DataFrame:
    """Average rating of groups of books, weighted by their number of ratings (exact, not a mean of means)."""
    g = df.assign(total=df["avg_rating"].astype(float) * df["n_ratings"]).groupby(by, dropna=False)
    out = g.agg(n_ratings=("n_ratings", "sum"), total=("total", "sum")).reset_index()
    out["avg_rating"] = (out["total"] / out["n_ratings"]).round(3)
    out[by] = out[by].fillna("Unknown")
    return out.drop(columns="total")


# ------------------------------------------------------------------ data
try:
    kpis = query("select * from reporting.rpt_kpis").iloc[0]
    monthly = query("select month, primary_genre, n_ratings, n_text_reviews, sum_rating from reporting.rpt_monthly_genre")
    books = query("select * from reporting.rpt_book_summary")
except psycopg.Error as exc:
    st.error(f"Cannot read the reporting schema. Run `dbt build` first (transform service). {exc}")
    st.stop()

monthly["month"] = pd.to_datetime(monthly["month"])
genres = sorted(monthly["primary_genre"].unique())

# ------------------------------------------------------------------ filters
st.sidebar.header("Filters")
chosen = st.sidebar.multiselect("Primary genre", genres, default=genres)
years = st.sidebar.slider("Years", 2007, 2017, (2007, 2017))
min_ratings = st.sidebar.slider("Minimum ratings per book (rankings)", 100, 20000, 1000, step=100)
st.sidebar.caption(f"Data from {kpis.first_date:%d %b %Y} to {kpis.last_date:%d %b %Y}. "
                   "The crawl ends in November 2017, so 2017 is incomplete.")

if not chosen:
    st.warning("Choose at least one genre.")
    st.stop()

m = monthly[monthly["primary_genre"].isin(chosen) & monthly["month"].dt.year.between(*years)]
b = books[books["primary_genre"].isin(chosen)]

# ------------------------------------------------------------------ header and KPIs
st.title("Book ratings on Goodreads")
st.caption("Young Adult subset of the UCSD Book Graph, enriched with Wikidata. Source: reporting schema of the data mart.")

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Star ratings", f"{m['n_ratings'].sum():,}", help="In the selected genres and years")
c2.metric("Text reviews", f"{m['n_text_reviews'].sum():,}")
c3.metric("Average rating", f"{m['sum_rating'].sum() / max(m['n_ratings'].sum(), 1):.2f} ★")
c4.metric("Books rated", f"{len(b):,}")
c5.metric("Users (whole mart)", f"{int(kpis.n_users):,}")

trend, top, origin, quality = st.tabs(["Trend", "Top books", "Genres and origin", "Data quality"])

# ------------------------------------------------------------------ trend
with trend:
    t = m.groupby("month", as_index=False)[["n_ratings", "sum_rating"]].sum().sort_values("month")
    t["moving_avg_12m"] = t["n_ratings"].rolling(12, min_periods=1).mean().round()
    t["avg_rating"] = (t["sum_rating"] / t["n_ratings"]).round(3)
    base = alt.Chart(t).encode(x=alt.X("month:T", title=None))
    bars = base.mark_bar(opacity=0.35).encode(
        y=alt.Y("n_ratings:Q", title="Star ratings per month"),
        tooltip=[alt.Tooltip("month:T", format="%b %Y"), alt.Tooltip("n_ratings:Q", format=",")])
    line = base.mark_line(strokeWidth=2.5).encode(y="moving_avg_12m:Q")
    st.subheader("Ratings per month, with 12-month moving average")
    st.altair_chart((bars + line).properties(height=340), use_container_width=True)

    st.subheader("Average rating per month")
    st.altair_chart(alt.Chart(t).mark_line().encode(
        x=alt.X("month:T", title=None),
        y=alt.Y("avg_rating:Q", title="Average rating", scale=alt.Scale(zero=False)),
        tooltip=[alt.Tooltip("month:T", format="%b %Y"), "avg_rating:Q"]).properties(height=240),
        use_container_width=True)

# ------------------------------------------------------------------ top books
with top:
    st.subheader("Best books by weighted rating")
    st.caption("Weighted rating = Bayesian average that pulls books with few ratings towards the global mean, "
               "so a handful of 5-star ratings cannot top the list.")
    ranked = (b[b["n_ratings"] >= min_ratings]
              .sort_values("weighted_rating", ascending=False)
              .head(50)[["title", "author_name", "primary_genre", "n_ratings", "avg_rating",
                         "weighted_rating", "pct_five_star", "n_text_reviews"]])
    st.dataframe(ranked, hide_index=True, use_container_width=True, column_config={
        "title": "Title", "author_name": "Author", "primary_genre": "Genre",
        "n_ratings": st.column_config.NumberColumn("Ratings", format="%d"),
        "avg_rating": st.column_config.NumberColumn("Average", format="%.2f"),
        "weighted_rating": st.column_config.NumberColumn("Weighted", format="%.3f"),
        "pct_five_star": st.column_config.NumberColumn("5 stars", format="%.1f %%"),
        "n_text_reviews": st.column_config.NumberColumn("Reviews", format="%d")})

    st.subheader("Most rated books")
    most = b.sort_values("n_ratings", ascending=False).head(15)
    st.altair_chart(alt.Chart(most).mark_bar().encode(
        x=alt.X("n_ratings:Q", title="Star ratings"),
        y=alt.Y("title:N", sort="-x", title=None),
        color=alt.Color("avg_rating:Q", title="Average", scale=alt.Scale(scheme="blues")),
        tooltip=["title", "author_name", alt.Tooltip("n_ratings:Q", format=","), "avg_rating"]
    ).properties(height=420), use_container_width=True)

# ------------------------------------------------------------------ genres and origin
with origin:
    left, right = st.columns(2)
    with left:
        st.subheader("Average rating by genre")
        st.caption("Dot plot: the axis starts near the lowest value, so small differences are visible.")
        g = weighted_avg(b, "primary_genre").sort_values("avg_rating", ascending=False)
        st.altair_chart(alt.Chart(g).mark_circle(size=120, opacity=1).encode(
            x=alt.X("avg_rating:Q", title="Average rating", scale=alt.Scale(zero=False)),
            y=alt.Y("primary_genre:N", sort="-x", title=None),
            tooltip=["primary_genre", alt.Tooltip("n_ratings:Q", format=","), "avg_rating"]
        ).properties(height=340), use_container_width=True)
    with right:
        st.subheader("Average rating by author nationality")
        n = weighted_avg(b, "author_nationality")
        n = n[n["n_ratings"] >= 10000].sort_values("avg_rating", ascending=False)
        st.altair_chart(alt.Chart(n).mark_circle(size=120, opacity=1).encode(
            x=alt.X("avg_rating:Q", title="Average rating", scale=alt.Scale(zero=False)),
            y=alt.Y("author_nationality:N", sort="-x", title=None),
            color=alt.condition(alt.datum.author_nationality == "Unknown", alt.value("#bbbbbb"), alt.value("#2a6fdb")),
            tooltip=["author_nationality", alt.Tooltip("n_ratings:Q", format=","), "avg_rating"]
        ).properties(height=340), use_container_width=True)
        st.caption("Nationalities with at least 10,000 ratings.")
    st.info(f"Wikidata coverage of the whole mart: {kpis.pct_with_nationality}% of the ratings have an author "
            f"nationality and {kpis.pct_with_country}% a publisher country. Grey = not found in Wikidata.")

# ------------------------------------------------------------------ data quality
with quality:
    st.subheader("Rows that failed each data quality test")
    st.caption("From the schema `quality`, written by the last `dbt test` run (Part 3). "
               "Tests with no failing rows are not listed.")
    tables = query("select table_name from information_schema.tables where table_schema = 'quality' order by 1")
    if tables.empty:
        st.write("No stored test failures. Run the quality service first.")
    else:
        union = " union all ".join(
            f"select '{name}' as test, count(*) as failing_rows from quality.\"{name}\""
            for name in tables["table_name"])
        failures = query(f"select * from ({union}) as t where failing_rows > 0 order by failing_rows desc")
        if failures.empty:
            st.success("Every test passed with no failing rows.")
        else:
            st.dataframe(failures, hide_index=True, use_container_width=True)
