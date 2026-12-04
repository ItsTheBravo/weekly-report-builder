"""How the app shows the product-trend table: the same headers as before, with readable numbers."""
from __future__ import annotations

import pandas as pd

HEADERS = {"cur": "current", "prior": "prior year", "growth_pct": "growth %"}
FORMATS = {"current": "{:,.0f}", "prior year": "{:,.0f}", "weeks": "{:,.0f}", "growth %": "{:+.1f}%"}


def trend_table(t: pd.DataFrame):
    """The tiered table for display: thousands separators on sales and units, growth to one decimal place.

    A Styler only changes how the values look, so the columns still sort as numbers in the app.
    """
    return t.rename(columns=HEADERS).style.format(FORMATS)
