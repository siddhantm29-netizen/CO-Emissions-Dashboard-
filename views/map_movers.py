import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

import utils as u

st.title("5 · World map and movers")
st.caption("Where emissions are high, and which countries moved most.")

df = u.get_data()
allc = u.load_data()
allc = allc[allc.scope == "country"]
focus = u.focus_country(df)

tab1, tab2 = st.tabs(["Map", "Biggest changes"])

MAP = {
    "CO₂ per person (t)": ("co2_per_capita", "{:.1f} t"),
    "Total CO₂ (Mt)": ("co2", "{:,.0f} Mt"),
    "Share of world CO₂ (%)": ("share_global_co2", "{:.1f}%"),
    "All-time CO₂ (Mt)": ("cumulative_co2", "{:,.0f} Mt"),
}

def choropleth(d, col, title, zmin, zmax, ticks):
    d = d.dropna(subset=[col, "iso_code"])
    d = d[d[col] > 0]
    fig = go.Figure(go.Choropleth(
        locations=d["iso_code"], z=np.log10(d[col]), text=d["country"], customdata=d[col],
        zmin=zmin, zmax=zmax, colorscale="Blues", marker_line_color="white", marker_line_width=0.3,
        hovertemplate="%{text}: %{customdata:,.2f}<extra></extra>",
        colorbar=dict(title="", tickvals=np.log10(ticks), ticktext=[f"{t:g}" for t in ticks], len=0.7, thickness=12),
    ))
    fig.update_geos(showframe=False, showcoastlines=False, projection_type="natural earth", bgcolor="white", showcountries=False, landcolor="#EEE")
    fig.update_layout(margin=dict(l=0, r=0, t=30, b=0), height=430, title=dict(text=title, x=0.01, font=dict(size=14)))
    return fig

with tab1:
    c1, c2, c3 = st.columns([2, 2, 1])
    label = c1.selectbox("Measure", list(MAP))
    col, fmt = MAP[label]
    year = u.pick_year(df["year"].unique(), "Year", key="map_year")
    compare = c3.checkbox("Compare with an earlier year", value=False)
    pool = allc[allc[col].notna() & (allc[col] > 0)][col]
    zmin, zmax = np.log10(pool.quantile(0.01)), np.log10(pool.quantile(0.99))
    ticks = [t for t in [0.1, 0.5, 1, 2, 5, 10, 20, 50, 100, 500, 1000, 5000, 10000, 100000] if zmin <= np.log10(t) <= zmax]
    d = df[df.year == year]
    ranked = d.dropna(subset=[col]).sort_values(col, ascending=False)
    head = f"Colour is on a log scale, so each step is a multiple of the last. {year}."
    if compare:
        years = sorted(y for y in df["year"].unique() if y < year)
        if not years:
            st.info("Pick a later year to compare.")
        else:
            y2 = st.select_slider("Earlier year", options=years, value=years[0])
            a, b = st.columns(2)
            a.plotly_chart(choropleth(df[df.year == y2], col, str(y2), zmin, zmax, ticks), width="stretch")
            b.plotly_chart(choropleth(d, col, str(year), zmin, zmax, ticks), width="stretch")
    elif len(ranked):
        st.markdown(f"**{ranked.iloc[0]['country']} has the highest {label.split(' (')[0].lower()} in {year}: {fmt.format(ranked.iloc[0][col])}.** {head}")
        st.plotly_chart(choropleth(d, col, "", zmin, zmax, ticks), width="stretch")
    if len(ranked):
        a, b = st.columns(2)
        a.markdown("**Highest**")
        a.dataframe(ranked.head(5)[["country", col]].rename(columns={col: label}).round(2), hide_index=True, width="stretch")
        b.markdown("**Lowest**")
        b.dataframe(ranked[ranked[col] > 0].tail(5)[["country", col]].rename(columns={col: label}).round(3), hide_index=True, width="stretch")

with tab2:
    years = sorted(df["year"].unique())
    if len(years) < 2:
        st.info("Select a range of more than one year.")
    else:
        c1, c2, c3 = st.columns(3)
        ya = c1.selectbox("From", years, index=max(0, len(years) - 25))
        yb = c2.selectbox("To", years, index=len(years) - 1)
        n = c3.slider("Countries per side", 3, 10, 6)
        if yb <= ya:
            st.warning("Pick a 'To' year after the 'From' year.")
        else:
            w = df.pivot(index="country", columns="year", values="co2")
            t = pd.DataFrame({"a": w[ya], "b": w[yb]}).dropna()
            t["chg"] = t["b"] - t["a"]
            up, down = t.nlargest(n, "chg"), t.nsmallest(n, "chg")
            down = down[down["chg"] < 0]
            fig = go.Figure()
            for name, r in list(down.iterrows()):
                fig.add_trace(go.Scatter(x=[ya, yb], y=[r["a"], r["b"]], mode="lines+markers+text", line=dict(color=u.BLUE, width=3), marker=dict(size=7),
                                         text=[f"{name}  {r['a']:,.0f}", f"{r['b']:,.0f}"], textposition=["middle left", "middle right"], textfont=dict(color=u.BLUE, size=11), showlegend=False,
                                         hovertemplate=f"{name}<br>%{{x}}: %{{y:,.0f}} Mt<extra></extra>"))
            for name, r in list(up.iterrows()):
                fig.add_trace(go.Scatter(x=[ya, yb], y=[r["a"], r["b"]], mode="lines+markers+text", line=dict(color=u.ORANGE, width=3), marker=dict(size=7),
                                         text=[f"{name}  {r['a']:,.0f}", f"{r['b']:,.0f}"], textposition=["middle left", "middle right"], textfont=dict(color="#8a5d00", size=11), showlegend=False,
                                         hovertemplate=f"{name}<br>%{{x}}: %{{y:,.0f}} Mt<extra></extra>"))
            fig.update_yaxes(type="log", title="Million tonnes CO₂ (log scale)")
            fig.update_xaxes(tickvals=[ya, yb], range=[ya - (yb - ya) * 0.35, yb + (yb - ya) * 0.3])
            top = up.index[0]
            u.style(fig, f"{top} added {u.gt(up.iloc[0]['chg'])} from {ya} to {yb}, more than any other country",
                    f"Orange: largest increases. Blue: largest decreases ({len(down)} shown). Labels give Mt CO₂.", height=560)
            st.plotly_chart(fig, width="stretch")
            n_fell = int((t["chg"] < 0).sum())
            st.markdown(f"Emissions fell in **{n_fell} of {len(t)}** countries with data in both years.")
            with st.expander("Full table"):
                tab = t.assign(pct=(t["b"] / t["a"] - 1) * 100).sort_values("chg").rename(columns={"a": f"{ya} (Mt)", "b": f"{yb} (Mt)", "chg": "Change (Mt)", "pct": "Change (%)"}).round(1)
                st.dataframe(tab, width="stretch")
