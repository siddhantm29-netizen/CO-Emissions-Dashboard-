# CO₂ Emissions Dashboard

A multi-page Streamlit dashboard built for the Python for Data Analysis & Visualization final project.
It answers one question: who emits the CO₂, and what has changed since 1950?

## Data
Our World in Data, *CO₂ and Greenhouse Gas Emissions* (https://github.com/owid/co2-data), which compiles the
Global Carbon Budget, Jones et al., the Energy Institute and the Maddison Project. Country regions come from
https://github.com/lukes/ISO-3166-Countries-with-Regional-Codes. 223 countries, 1950 to 2024 (GDP to 2022).
`prepare_data.py` rebuilds `data/emissions.csv` from the raw file.

## Pages
| Page | Content |
|---|---|
| Overview | Findings pulled from pages 1 to 5, computed from the data |
| 1 Global emissions trend | Regional lines, fuel areas, year-on-year change, warming |
| 2 Who emits | Ranking (total, per person, all-time), treemap, concentration |
| 3 Wealth and emissions | Income vs CO₂ scatter, carbon intensity, decoupling |
| 4 Fuels and energy | Fuel mix over time, heatmap of top emitters, energy vs CO₂ |
| 5 World map and movers | Choropleth with year comparison, slopegraph of biggest changes |

Sidebar filters (regions, years, country in focus) are kept in `st.session_state` across pages.

## Run
```bash
pip install -r requirements.txt
streamlit run app.py
```
To deploy, push the folder to GitHub and point Streamlit Community Cloud at `app.py`.
