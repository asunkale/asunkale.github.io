# step2_data.py  -  Build the service-site dataset for Arizona
import pandas as pd                      # pandas = Excel for Python

# 1) POPULATION: Census Vintage 2025 city/town estimates
pop = pd.read_csv("sub-est2025_4.csv", encoding="latin-1")
pop = pop[pop["SUMLEV"] == 162]          # 162 = a whole city or town
pop = pop[["PLACE", "NAME", "POPESTIMATE2025"]]
pop = pop.rename(columns={"POPESTIMATE2025": "population"})

# 2) LOCATION: Census 2026 Gazetteer (latitude/longitude of each place)
geo = pd.read_csv("2026_gaz_place_04.txt", sep="|")
geo.columns = geo.columns.str.strip()    # clean stray spaces in headers
geo["PLACE"] = geo["GEOID"] % 100000     # last 5 digits = place code
geo = geo[["PLACE", "INTPTLAT", "INTPTLONG"]]
geo = geo.rename(columns={"INTPTLAT": "lat", "INTPTLONG": "lon"})

# 3) JOIN the two tables on the shared place code (like XLOOKUP)
sites = pop.merge(geo, on="PLACE", how="inner")
sites = sites.sort_values("population", ascending=False).reset_index(drop=True)

print(len(sites), "Arizona cities and towns")
print(sites.head(10))
sites.to_csv("sites.csv", index=False)   # save for the next step