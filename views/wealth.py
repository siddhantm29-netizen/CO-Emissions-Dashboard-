import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

import utils as u

st.title("3 · Wealth and emissions")
st.caption("Richer countries emit more per person. This page shows how tight that link is and where it breaks.")

df = u.get_data()
df = df[df.year <= u.GDP_LAST_YEAR]
if df.empty or df["gdp"].notna().sum() == 0:
    st.info(f"GDP data is available from {u.FIRST_YEAR} to {u.GDP_LAST_YEAR}. Widen the year range in the sidebar.")
    st.stop()
focus = u.focus_country(df)

tab1, tab2, tab3 = st.tabs(["Income vs emissions", "Carbon intensity of GDP", "Growing without more CO₂?"])

with tab1:
    year = u.pick_year(df.dropna(subset=["gdp_per_capita", "co2_per_capita"])["year"].unique(), "Year", key="wealth_year")
    d = df[(df.year == year)].dropna(subset=["gdp_per_capita", "co2_per_capita"])
    d = d[(d.gdp_per_capita > 0) & (d.co2_per_capita > 0)]
    slope, icpt, r = u._slope(d, "gdp_per_capita", "co2_per_capita")
    fig = px.scatter(d, x="gdp_per_capita", y="co2_per_capita", size="population", color="region", hover_name="country",
                     log_x=True, log_y=True, size_max=45, color_discrete_map=u.REGION_COLORS,
                     labels={"gdp_per_capita": "GDP per person (international $)", "co2_per_capita": "t CO₂ per person", "region": "Region"})
    xs = np.array([d.gdp_per_capita.min(), d.gdp_per_capita.max()])
    fig.add_scatter(x=xs, y=10 ** (icpt + slope * np.log10(xs)), mode="lines", line=dict(color="#555", dash="dot"), name="Trend", hoverinfo="skip")
    if focus and focus in set(d.country):
        row = d[d.country == focus].iloc[0]
        fig.add_scatter(x=[row.gdp_per_capita], y=[row.co2_per_capita], mode="markers+text", text=[focus], textposition="top center",
                        marker=dict(size=26, color="rgba(0,0,0,0)", line=dict(color=u.DARK, width=3)), showlegend=False, hoverinfo="skip")
    u.style(fig, f"In {year}, income explains {r ** 2 * 100:.0f}% of the gap in CO₂ per person",
            f"Each dot is a country, sized by population. Both axes are logarithmic. A 1% rise in income goes with about {slope:.1f}% more CO₂ per person.", height=520)
    st.plotly_chart(fig, width="stretch")
    d = d.assign(expected=10 ** (icpt + slope * np.log10(d.gdp_per_capita)))
    d["ratio"] = d["co2_per_capita"] / d["expected"]
    big = d[d.population > 5e6]
    c1, c2 = st.columns(2)
    c1.markdown("**Emit more than their income predicts**")
    c1.dataframe(big.nlargest(5, "ratio")[["country", "co2_per_capita", "ratio"]].rename(columns={"co2_per_capita": "t per person", "ratio": "× expected"}).round(2), hide_index=True, width="stretch")
    c2.markdown("**Emit less than their income predicts**")
    c2.dataframe(big.nsmallest(5, "ratio")[["country", "co2_per_capita", "ratio"]].rename(columns={"co2_per_capita": "t per person", "ratio": "× expected"}).round(2), hide_index=True, width="stretch")
    st.caption("Countries above 5 million people only. Expected value comes from the trend line fitted to that year.")

with tab2:
    ok = df.dropna(subset=["gdp", "co2"])
    inten = ok.groupby(["region", "year"]).apply(lambda g: g["co2"].sum() * 1e9 / g["gdp"].sum(), include_groups=False).rename("kg").reset_index()
    if inten["year"].nunique() > 1:
        fig = px.line(inten, x="year", y="kg", color="region", color_discrete_map=u.REGION_COLORS)
        fig.update_traces(line_width=3)
        u.end_labels(fig, inten, "year", "kg", "region", u.REGION_COLORS)
        fig.update_yaxes(title="kg CO₂ per $ of GDP", rangemode="tozero")
        first, last = inten.year.min(), inten.year.max()
        ch = inten[inten.year == last].set_index("region")["kg"] / inten[inten.year == first].set_index("region")["kg"] - 1
        u.style(fig, f"Every region now emits less CO₂ per dollar of output than in {first}" if (ch < 0).all() else "Most regions emit less CO₂ per dollar of output over time",
                f"CO₂ divided by GDP (international $, constant prices). Change {first} to {last}: " + ", ".join(f"{k} {v * 100:+.0f}%" for k, v in ch.sort_values().items()))
        st.plotly_chart(fig, width="stretch")
    else:
        st.info("Select more than one year.")

with tab3:
    years = sorted(df.dropna(subset=["gdp", "co2"])["year"].unique())
    if len(years) < 2:
        st.info("Select a range of more than one year.")
    else:
        c1, c2 = st.columns(2)
        ya = c1.selectbox("From", years, index=max(0, len(years) - 16 if len(years) > 16 else 0))
        yb = c2.selectbox("To", years, index=len(years) - 1)
        if yb <= ya:
            st.warning("Pick a 'To' year after the 'From' year.")
        else:
            w = df.pivot(index="country", columns="year", values=["gdp", "co2", "population"])
            t = pd.DataFrame({
                "gdp_chg": (w["gdp"][yb] / w["gdp"][ya] - 1) * 100,
                "co2_chg": (w["co2"][yb] / w["co2"][ya] - 1) * 100,
                "pop": w["population"][yb],
            }).replace([np.inf, -np.inf], np.nan).dropna()
            t = t[t["pop"] > 1e6].reset_index()
            t["group"] = np.where((t.gdp_chg > 0) & (t.co2_chg < 0), "Economy grew, CO₂ fell", "Other")
            n_dec = (t.group != "Other").sum()
            fig = px.scatter(t, x="gdp_chg", y="co2_chg", color="group", size="pop", size_max=30, hover_name="country",
                             color_discrete_map={"Economy grew, CO₂ fell": u.BLUE, "Other": u.GREY},
                             labels={"gdp_chg": "GDP change (%)", "co2_chg": "CO₂ change (%)"}, category_orders={"group": ["Other", "Economy grew, CO₂ fell"]})
            fig.add_hline(y=0, line_color="#666", line_width=1)
            fig.add_vline(x=0, line_color="#666", line_width=1)
            if focus and focus in set(t.country):
                row = t[t.country == focus].iloc[0]
                fig.add_scatter(x=[row.gdp_chg], y=[row.co2_chg], mode="markers+text", text=[focus], textposition="top center", marker=dict(size=26, color="rgba(0,0,0,0)", line=dict(color=u.ORANGE, width=3)), showlegend=False, hoverinfo="skip")
            u.style(fig, f"{n_dec} of {len(t)} countries grew their economy while cutting CO₂ between {ya} and {yb}",
                    "Countries with more than 1 million people. Blue dots are below the zero line and right of zero.", height=520)
            st.plotly_chart(fig, width="stretch")
