"""Deterministic synthetic retail sales generator.

Everything here is made up: product names, retailers, regions and numbers.
It exists so the report builder can be demonstrated without any real client data.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

RETAILERS = ["Northfield Stores", "Harbour Market", "Greenleaf Grocers", "QuickBasket"]
REGIONS = ["North", "South", "East", "West"]
CATEGORIES = {
    "Crunchy Snacks": ["Crisp", "Puff", "Pretzel", "Cracker", "Popcorn", "Nut Mix"],
    "Soft Drinks": ["Cola", "Lemon Fizz", "Ginger Zing", "Berry Splash", "Tonic", "Iced Tea"],
    "Chilled Dairy": ["Yoghurt", "Kefir", "Skyr", "Custard", "Cream Cheese", "Dessert Pot"],
    "Breakfast": ["Granola", "Porridge Oats", "Muesli", "Corn Flakes", "Protein Bar", "Pancake Mix"],
    "Home Care": ["Dish Liquid", "Laundry Gel", "Surface Spray", "Bin Bags", "Sponges", "Floor Wash"],
    "Pet Care": ["Dog Chews", "Cat Pouch", "Puppy Biscuit", "Cat Litter", "Bird Seed", "Fish Flakes"],
}
START = pd.Timestamp("2023-01-02")  # a Monday
N_WEEKS = 104


def product_catalogue() -> pd.DataFrame:
    rows = []
    for cat, kinds in CATEGORIES.items():
        for i, kind in enumerate(kinds):
            rows.append({"product": f"{cat.split()[0]} {kind}", "category": cat, "base_price": 1.2 + 0.35 * i + 0.1 * len(cat) % 1})
    return pd.DataFrame(rows)


def generate(seed: int = 42) -> pd.DataFrame:
    """Return a weekly sales table: one row per product x retailer x region x week.

    Columns: week_start, product, category, retailer, region, units, sales, promo, distribution_pct.
    Deliberate imperfections: some products are not ranged at some retailers, some
    weeks are missing, so downstream logic has to cope with gaps.
    """
    rng = np.random.default_rng(seed)
    weeks = pd.date_range(START, periods=N_WEEKS, freq="W-MON")
    cat = product_catalogue()
    rows = []
    for _, p in cat.iterrows():
        trend = rng.normal(0.0, 0.006)  # weekly drift: some products grow, some fade
        base = rng.uniform(40, 220)
        season_phase = rng.uniform(0, 2 * np.pi)
        for retailer in RETAILERS:
            if rng.random() < 0.12:
                continue  # not ranged at this retailer
            r_scale = rng.uniform(0.6, 1.6)
            for region in REGIONS:
                reg_scale = rng.uniform(0.7, 1.3)
                promo_weeks = set(rng.choice(N_WEEKS, size=rng.integers(8, 16), replace=False).tolist())
                missing = set(rng.choice(N_WEEKS, size=rng.integers(0, 5), replace=False).tolist())
                for w, wk in enumerate(weeks):
                    if w in missing:
                        continue
                    seasonal = 1 + 0.18 * np.sin(2 * np.pi * w / 52 + season_phase)
                    promo = w in promo_weeks
                    uplift = rng.uniform(1.3, 1.9) if promo else 1.0
                    mu = base * r_scale * reg_scale * seasonal * np.exp(trend * w) * uplift
                    units = max(int(rng.poisson(mu)), 0)
                    price = p.base_price * (0.85 if promo else 1.0)
                    rows.append((wk, p["product"], p["category"], retailer, region, units,
                                 round(units * price, 2), promo,
                                 round(float(np.clip(rng.normal(82, 6), 40, 100)), 1)))
    return pd.DataFrame(rows, columns=["week_start", "product", "category", "retailer", "region",
                                       "units", "sales", "promo", "distribution_pct"])
