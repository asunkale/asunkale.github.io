# step6_export.py  -  Solve a grid of scenarios and export them for the web page
import json
import math
import pandas as pd
import pulp

# ---------- Same data and assumptions as step5 ----------
sites = pd.read_csv("sites.csv")
geo = pd.read_csv("2026_gaz_place_04.txt", sep="|")
geo.columns = geo.columns.str.strip()
geo["PLACE"] = geo["GEOID"] % 100000
sites = sites.merge(geo[["PLACE", "ALAND_SQMI"]], on="PLACE", how="left")

CALLS_PER_1000 = 5
COST_PER_MIN   = 1.60
HWY_MPH, CITY_MPH, CIRCUITY = 50, 30, 1.25
TARGET_MIN     = 60

def highway_min(i, j):
    if i == j:
        return 0.0
    R = 3959
    p1, p2 = math.radians(sites.loc[i, "lat"]), math.radians(sites.loc[j, "lat"])
    dl = math.radians(sites.loc[j, "lon"] - sites.loc[i, "lon"])
    a = math.sin((p2 - p1) / 2)**2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2)**2
    return 2 * R * math.asin(math.sqrt(a)) * CIRCUITY / HWY_MPH * 60

def local_min(i):
    return 0.38 * math.sqrt(sites.loc[i, "ALAND_SQMI"]) * CIRCUITY / CITY_MPH * 60

cands = sites.head(20)
I, J = list(sites.index), list(cands.index)
pop = sites["population"]
calls = pop / 1000 * CALLS_PER_1000
t = {(i, j): highway_min(i, j) + local_min(i) for i in I for j in J}
fast = {(i, j): 1 if t[i, j] <= TARGET_MIN else 0 for i in I for j in J}
reachable = [i for i in I if any(fast[i, j] for j in J)]
max_pct = math.floor(1000 * pop[reachable].sum() / pop.sum()) / 10

def solve(target_pct, depot_cost):
    m = pulp.LpProblem("depot_network", pulp.LpMinimize)
    y = pulp.LpVariable.dicts("open", J, cat="Binary")
    x = pulp.LpVariable.dicts("assign", list(t.keys()), cat="Binary")
    travel = pulp.lpSum(calls[i] * 2 * t[i, j] * COST_PER_MIN * x[i, j] for i in I for j in J)
    fixed = pulp.lpSum(depot_cost * y[j] for j in J)
    m += travel + fixed
    for i in I:
        m += pulp.lpSum(x[i, j] for j in J) == 1
        for j in J:
            m += x[i, j] <= y[j]
    if target_pct is not None:
        m += pulp.lpSum(pop[i] * fast[i, j] * x[i, j] for i in I for j in J) >= target_pct / 100 * pop.sum()
    m.solve(pulp.getSolver("HiGHS", msg=False))
    opened = [j for j in J if y[j].value() > 0.5]
    a = [next(j for j in J if x[i, j].value() > 0.5) for i in I]
    return {"cost": depot_cost, "target": target_pct if target_pct else 0,
            "open": opened, "assign": a,
            "travel": round(pulp.value(travel)), "fixed": round(pulp.value(fixed))}

# ---------- Grid of scenarios ----------
costs = [150_000, 200_000, 250_000, 300_000, 400_000, 500_000, 600_000, 700_000, 850_000, 1_000_000]
targets = [None, 85, 88, 90, 92, max_pct]
scen = []
for c in costs:
    for p in targets:
        scen.append(solve(p, c))
        print(f"solved depot cost ${c:,}  target {p}")

data = {"max_pct": max_pct,
        "sites": [{"n": sites.loc[i, "NAME"], "p": int(pop[i]),
                   "lat": round(sites.loc[i, "lat"], 4), "lon": round(sites.loc[i, "lon"], 4),
                   "loc": round(local_min(i), 1)} for i in I],
        "t": [[round(t[i, j], 1) for j in J] for i in I],
        "cands": J,
        "scen": scen}
with open("page_data.json", "w") as f:
    json.dump(data, f, separators=(",", ":"))
print("Saved page_data.json with", len(scen), "scenarios")