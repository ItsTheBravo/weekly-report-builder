"""Streamlit front end: filter the data, see trends, download the deck."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

import plotly.express as px
import streamlit as st

from wrb.data import generate
from wrb.deck import build_deck
from wrb.metrics import apply_filters, headline_kpis, tiered, weekly_series

st.set_page_config(page_title="Weekly Report Builder", layout="wide")
st.title("Weekly Report Builder")
st.caption("Demo on fully synthetic data (made-up products, retailers and numbers).")


@st.cache_data
def load():
    return generate()


df = load()
with st.sidebar:
    st.header("Filters")
    retailers = st.multiselect("Retailer", sorted(df["retailer"].unique()))
    regions = st.multiselect("Region", sorted(df["region"].unique()))
    categories = st.multiselect("Category", sorted(df["category"].unique()))
    pool = apply_filters(df, retailers, regions, categories)
    products = st.multiselect("Products (subset)", sorted(pool["product"].unique()))
    measure = st.radio("Measure", ["sales", "units"], horizontal=True)

view = apply_filters(df, retailers, regions, categories, products)
if view.empty:
    st.warning("No data for this selection.")
    st.stop()

k = headline_kpis(view)
c = st.columns(4)
c[0].metric("Sales (52w)", f"{k['sales_52w']:,.0f}")
c[1].metric("Like-for-like", f"{k['lfl_growth_pct']:+.1f}%")
c[2].metric("Promo share", f"{k['promo_share_pct']:.1f}%")
c[3].metric("Products", k["products"])

t = tiered(view, measure)
st.subheader("Product trends")
st.dataframe(t.rename(columns={"cur": "current", "prior": "prior year", "growth_pct": "growth %"}), use_container_width=True)
for name in t["product"].head(30):
    s = weekly_series(view, name, measure)
    st.plotly_chart(px.line(s, x="week_start", y=measure, title=name), use_container_width=True)

st.download_button("Build PowerPoint deck", build_deck(view, measure=measure), file_name="weekly_report.pptx",
                   mime="application/vnd.openxmlformats-officedocument.presentationml.presentation")
