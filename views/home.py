import plotly.graph_objects as go
import streamlit as st

import utils as u

f = u.compute_findings()
a, b = f["a"], f["b"]
w = f["world"]

st.title("Who emits the CO₂, and what changed?")
st.markdown(
    "<div class='finding'><b>Big idea.</b> World CO₂ emissions are "
    f"{f['fossil_x']:.1f} times higher than in {a}. The growth came from a handful of countries, it follows "
    "income closely, and it is still tied to coal, oil and gas. A small group of richer countries has "
    "started to cut while growing, but not fast enough to bend the global curve.</div>",
    unsafe_allow_html=True,
)
st.write("")

k = st.columns(4)
k[0].metric(f"World CO₂, {b}", u.gt(f["world_co2"][2]), f"{(f['world_co2'][2] / f['world_co2'][0] - 1) * 100:,.0f}% vs {a}", delta_color="off")
k[1].metric("Per person, world", f"{f['pc_world'][1]:.1f} t", f"{f['pc_world'][1] / f['pc_world'][0]:.1f}x since {a}", delta_color="off")
k[2].metric(f"Warming from CO₂ ({f['temp_year']})", f"+{f['temp'].iloc[-1]:.2f} °C", f"+{f['temp'].iloc[-1] - f['temp'].loc[1990]:.2f} °C since 1990", delta_color="off")
k[3].metric(f"Top 3 emitters, {b}", f"{f['top3_share']:.0f}% of total", ", ".join(x[0] for x in f["top3"]), delta_color="off")

# Hero chart: world emissions with the single drop that stands out highlighted.
fig = go.Figure()
fig.add_scatter(x=w.index, y=w["co2"] / 1000, mode="lines", line=dict(color=u.BLUE, width=3), name="World CO₂", hovertemplate="%{x}: %{y:.1f} Gt<extra></extra>")
fig.add_scatter(x=[2019, 2020], y=[w.loc[2019, "co2"] / 1000, w.loc[2020, "co2"] / 1000], mode="lines+markers", line=dict(color=u.ORANGE, width=5), marker=dict(size=8), showlegend=False, hoverinfo="skip")
fig.add_annotation(x=2020, y=w.loc[2020, "co2"] / 1000, text=f"2020: {f['covid'][0]:.1f}%<br>(pandemic)", showarrow=True, arrowcolor=u.ORANGE, ax=-10, ay=55, font=dict(color=u.ORANGE))
fig.update_yaxes(title="Gigatonnes of CO₂ a year", rangemode="tozero")
u.style(fig, f"Emissions grew almost every year since {a}. The 2020 dip lasted one year",
        f"World CO₂ from fossil fuels and cement, {a} to {b}", height=360)
fig.update_layout(showlegend=False)
st.plotly_chart(fig, width="stretch")

