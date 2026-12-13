"""Builds data/emissions.csv from the raw Our World in Data CO2 file plus an ISO region lookup.

Sources
- Our World in Data CO2 and greenhouse gas emissions (github.com/owid/co2-data), built on the
  Global Carbon Budget, Jones et al., Energy Institute and Maddison Project data.
- Region lookup: github.com/lukes/ISO-3166-Countries-with-Regional-Codes
Run once:  python prepare_data.py
"""
import os
import urllib.request

import pandas as pd

RAW = "data/owid-co2-data.csv"
URL = "https://raw.githubusercontent.com/owid/co2-data/master/owid-co2-data.csv"
if not os.path.exists(RAW):
    urllib.request.urlretrieve(URL, RAW)

KEEP = [
    "country", "year", "iso_code", "population", "gdp", "co2", "co2_per_capita", "co2_per_gdp",
    "coal_co2", "oil_co2", "gas_co2", "cement_co2", "flaring_co2", "other_industry_co2",
    "cumulative_co2", "share_global_co2", "share_global_cumulative_co2", "consumption_co2_per_capita",
    "methane", "nitrous_oxide", "total_ghg", "primary_energy_consumption", "energy_per_capita",
    "co2_per_unit_energy", "temperature_change_from_co2",
]

raw = pd.read_csv(RAW, usecols=KEEP)
raw = raw[raw["year"] >= 1950]

reg = pd.read_csv("data/iso3166-regions.csv", keep_default_na=False)
reg["region_name"] = reg["region"]
reg.loc[reg["sub-region"] == "Latin America and the Caribbean", "region_name"] = "Latin America & Caribbean"
reg.loc[reg["sub-region"] == "Northern America", "region_name"] = "North America"
reg = reg[["alpha-3", "region_name"]].rename(columns={"alpha-3": "iso_code", "region_name": "region"})

countries = raw[raw["iso_code"].str.len() == 3].merge(reg, on="iso_code", how="left")
countries.loc[countries["country"] == "Kosovo", "region"] = "Europe"
countries.loc[countries["country"] == "Taiwan", "region"] = "Asia"
missing = countries[countries["region"].isin(["", None]) | countries["region"].isna()]["country"].unique()
print("no region:", missing)
countries = countries[countries["region"].notna() & (countries["region"] != "")]
countries["scope"] = "country"

world = raw[raw["country"] == "World"].copy()
world["region"] = "World"
world["scope"] = "world"

out = pd.concat([countries, world], ignore_index=True).drop(columns=["iso_code"]).assign(
    iso_code=lambda d: d["country"].map(countries.drop_duplicates("country").set_index("country")["iso_code"])
)
out.to_csv("data/emissions.csv", index=False)
print(out.shape, out["country"].nunique(), "entities;", out["year"].min(), "-", out["year"].max())
print(out[out.scope == "country"].groupby("region")["country"].nunique())
