# step3_pmedian.py  -  Where should we open P parts depots?
import math
import pandas as pd
import pulp

sites = pd.read_csv("sites.csv")              # the 91 cities from Step 2

# ---------- 1) Travel time between two points ----------
def drive_minutes(lat1, lon1, lat2, lon2):
    R = 3959                                   # Earth's radius in miles
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = p2 - p1
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp/2)**2 + math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
    miles = 2 * R * math.asin(math.sqrt(a))    # straight-line (great-circle) miles
    road_miles = miles * 1.25                  # roads are ~25% longer than a straight line
    return road_miles / 50 * 60                # at 50 mph average -> minutes

# ---------- 2) Sets and data ----------
cands = sites.head(20)                         # candidate depots = 20 largest cities
I = list(sites.index)                          # demand sites (all 91)
J = list(cands.index)                          # possible depot locations
w = sites["population"] / 1000                 # demand weight (thousands of people)
t = {(i, j): drive_minutes(sites.loc[i, "lat"], sites.loc[i, "lon"],
                           sites.loc[j, "lat"], sites.loc[j, "lon"])
     for i in I for j in J}
P = 3                                          # number of depots to open

# ---------- 3) The optimization model ----------
m = pulp.LpProblem("p_median", pulp.LpMinimize)
y = pulp.LpVariable.dicts("open", J, cat="Binary")                 # 1 if depot j opens
x = pulp.LpVariable.dicts("assign", list(t.keys()), cat="Binary")  # 1 if site i served by j

m += pulp.lpSum(w[i] * t[i, j] * x[i, j] for i in I for j in J)     # objective
for i in I:
    m += pulp.lpSum(x[i, j] for j in J) == 1                         # each site gets 1 depot
    for j in J:
        m += x[i, j] <= y[j]                                         # only open depots serve
m += pulp.lpSum(y[j] for j in J) == P                                # open exactly P

m.solve(pulp.getSolver("HiGHS", msg=False))

# ---------- 4) Read the answer ----------
print("Status:", pulp.LpStatus[m.status])
opened = [j for j in J if y[j].value() > 0.5]
print("Open depots:", list(sites.loc[opened, "NAME"]))

assign = {i: next(j for j in J if x[i, j].value() > 0.5) for i in I}
times = pd.Series({i: t[i, assign[i]] for i in I})
pop = sites["population"]
print("Population-weighted avg drive:", round((times * pop).sum() / pop.sum(), 1), "min")
print("Share of people within 60 min:", round(100 * pop[times <= 60].sum() / pop.sum(), 1), "%")
print("Worst-case site:", sites.loc[times.idxmax(), "NAME"], round(times.max()), "min")