st.subheader("What each page found")
top, cum = f["top3"], f["cum_top"]
cards = [
    ("views/trends.py", "1 · Global emissions trend", [
        f"World CO₂ rose from {u.gt(f['world_co2'][0])} in {a} to {u.gt(f['world_co2'][2])} in {b}.",
        f"Coal made up {f['fuel_share_a']['coal_co2'] * 100:.0f}% of it in {a} and {f['fuel_share_b']['coal_co2'] * 100:.0f}% in {b}. Oil and gas filled the gap.",
        f"The pandemic cut emissions by {abs(f['covid'][0]):.1f}% in 2020. They bounced back {f['rebound']:.1f}% a year later.",
        f"CO₂ alone accounts for about {f['temp'].iloc[-1]:.1f} °C of warming by {f['temp_year']}.",
    ]),
    ("views/who_emits.py", "2 · Who emits, who is responsible", [
        f"{top[0][0]}, {top[1][0]} and {top[2][0]} produce {f['top3_share']:.0f}% of the world total. The top ten produce {f['top10_share']:.0f}%.",
        f"Per person the order changes: the US emits {f['pc']['United States']:.1f} t, China {f['pc']['China']:.1f} t, India {f['pc']['India']:.1f} t. A US resident emits {f['pc_us_india']:.1f} times as much as an Indian one.",
        f"Over the long run the US is still responsible for {cum[0][1]:.0f}% of all CO₂ ever emitted, ahead of {cum[1][0]} ({cum[1][1]:.0f}%).",
    ]),
    ("views/wealth.py", "3 · Wealth and emissions", [
        f"Income explains {f['r2'] * 100:.0f}% of the differences in emissions per person across countries in {f['g']}. Emissions rise about {f['elasticity']:.1f}% for every 1% of extra income.",
        f"Growth and cuts can go together: {f['decoupled'][0]} of {f['decoupled'][1]} countries with data grew their economy and cut CO₂ between {f['decoupled'][2]} and {f['decoupled'][3]}. Examples: {', '.join(f['decoupled_names'][:3])}.",
        f"Worldwide, CO₂ per dollar of GDP fell from {f['intensity'][0]:.2f} kg in 2000 to {f['intensity'][1]:.2f} kg in {f['g']}.",
    ]),
    ("views/fuels.py", "4 · Fuels and energy", [
        f"Coal still supplies {f['fuel_share_b']['coal_co2'] * 100:.0f}% of world CO₂, oil {f['fuel_share_b']['oil_co2'] * 100:.0f}% and gas {f['fuel_share_b']['gas_co2'] * 100:.0f}%.",
        f"Since 1990 gas emissions grew {f['gas_growth']:.1f}x and coal {f['coal_growth']:.1f}x.",
        f"Coal dependence is concentrated: {f['coal_top'][0][0]} ({f['coal_top'][0][1]:.0f}%), {f['coal_top'][1][0]} ({f['coal_top'][1][1]:.0f}%) and China ({f['china_coal_share']:.0f}%) get most of their CO₂ from coal.",
    ]),
    ("views/map_movers.py", "5 · World map and movers", [
        f"Between {f['movers_years'][0]} and {f['movers_years'][1]}, emissions fell in {f['n_fell'][0]} of {f['n_fell'][1]} countries. The rest went up.",
        f"{f['biggest_rise'][0]} added {u.gt(f['biggest_rise'][1])}, which is {f['china_share_of_rise']:.0f}% of all the increases combined. The biggest cut came from the {f['biggest_cut'][0]}: {u.gt(abs(f['biggest_cut'][1]))}.",
        f"{f['pc_low'][0]} countries emit under 2 t per person. About {f['pc_low_pop_share']:.0f}% of the world's people live in them.",
    ]),
]
for i in range(0, len(cards), 2):
    cols = st.columns(2)
    for col, (path, title, bullets) in zip(cols, cards[i:i + 2]):
        with col.container(border=True):
            st.markdown(f"**{title}**")
            st.markdown("\n".join(f"- {t}" for t in bullets))
            st.page_link(path, label="Open this page →")

with st.container(border=True):
    st.markdown("**What this adds up to**")
    st.markdown(
        f"""
1. **The problem is large and concentrated.** Three countries produce more than half of today's CO₂, and {f['rise_by_region'].index[0]} accounts for {f['rise_by_region'].iloc[0]:.0f}% of the net increase since 2000.
2. **Responsibility depends on how you count.** By total today it is China. Per person it is the Gulf states, the US, Canada and Russia. Over history it is the US.
3. **Income drives emissions, but not rigidly.** Richer countries emit more per person, yet {f['decoupled'][0]} countries grew while cutting CO₂, so the link can be broken.
4. **Fuel is still mostly fossil.** Coal, oil and gas supply {f['fuel_share_b'][['coal_co2','oil_co2','gas_co2']].sum() * 100:.0f}% of CO₂. Gas emissions have doubled since 1990 and coal emissions have grown by {(f['coal_growth'] - 1) * 100:.0f}%.
5. **Progress is real but too slow.** {f['n_fell'][0]} countries cut emissions since 2000, yet the world total set a new record in {b}.
"""
    )
st.caption(
    "Caveats: emissions are measured where fuel is burned, so imports are not counted. GDP data stops in 2022. "
    "Country borders and data quality vary, especially before 1990."
)
