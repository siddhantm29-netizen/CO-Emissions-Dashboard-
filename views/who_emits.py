import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

import utils as u

st.title("2 · Who emits, who is responsible")
st.caption("Total, per person and cumulative emissions tell three different stories.")

df = u.get_data()
year = u.pick_year(df["year"].unique(), "Year")
d = df[df.year == year]
focus = u.focus_country(df)

MEASURES = {
    "Total emissions": ("co2", "Million tonnes CO₂", "{:,.0f} Mt"),
    "Per person": ("co2_per_capita", "Tonnes CO₂ per person", "{:.1f} t"),
    "All-time total (since 1750)": ("cumulative_co2", "Cumulative million tonnes CO₂", "{:,.0f} Mt"),
}
tab1, tab2, tab3 = st.tabs(["Ranking", "Treemap", "Concentration over time"])

with tab1:
    c1, c2, c3 = st.columns([2, 1, 1])
    measure = c1.radio("Measure", list(MEASURES), horizontal=True)
    n = c2.slider("Countries shown", 5, 25, 12)
    min_pop = c3.selectbox("Minimum population", [0, 1_000_000, 5_000_000, 10_000_000], index=2, format_func=lambda v: "No limit" if v == 0 else f"{v / 1e6:.0f} million" if v else "")
    col, label, fmt = MEASURES[measure]
    r = d[d["population"] >= min_pop].dropna(subset=[col]).nlargest(n, col).sort_values(col)
    colors = [u.ORANGE if (focus and c == focus) else (u.BLUE if not focus else u.GREY) for c in r["country"]]
    fig = go.Figure(go.Bar(x=r[col], y=r["country"], orientation="h", marker_color=colors, text=[fmt.format(v) for v in r[col]], textposition="outside", cliponaxis=False))
    fig.update_xaxes(visible=False)
    top = r.iloc[-1]
    ttl = {"Total emissions": f"{top['country']} emitted {top['co2'] / d['co2'].sum() * 100:.0f}% of the selected countries' CO₂ in {year}",
           "Per person": f"{top['country']} leads on emissions per person at {top[col]:.1f} t",
           "All-time total (since 1750)": f"{top['country']} has emitted the most CO₂ over time"}[measure]
    u.style(fig, ttl, f"{label}, {year}. Top {n}" + (f" among countries above {min_pop / 1e6:.0f} million people" if min_pop else ""), height=max(380, 30 * n + 120))
    fig.update_layout(showlegend=False)
    st.plotly_chart(fig, width="stretch")
    if focus and focus not in set(r["country"]):
        row = d[d.country == focus]
        if len(row) and pd.notna(row.iloc[0][col]):
            st.caption(f"{focus} is not in the top {n} for this measure. Its value: {fmt.format(row.iloc[0][col])}.")

with tab2:
    t = d[d["co2"] > 0].nlargest(120, "co2")
    fig = px.treemap(t, path=[px.Constant("World"), "region", "country"], values="co2", color="region", color_discrete_map={**u.REGION_COLORS, "(?)": "#EEE"})
    fig.update_traces(textinfo="label+percent root", hovertemplate="%{label}<br>%{value:,.0f} Mt<extra></extra>")
    u.style(fig, f"The area of each box is its share of world CO₂ in {year}", "Top 120 emitters grouped by region. Click a region to zoom in.", height=520)
    st.plotly_chart(fig, width="stretch")

with tab3:
    all_c = u.load_data()
    all_c = all_c[all_c.scope == "country"]
    lo, hi = st.session_state.get("year_range", (u.FIRST_YEAR, u.LAST_YEAR))
    rows = []
    for y, g in all_c[all_c.year.between(lo, hi)].groupby("year"):
        s = g["co2"].sort_values(ascending=False)
        tot = s.sum()
        rows.append({"year": y, "Top 3": s.head(3).sum() / tot * 100, "Top 10": s.head(10).sum() / tot * 100})
    sh = pd.DataFrame(rows).melt("year", var_name="group", value_name="share")
    if sh["year"].nunique() > 1:
        fig = px.line(sh, x="year", y="share", color="group", color_discrete_map={"Top 3": u.ORANGE, "Top 10": u.BLUE})
        fig.update_traces(line_width=3)
        u.end_labels(fig, sh, "year", "share", "group", {"Top 3": u.ORANGE, "Top 10": u.BLUE})
        fig.update_yaxes(title="Share of world CO₂ (%)", range=[0, 100])
        last = sh[sh.year == sh.year.max()].set_index("group")["share"]
        u.style(fig, f"The ten largest emitters produce {last['Top 10']:.0f}% of the world's CO₂", "Share of all countries' CO₂ emitted by the largest 3 and 10 countries in each year (all regions, not filtered)")
        st.plotly_chart(fig, width="stretch")
    else:
        st.info("Select more than one year in the sidebar.")
