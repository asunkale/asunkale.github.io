# step5_network.py  -  Cheapest depot network that meets a service-level target
import math
import pandas as pd
import pulp

# ---------- 1) Data: sites + land area (for within-city travel) ----------
sites = pd.read_csv("sites.csv")
geo = pd.read_csv("2026_gaz_place_04.txt", sep="|")
geo.columns = geo.columns.str.strip()
geo["PLACE"] = geo["GEOID"] % 100000
sites = sites.merge(geo[["PLACE", "ALAND_SQMI"]], on="PLACE", how="left")

# ---------- 2) Assumptions (illustrative - change them and rerun) ----------
CALLS_PER_1000 = 5          # service calls per 1,000 residents per year
COST_PER_MIN   = 1.60       # technician time + vehicle, $ per driving minute
DEPOT_COST     = 180_000    # $ per depot per year (lease + parts kit holding)
HWY_MPH, CITY_MPH, CIRCUITY = 50, 30, 1.25
TARGET_MIN     = 60         # "fast service" = technician on site within 60 min

def highway_min(i, j):
    """Driving minutes between the centres of city i and city j."""
    if i == j:
        return 0.0
    R = 3959
    p1, p2 = math.radians(sites.loc[i, "lat"]), math.radians(sites.loc[j, "lat"])
    dl = math.radians(sites.loc[j, "lon"] - sites.loc[i, "lon"])
    a = math.sin((p2 - p1) / 2)**2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2)**2
    miles = 2 * R * math.asin(math.sqrt(a))
    return miles * CIRCUITY / HWY_MPH * 60

def local_min(i):
    """Average minutes from a city's centre to a job inside it (fixes the 0-minute flaw)."""
    miles = 0.38 * math.sqrt(sites.loc[i, "ALAND_SQMI"])
    return miles * CIRCUITY / CITY_MPH * 60

# ---------- 3) Sets and parameters ----------
cands = sites.head(20)                         # candidate depots = 20 largest cities
I, J = list(sites.index), list(cands.index)
pop = sites["population"]
calls = pop / 1000 * CALLS_PER_1000            # service calls per year at each site
t = {(i, j): highway_min(i, j) + local_min(i) for i in I for j in J}
fast = {(i, j): 1 if t[i, j] <= TARGET_MIN else 0 for i in I for j in J}

reachable = [i for i in I if any(fast[i, j] for j in J)]
max_pct = 100 * pop[reachable].sum() / pop.sum()
print(f"Best possible: {max_pct:.1f}% of people can get service within {TARGET_MIN} min")

# ---------- 4) The model ----------
def solve(target_pct=None, depot_cost=DEPOT_COST):
    m = pulp.LpProblem("depot_network", pulp.LpMinimize)
    y = pulp.LpVariable.dicts("open", J, cat="Binary")
    x = pulp.LpVariable.dicts("assign", list(t.keys()), cat="Binary")

    travel = pulp.lpSum(calls[i] * 2 * t[i, j] * COST_PER_MIN * x[i, j]   # round trips
                        for i in I for j in J)
    fixed = pulp.lpSum(depot_cost * y[j] for j in J)
    m += travel + fixed                                                    # minimize total cost

    for i in I:
        m += pulp.lpSum(x[i, j] for j in J) == 1                          # one depot per site
        for j in J:
            m += x[i, j] <= y[j]                                          # only open depots
    if target_pct is not None:                                            # service-level rule
        m += (pulp.lpSum(pop[i] * fast[i, j] * x[i, j] for i in I for j in J)
              >= target_pct / 100 * pop.sum())

    m.solve(pulp.getSolver("HiGHS", msg=False))
    if pulp.LpStatus[m.status] != "Optimal":
        return {"target_%": target_pct, "depots": "infeasible"}

    opened = [j for j in J if y[j].value() > 0.5]
    a = {i: next(j for j in J if x[i, j].value() > 0.5) for i in I}
    tt = pd.Series({i: t[i, a[i]] for i in I})
    names = sites.loc[opened, "NAME"].str.replace(r" (city|town)$", "", regex=True)
    return {"target_%": target_pct if target_pct else "none",
            "depots": len(opened),
            "cities": ", ".join(names),
            "travel_$K": round(pulp.value(travel) / 1000),
            "depot_$K": round(pulp.value(fixed) / 1000),
            "total_$K": round(pulp.value(m.objective) / 1000),
            "avg_min": round((tt * pop).sum() / pop.sum(), 1),
            "within_60_%": round(100 * pop[tt <= TARGET_MIN].sum() / pop.sum(), 1)}

# ---------- 5) Sensitivity: what if depots cost more? ----------
rows = []
for dc in [180_000, 400_000, 700_000, 1_000_000]:              # annual cost per depot
    for p in [None, 90, math.floor(max_pct * 10) / 10]:          # service targets
        r = solve(p, dc)
        r["depot_cost_$K"] = dc // 1000
        rows.append(r)

results = pd.DataFrame(rows)
cols = ["depot_cost_$K", "target_%", "depots", "total_$K", "avg_min", "within_60_%", "cities"]
pd.set_option("display.width", 250)
pd.set_option("display.max_colwidth", 90)
print(results[cols].to_string(index=False))
results.to_csv("network_results.csv", index=False)