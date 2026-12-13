import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

import utils as u

st.title("1 · Global emissions trend")
st.caption("How much CO₂ the world emits, where it comes from, and how that adds to warming.")

df = u.get_data()
world = u.get_world()
y0, y1 = int(world["year"].min()), int(world["year"].max())

latest, first = world[world.year == y1].iloc[0], world[world.year == y0].iloc[0]
k = st.columns(4)
k[0].metric(f"World CO₂, {y1}", u.gt(latest["co2"]), f"{(latest['co2'] / first['co2'] - 1) * 100:+.0f}% vs {y0}" if y1 > y0 else None, delta_color="off")
k[1].metric("Per person", f"{latest['co2_per_capita']:.2f} t", f"{latest['co2_per_capita'] - first['co2_per_capita']:+.2f} t vs {y0}" if y1 > y0 else None, delta_color="off")
temp = world.dropna(subset=["temperature_change_from_co2"])
k[2].metric("Warming caused by CO₂", f"+{temp.iloc[-1]['temperature_change_from_co2']:.2f} °C" if len(temp) else "n/a", f"as of {int(temp.iloc[-1]['year'])}" if len(temp) else None, delta_color="off")
k[3].metric("Coal share of CO₂", f"{latest['coal_co2'] / latest['co2'] * 100:.0f}%", f"{(latest['coal_co2'] / latest['co2'] - first['coal_co2'] / first['co2']) * 100:+.0f} pts vs {y0}" if y1 > y0 else None, delta_color="off")

tab1, tab2, tab3, tab4 = st.tabs(["By region", "By fuel", "Year-on-year change", "Warming"])

with tab1:
    reg = df.groupby(["region", "year"], as_index=False)["co2"].sum()
    if reg["year"].nunique() > 1:
        last = reg[reg.year == y1].set_index("region")["co2"]
        first_r = reg[reg.year == y0].set_index("region")["co2"]
        biggest = (last - first_r).idxmax()
        fig = px.line(reg, x="year", y="co2", color="region", color_discrete_map=u.REGION_COLORS)
        fig.update_traces(line_width=3)
        for tr in fig.data:
            if tr.name != biggest:
                tr.update(opacity=0.55)
        u.end_labels(fig, reg, "year", "co2", "region", u.REGION_COLORS)
        fig.update_yaxes(title="Million tonnes CO₂", rangemode="tozero")
        u.style(fig, f"{biggest} added the most CO₂ between {y0} and {y1}",
                "Annual CO₂ by region (sum of the selected countries)")
        st.plotly_chart(fig, width="stretch")
    else:
        st.info("Select a range of more than one year to see a trend.")

with tab2:
    src = world.melt(id_vars="year", value_vars=list(u.FUELS), var_name="fuel", value_name="mt")
    src["fuel"] = src["fuel"].map(u.FUELS)
    src = src.dropna()
    fig = px.area(src, x="year", y="mt", color="fuel", color_discrete_map=u.FUEL_COLORS, category_orders={"fuel": list(u.FUELS.values())})
    fig.update_yaxes(title="Million tonnes CO₂")
    share = latest[list(u.FUELS)] / latest["co2"]
    u.style(fig, f"Coal, oil and gas together make up {share[['coal_co2', 'oil_co2', 'gas_co2']].sum() * 100:.0f}% of CO₂ in {y1}",
            "World CO₂ by source, stacked (World total, not affected by the region filter)")
    st.plotly_chart(fig, width="stretch")

with tab3:
    w = world.sort_values("year").copy()
    w["chg"] = w["co2"].pct_change() * 100
    w = w.dropna(subset=["chg"])
    if len(w):
        w["color"] = [u.ORANGE if v < 0 else u.GREY for v in w["chg"]]
        fig = go.Figure(go.Bar(x=w["year"], y=w["chg"], marker_color=w["color"], hovertemplate="%{x}: %{y:+.1f}%<extra></extra>"))
        falls = w[w.chg < 0]
        fig.update_yaxes(title="Change from previous year (%)")
        u.style(fig, f"Emissions fell in only {len(falls)} of {len(w)} years", "Orange bars are years when world CO₂ went down. Large drops: " + ", ".join(f"{int(r.year)} ({r.chg:.1f}%)" for r in falls.nsmallest(3, "chg").itertuples()))
        st.plotly_chart(fig, width="stretch")
    else:
        st.info("Select a range of more than one year.")

with tab4:
    if len(temp):
        fig = px.area(temp, x="year", y="temperature_change_from_co2")
        fig.update_traces(line_color=u.ORANGE, fillcolor="rgba(230,159,0,0.25)")
        fig.update_yaxes(title="°C above pre-industrial", rangemode="tozero")
        t = temp.set_index("year")["temperature_change_from_co2"]
        u.style(fig, f"CO₂ has added about {t.iloc[-1]:.1f} °C, and the rate keeps rising", "Estimated global mean temperature change caused by CO₂ alone (OWID, from cumulative emissions)")
        st.plotly_chart(fig, width="stretch")
    else:
        st.info("No temperature data for this range.")

with st.expander("How to read this page"):
    st.write("Emissions here are CO₂ from burning fossil fuels and making cement, in million tonnes (Mt). 1,000 Mt is one gigatonne (Gt). Land-use emissions and other greenhouse gases are not included. The regional chart respects the sidebar filters. The fuel and warming charts always show the world.")
