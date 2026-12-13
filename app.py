"""Entry point. Run with:  streamlit run app.py"""
import streamlit as st

import utils as u

st.set_page_config(page_title="Who emits the CO₂?", page_icon="🌍", layout="wide")
u.inject_css()

pages = [
    st.Page("views/home.py", title="Overview: what the data says", icon="🏠", default=True),
    st.Page("views/trends.py", title="1 · Global emissions trend", icon="📈"),
    st.Page("views/who_emits.py", title="2 · Who emits, who is responsible", icon="🏭"),
    st.Page("views/wealth.py", title="3 · Wealth and emissions", icon="💰"),
    st.Page("views/fuels.py", title="4 · Fuels and energy", icon="⛽"),
    st.Page("views/map_movers.py", title="5 · World map and movers", icon="🗺️"),
]
pg = st.navigation(pages)

df = u.load_data()
countries = df[df["scope"] == "country"]
with st.sidebar:
    st.markdown("### Filters")
    on_home = pg.title.startswith("Overview")
    # Widgets are rendered on every page (disabled on the overview) so their values stay in session_state.
    st.multiselect(
        "Regions", sorted(countries["region"].unique()), default=sorted(countries["region"].unique()),
        key="regions", disabled=on_home,
    )
    st.slider("Years", u.FIRST_YEAR, u.LAST_YEAR, (u.FIRST_YEAR, u.LAST_YEAR), key="year_range", disabled=on_home)
    st.selectbox(
        "Country in focus", ["(none)"] + sorted(countries["country"].unique()), key="focus_country",
        help="Highlighted in orange on the charts that show individual countries.", disabled=on_home,
    )
    if on_home:
        st.caption("The overview always uses the full data. Filters apply to pages 1 to 5.")
    st.divider()
    st.caption(
        "Data: Our World in Data CO₂ and greenhouse gas emissions dataset (Global Carbon Budget, "
        "Jones et al., Energy Institute, Maddison Project). 1950 to 2024. "
        "Emissions are territorial CO₂ from fossil fuels and cement, in million tonnes (Mt)."
    )

pg.run()
