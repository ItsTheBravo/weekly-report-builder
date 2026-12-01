import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

import pandas as pd

from wrb.data import generate
from wrb.deck import build_deck
from wrb.metrics import apply_filters, like_for_like, tier, tiered


def test_generator_is_deterministic():
    pd.testing.assert_frame_equal(generate(1), generate(1))


def test_generator_has_gaps_and_36_products():
    df = generate()
    assert df["product"].nunique() == 36
    full = df["week_start"].nunique() * df.groupby(["product", "retailer", "region"]).ngroups
    assert len(df) < full  # deliberate missing weeks / unranged items


def test_tier_boundaries():
    assert tier(5.1) == "Growing" and tier(-5.1) == "Declining" and tier(5.0) == "Stable"


def test_like_for_like_ignores_weeks_missing_in_either_year():
    weeks = pd.date_range("2023-01-02", periods=104, freq="W-MON")
    df = pd.DataFrame({"week_start": weeks, "product": "A", "category": "C", "retailer": "R",
                       "region": "N", "units": 10, "sales": 100.0, "promo": False, "distribution_pct": 80.0})
    df.loc[df["week_start"] == weeks[60], ["units", "sales"]] = [20, 200.0]  # current-year week...
    df = df[df["week_start"] != weeks[8]]  # ...whose prior-year partner (week 8) is missing
    g = like_for_like(df)
    assert g.loc[0, "growth_pct"] == 0.0  # the unmatched week is excluded, not counted as growth


def test_filters_and_tiers():
    df = generate()
    sub = apply_filters(df, retailers=["QuickBasket"], regions=["East"])
    assert set(sub["retailer"]) == {"QuickBasket"} and set(sub["region"]) == {"East"}
    assert set(tiered(df)["tier"]) <= {"Growing", "Stable", "Declining"}


def test_deck_builds():
    sub = apply_filters(generate(), categories=["Soft Drinks"])
    data = build_deck(sub)
    assert data[:2] == b"PK" and len(data) > 10_000
