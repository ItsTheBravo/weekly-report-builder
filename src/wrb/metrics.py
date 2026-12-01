"""Report metrics: like-for-like growth, trend tiers, KPIs and filtering."""
from __future__ import annotations

import pandas as pd

KEYS = ["product", "retailer", "region"]


def apply_filters(df: pd.DataFrame, retailers=None, regions=None, categories=None, products=None) -> pd.DataFrame:
    out = df
    for col, vals in (("retailer", retailers), ("region", regions), ("category", categories), ("product", products)):
        if vals:
            out = out[out[col].isin(vals)]
    return out


def split_years(df: pd.DataFrame, weeks: int = 52):
    """Split into the latest `weeks` weeks (current) and the `weeks` before (prior)."""
    last = df["week_start"].max()
    cur_start = last - pd.Timedelta(weeks=weeks - 1)
    prior_start = cur_start - pd.Timedelta(weeks=weeks)
    cur = df[df["week_start"] >= cur_start].copy()
    prior = df[(df["week_start"] >= prior_start) & (df["week_start"] < cur_start)].copy()
    prior["aligned"] = prior["week_start"] + pd.Timedelta(weeks=weeks)
    cur["aligned"] = cur["week_start"]
    return cur, prior


def like_for_like(df: pd.DataFrame, measure: str = "sales", weeks: int = 52) -> pd.DataFrame:
    """Growth per product comparing only the weeks present in BOTH periods for the
    same product x retailer x region. A missing week in either year is dropped from both,
    so gaps in the data never masquerade as decline."""
    cur, prior = split_years(df, weeks)
    m = cur.merge(prior, on=KEYS + ["aligned"], suffixes=("_cur", "_prior"))
    g = m.groupby("product").agg(cur=(f"{measure}_cur", "sum"), prior=(f"{measure}_prior", "sum"),
                                 weeks=("aligned", "nunique")).reset_index()
    g["growth_pct"] = ((g["cur"] / g["prior"]) - 1) * 100
    return g.replace([float("inf")], pd.NA).dropna(subset=["growth_pct"])


def tier(growth_pct: float, threshold: float = 5.0) -> str:
    if growth_pct > threshold:
        return "Growing"
    if growth_pct < -threshold:
        return "Declining"
    return "Stable"


def tiered(df: pd.DataFrame, measure: str = "sales", threshold: float = 5.0) -> pd.DataFrame:
    g = like_for_like(df, measure)
    g["tier"] = g["growth_pct"].apply(lambda x: tier(x, threshold))
    return g.sort_values("growth_pct", ascending=False).reset_index(drop=True)


def headline_kpis(df: pd.DataFrame) -> dict:
    cur, _ = split_years(df)
    promo_share = cur.loc[cur["promo"], "sales"].sum() / cur["sales"].sum() if len(cur) else 0.0
    lfl = like_for_like(df)
    total_cur, total_prior = lfl["cur"].sum(), lfl["prior"].sum()
    return {
        "sales_52w": float(cur["sales"].sum()),
        "units_52w": int(cur["units"].sum()),
        "lfl_growth_pct": float((total_cur / total_prior - 1) * 100) if total_prior else float("nan"),
        "promo_share_pct": float(promo_share * 100),
        "products": int(cur["product"].nunique()),
    }


def weekly_series(df: pd.DataFrame, product: str, measure: str = "sales") -> pd.DataFrame:
    s = df[df["product"] == product].groupby("week_start", as_index=False)[measure].sum()
    return s.sort_values("week_start")
