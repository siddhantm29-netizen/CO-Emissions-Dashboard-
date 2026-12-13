import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

import utils as u

st.title("4 · Fuels and energy")
st.caption("What is burned matters as much as how much. Coal emits the most CO₂ per unit of energy.")

df = u.get_data()
allc = u.load_data()
focus = u.focus_country(df)

tab1, tab2, tab3 = st.tabs(["Fuel mix over time", "Top emitters compared", "Energy use vs CO₂"])

with tab1:
    options = ["World"] + sorted(df["region"].unique()) + sorted(df["country"].unique())
    default = options.index(focus) if focus else 0
    scope = st.selectbox("Show the fuel mix for", options, index=default)
    if scope == "World":
        sub = allc[allc.scope == "world"]
    elif scope in set(df["region"]):
        sub = df[df.region == scope].groupby("year", as_index=False)[list(u.FUELS)].sum(min_count=1)
    else:
        sub = df[df.country == scope]
    sub = sub[["year"] + list(u.FUELS)].dropna(subset=["coal_co2", "oil_co2", "gas_co2"], how="all")
    long = sub.melt("year", var_name="fuel", value_name="co2").dropna()
    long["fuel"] = long["fuel"].map(u.FUELS)
    mode = st.radio("Show", ["Share of emissions (%)", "Million tonnes"], horizontal=True)
    if long.empty:
        st.info("No fuel data for this selection.")
    else:
        fig = px.area(long, x="year", y="co2", color="fuel", color_discrete_map=u.FUEL_COLORS, category_orders={"fuel": list(u.FUELS.values())},
                      groupnorm="percent" if mode.startswith("Share") else None)
        fig.update_yaxes(title=mode)
        last_y = long.year.max()
        l = long[long.year == last_y].set_index("fuel")["co2"]
        top_fuel = l.idxmax()
        u.style(fig, f"{top_fuel} is the largest source of CO₂ for {scope} in {last_y} ({l[top_fuel] / l.sum() * 100:.0f}%)", "CO₂ from each fuel, stacked")
        st.plotly_chart(fig, width="stretch")

with tab2:
    ys = sorted(df["year"].unique())
    year = u.pick_year(ys, "Year", key="fuel_year")
    n = st.slider("Number of emitters", 6, 20, 12)
    d = df[df.year == year].nlargest(n, "co2")
    m = d.set_index("country")[list(u.FUELS)].div(d.set_index("country")["co2"], axis=0) * 100
    m.columns = [u.FUELS[c] for c in m.columns]
    m = m.sort_values("Coal")
    fig = px.imshow(m, color_continuous_scale="Blues", aspect="auto", text_auto=".0f", labels=dict(color="% of CO₂"))
    fig.update_xaxes(side="top")
    most = m["Coal"].idxmax()
    u.style(fig, f"Among the {n} largest emitters, {most} relies on coal most ({m.loc[most, 'Coal']:.0f}% of its CO₂)", f"Share of each country's CO₂ by fuel, {year}. Rows sorted by coal share.", height=max(380, 32 * n + 120))
    st.plotly_chart(fig, width="stretch")

with tab3:
    ys = sorted(df.dropna(subset=["energy_per_capita", "co2_per_capita"])["year"].unique())
    if not ys:
        st.info("No energy data in this range.")
    else:
        year = u.pick_year(ys, "Year", key="energy_year")
        d = df[(df.year == year)].dropna(subset=["energy_per_capita", "co2_per_capita"])
        d = d[(d.energy_per_capita > 0) & (d.co2_per_capita > 0)]
        fig = px.scatter(d, x="energy_per_capita", y="co2_per_capita", color="region", size="population", size_max=40, hover_name="country",
                         log_x=True, log_y=True, color_discrete_map=u.REGION_COLORS,
                         labels={"energy_per_capita": "Primary energy per person (kWh)", "co2_per_capita": "t CO₂ per person", "region": "Region"})
        if focus and focus in set(d.country):
            row = d[d.country == focus].iloc[0]
            fig.add_scatter(x=[row.energy_per_capita], y=[row.co2_per_capita], mode="markers+text", text=[focus], textposition="top center", marker=dict(size=26, color="rgba(0,0,0,0)", line=dict(color=u.DARK, width=3)), showlegend=False, hoverinfo="skip")
        _, _, r = u._slope(d, "energy_per_capita", "co2_per_capita")
        u.style(fig, f"Energy use per person and CO₂ per person move together (r² = {r ** 2:.2f}), with big differences at the same energy level",
                f"{year}. At the same energy use, countries that burn more coal sit higher. Log axes.", height=520)
        st.plotly_chart(fig, width="stretch")
        d = d.assign(kg_per_kwh=d["co2_per_unit_energy"] if "co2_per_unit_energy" in d else np.nan)
        big = d[d.population > 5e6].dropna(subset=["kg_per_kwh"])
        if len(big):
            c1, c2 = st.columns(2)
            c1.markdown("**Most CO₂ per unit of energy**")
            c1.dataframe(big.nlargest(5, "kg_per_kwh")[["country", "kg_per_kwh"]].rename(columns={"kg_per_kwh": "g CO₂ per kWh"}).round(0), hide_index=True, width="stretch")
            c2.markdown("**Least CO₂ per unit of energy**")
            c2.dataframe(big.nsmallest(5, "kg_per_kwh")[["country", "kg_per_kwh"]].rename(columns={"kg_per_kwh": "g CO₂ per kWh"}).round(0), hide_index=True, width="stretch")
            st.caption("Countries above 5 million people. OWID reports this as grams of CO₂ per kilowatt-hour of primary energy.")
