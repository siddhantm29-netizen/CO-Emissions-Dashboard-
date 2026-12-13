"""Shared helpers: data loading, palette, chart styling and the numbers behind the findings."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

DATA_FILE = Path(__file__).parent / "data" / "emissions.csv"

# Colour-blind-safe palette (Okabe-Ito). Blue and orange carry the main contrast, grey is for context.
BLUE = "#0072B2"
ORANGE = "#E69F00"
GREY = "#B8B8B8"
DARK = "#262626"
REGION_COLORS = {
    "Africa": "#E69F00",
    "Asia": "#0072B2",
    "Europe": "#56B4E9",
    "Latin America & Caribbean": "#009E73",
    "North America": "#D55E00",
    "Oceania": "#CC79A7",
}
FUELS = {"coal_co2": "Coal", "oil_co2": "Oil", "gas_co2": "Gas", "cement_co2": "Cement", "flaring_co2": "Flaring"}
FUEL_COLORS = {"Coal": "#4D4D4D", "Oil": "#E69F00", "Gas": "#0072B2", "Cement": "#A6A6A6", "Flaring": "#CC79A7"}
FIRST_YEAR, LAST_YEAR, GDP_LAST_YEAR = 1950, 2024, 2022


# ----------------------------------------------------------------------------- data
@st.cache_data
def load_data() -> pd.DataFrame:
    """Country rows plus one 'World' row per year. CO2 is in million tonnes, 2025 is dropped (partial)."""
    df = pd.read_csv(DATA_FILE)
    df = df[df["year"] <= LAST_YEAR].copy()
    df["gdp_per_capita"] = df["gdp"] / df["population"]
    return df


def get_world() -> pd.DataFrame:
    df = load_data()
    lo, hi = st.session_state.get("year_range", (FIRST_YEAR, LAST_YEAR))
    return df[(df["scope"] == "world") & df["year"].between(lo, hi)].copy()


def get_data() -> pd.DataFrame:
    """Country data after the sidebar filters (regions, year range) have been applied."""
    df = load_data()
    c = df[df["scope"] == "country"]
    regions = st.session_state.get("regions", sorted(c["region"].unique()))
    lo, hi = st.session_state.get("year_range", (FIRST_YEAR, LAST_YEAR))
    if not regions:
        st.warning("No region is selected. Pick at least one in the sidebar.")
        st.stop()
    return c[c["region"].isin(regions) & c["year"].between(lo, hi)].copy()


def focus_country(df: pd.DataFrame) -> str | None:
    """Country chosen in the sidebar, if it is part of the current view."""
    c = st.session_state.get("focus_country", "(none)")
    return c if c != "(none)" and c in set(df["country"]) else None


def pick_year(years, label: str = "Year", key: str | None = None) -> int:
    years = sorted(int(y) for y in years)
    if not years:
        st.info("No data for this combination of filters.")
        st.stop()
    if len(years) == 1:
        st.caption(f"{label}: {years[0]} (the only year available in this range)")
        return years[0]
    return st.select_slider(label, options=years, value=years[-1], key=key)


# ----------------------------------------------------------------------------- styling
def inject_css() -> None:
    st.markdown(
        """
        <style>
        .block-container {padding-top: 2.2rem; max-width: 1250px;}
        h1 {font-weight: 700; letter-spacing: -0.5px;}
        div[data-testid="stMetric"] {
            background: #F3F6F9; border-left: 4px solid #0072B2;
            padding: 0.7rem 1rem; border-radius: 6px;
        }
        div[data-testid="stMetricValue"] {font-size: 1.7rem;}
        .finding {font-size: 1.02rem; line-height: 1.5;}
        .small {color: #666; font-size: 0.85rem;}
        footer {visibility: hidden;}
        </style>
        """,
        unsafe_allow_html=True,
    )


def style(fig: go.Figure, title: str, subtitle: str | None = None, height: int = 430) -> go.Figure:
    """Insight-style title, white background, light grid, no clutter."""
    text = f"<b>{title}</b>" + (f"<br><sup style='color:#666'>{subtitle}</sup>" if subtitle else "")
    fig.update_layout(
        title=dict(text=text, x=0, xanchor="left", font=dict(size=18, color=DARK)),
        template="plotly_white",
        height=height,
        font=dict(family="Inter, Arial, sans-serif", size=13, color=DARK),
        margin=dict(l=10, r=10, t=90 if subtitle else 60, b=10),
        legend=dict(orientation="h", y=-0.15, x=0),
        hoverlabel=dict(bgcolor="white"),
    )
    fig.update_xaxes(showgrid=False, linecolor="#999")
    fig.update_yaxes(gridcolor="#ECECEC", zeroline=False)
    return fig


def end_labels(fig: go.Figure, data: pd.DataFrame, x: str, y: str, group: str, colors: dict) -> None:
    """Label each line at its right end instead of using a legend."""
    last = data[data[x] == data[x].max()]
    for _, r in last.iterrows():
        fig.add_annotation(
            x=r[x], y=r[y], text=f"<b>{r[group]}</b>", showarrow=False, xanchor="left", xshift=6,
            font=dict(color=colors.get(r[group], DARK), size=12),
        )
    span = max(data[x].max() - data[x].min(), 1)
    fig.update_xaxes(range=[data[x].min(), data[x].max() + span * 0.28])
    fig.update_layout(showlegend=False, margin=dict(r=10))


def gt(mt: float) -> str:
    """Million tonnes -> '37.8 Gt' / '420 Mt'."""
    return f"{mt / 1000:.1f} Gt" if abs(mt) >= 1000 else f"{mt:,.0f} Mt"


# ----------------------------------------------------------------------------- findings
def _slope(d: pd.DataFrame, x: str, y: str) -> tuple[float, float, float]:
    d = d[[x, y]].dropna()
    d = d[(d[x] > 0) & (d[y] > 0)]
    lx, ly = np.log10(d[x]), np.log10(d[y])
    slope, intercept = np.polyfit(lx, ly, 1)
    return slope, intercept, lx.corr(ly)


@st.cache_data
def compute_findings() -> dict:
    """Every number quoted on the Overview page is computed here from the data."""
    df = load_data()
    c = df[df["scope"] == "country"]
    w = df[df["scope"] == "world"].set_index("year")
    a, b, g = FIRST_YEAR, LAST_YEAR, GDP_LAST_YEAR
    f: dict = {"a": a, "b": b, "g": g, "world": w}

    # 1. Trends
    f["world_co2"] = (w.loc[a, "co2"], w.loc[2000, "co2"], w.loc[b, "co2"])
    f["pc_world"] = (w.loc[a, "co2_per_capita"], w.loc[b, "co2_per_capita"])
    f["temp"] = w["temperature_change_from_co2"].dropna()
    f["temp_year"] = int(f["temp"].index.max())
    chg = w["co2"].pct_change() * 100
    f["covid"] = (chg.loc[2020], w.loc[2020, "co2"] - w.loc[2019, "co2"])
    f["rebound"] = chg.loc[2021]
    f["fall_years"] = int((chg.loc[1960:] < 0).sum())
    fuel_b = w.loc[b, list(FUELS)] / w.loc[b, "co2"]
    f["fuel_share_b"] = fuel_b
    f["fuel_share_a"] = w.loc[a, list(FUELS)] / w.loc[a, "co2"]
    f["fossil_x"] = w.loc[b, "co2"] / w.loc[a, "co2"]

    # 2. Responsibility
    yb = c[c.year == b].sort_values("co2", ascending=False)
    f["top3"] = yb.head(3)[["country", "co2", "share_global_co2"]].values.tolist()
    f["top3_share"] = yb.head(3)["co2"].sum() / w.loc[b, "co2"] * 100
    f["top10_share"] = yb.head(10)["co2"].sum() / w.loc[b, "co2"] * 100
    cum = c[c.year == 2023].sort_values("cumulative_co2", ascending=False)
    f["cum_top"] = cum.head(3)[["country", "share_global_cumulative_co2"]].values.tolist()
    big = yb[yb["population"] > 5e6].sort_values("co2_per_capita", ascending=False)
    pc = yb.set_index("country")["co2_per_capita"]
    f["pc"] = {k: pc.get(k, np.nan) for k in ["United States", "China", "India"]}
    f["pc_top_big"] = big.head(1)[["country", "co2_per_capita"]].values[0].tolist()
    f["pc_us_india"] = pc.get("United States", np.nan) / pc.get("India", np.nan)

    # 3. Wealth vs emissions
    yg = c[c.year == g]
    s, _, r = _slope(yg.assign(gp=yg["gdp_per_capita"]), "gp", "co2_per_capita")
    f["elasticity"], f["r2"] = s, r**2
    y0 = 2007
    wide_g = c.pivot(index="country", columns="year", values="gdp")
    wide_c = c.pivot(index="country", columns="year", values="co2")
    wide_p = c.pivot(index="country", columns="year", values="population")
    ok = wide_g[y0].notna() & wide_g[g].notna() & wide_c[y0].notna() & wide_c[g].notna() & (wide_p[g] > 1e6)
    gg = (wide_g.loc[ok, g] / wide_g.loc[ok, y0] - 1) * 100
    cc = (wide_c.loc[ok, g] / wide_c.loc[ok, y0] - 1) * 100
    dec = (gg > 0) & (cc < 0)
    f["decoupled"] = (int(dec.sum()), int(ok.sum()), y0, g)
    f["decoupled_names"] = cc[dec].sort_values().head(4).index.tolist()
    both = c[c.year.isin([2000, g])].dropna(subset=["gdp", "co2"])
    inten = both.groupby("year").apply(lambda d: d["co2"].sum() * 1e9 / d["gdp"].sum(), include_groups=False)
    f["intensity"] = (inten[2000], inten[g])

    # 4. Fuels
    coal_b = yb[yb["population"] > 5e6].assign(coal_share=lambda d: d["coal_co2"] / d["co2"] * 100)
    coal_b = coal_b.sort_values("coal_share", ascending=False).dropna(subset=["coal_share"])
    f["coal_top"] = coal_b.head(3)[["country", "coal_share"]].values.tolist()
    china = yb[yb.country == "China"].iloc[0]
    f["china_coal_share"] = china["coal_co2"] / china["co2"] * 100
    f["gas_growth"] = w.loc[b, "gas_co2"] / w.loc[1990, "gas_co2"]
    f["coal_growth"] = w.loc[b, "coal_co2"] / w.loc[1990, "coal_co2"]
    f["energy_co2"] = (w.loc[2000, "co2_per_unit_energy"], w.loc[2023, "co2_per_unit_energy"]) if "co2_per_unit_energy" in w and w["co2_per_unit_energy"].notna().any() else (np.nan, np.nan)

    # 5. Map and movers
    y2 = 2000
    d = (wide_c[b] - wide_c[y2]).dropna()
    pct = ((wide_c[b] / wide_c[y2] - 1) * 100).replace([np.inf, -np.inf], np.nan).dropna()
    f["movers_years"] = (y2, b)
    f["n_fell"] = (int((d < 0).sum()), int(len(d)))
    f["biggest_cut"] = (d.idxmin(), d.min())
    f["biggest_rise"] = (d.idxmax(), d.max())
    f["china_share_of_rise"] = d["China"] / d[d > 0].sum() * 100
    reg = c.pivot_table(index="region", columns="year", values="co2", aggfunc="sum")
    inc = reg[b] - reg[2000]
    f["rise_by_region"] = (inc / inc[inc > 0].sum() * 100).sort_values(ascending=False)
    f["pc_low"] = int((yb["co2_per_capita"] < 2).sum()), int(yb["co2_per_capita"].notna().sum())
    f["pc_low_pop_share"] = yb.loc[yb["co2_per_capita"] < 2, "population"].sum() / yb["population"].sum() * 100
    return f
