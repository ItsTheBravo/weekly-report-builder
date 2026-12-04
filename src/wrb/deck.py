"""Build a PowerPoint deck from the filtered data: title, KPI slide, then trend charts.

Grouping rule (documented, deliberate): products are ordered by like-for-like growth and
placed two trend charts per slide, grouped by tier so each slide reads as one story.
"""
from __future__ import annotations

import io

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.ticker import FuncFormatter
from pptx import Presentation
from pptx.util import Inches, Pt

from .metrics import headline_kpis, tiered, weekly_series

CHARTS_PER_SLIDE = 2


def _chart_png(df: pd.DataFrame, product: str, growth: float, measure: str) -> bytes:
    s = weekly_series(df, product, measure)
    fig, ax = plt.subplots(figsize=(5.6, 3.2), dpi=150)
    ax.plot(s["week_start"], s[measure], linewidth=1.6)
    ax.set_title(f"{product}  ({growth:+.1f}% like-for-like)", fontsize=10)
    ax.set_ylabel(measure.title())
    ax.yaxis.set_major_formatter(FuncFormatter(lambda value, _pos: f"{value:,.0f}"))
    ax.grid(alpha=0.25)
    fig.autofmt_xdate()
    fig.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png")
    plt.close(fig)
    return buf.getvalue()


def build_deck(df: pd.DataFrame, title: str = "Weekly Trend Report", measure: str = "sales") -> bytes:
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.33), Inches(7.5)

    s = prs.slides.add_slide(prs.slide_layouts[0])
    s.shapes.title.text = title
    s.placeholders[1].text = "Synthetic demo data. Not real sales."

    k = headline_kpis(df)
    s = prs.slides.add_slide(prs.slide_layouts[5])
    s.shapes.title.text = "Headline numbers (latest 52 weeks)"
    box = s.shapes.add_textbox(Inches(1), Inches(1.8), Inches(11), Inches(4)).text_frame
    lines = [f"Sales: {k['sales_52w']:,.0f}", f"Units: {k['units_52w']:,}",
             f"Like-for-like growth: {k['lfl_growth_pct']:+.1f}%",
             f"Promo share of sales: {k['promo_share_pct']:.1f}%", f"Products: {k['products']}"]
    for i, line in enumerate(lines):
        p = box.paragraphs[0] if i == 0 else box.add_paragraph()
        p.text = line
        p.font.size = Pt(26)

    t = tiered(df, measure)
    for tier_name in ["Growing", "Stable", "Declining"]:
        part = t[t["tier"] == tier_name]
        for i in range(0, len(part), CHARTS_PER_SLIDE):
            chunk = part.iloc[i:i + CHARTS_PER_SLIDE]
            slide = prs.slides.add_slide(prs.slide_layouts[5])
            slide.shapes.title.text = f"{tier_name} products"
            for j, (_, row) in enumerate(chunk.iterrows()):
                png = _chart_png(df, row["product"], row["growth_pct"], measure)
                slide.shapes.add_picture(io.BytesIO(png), Inches(0.6 + j * 6.2), Inches(1.8), width=Inches(6.0))
    out = io.BytesIO()
    prs.save(out)
    return out.getvalue()
