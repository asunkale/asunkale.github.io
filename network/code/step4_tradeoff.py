# step4_tradeoff.py  -  How much does each extra depot improve service?
import math
import pandas as pd
import pulp

sites = pd.read_csv("sites.csv")

def drive_minutes(lat1, lon1, lat2, lon2):
    R = 3959
    p1, p2 = math.radians(lat1), math.radians(lat2)
    a = math.sin((p2-p1)/2)**2 + math.cos(p1)*math.cos(p2)*math.sin(math.radians(lon2-lon1)/2)**2
    return 2 * R * math.asin(math.sqrt(a)) * 1.25 / 50 * 60

cands = sites.head(20)
I, J = list(sites.index), list(cands.index)
w = sites["population"] / 1000
pop = sites["population"]
t = {(i, j): drive_minutes(sites.loc[i, "lat"], sites.loc[i, "lon"],
                           sites.loc[j, "lat"], sites.loc[j, "lon"]) for i in I for j in J}

def solve(P):
    """Build and solve the p-median model for P depots; return the results."""
    m = pulp.LpProblem("p_median", pulp.LpMinimize)
    y = pulp.LpVariable.dicts("open", J, cat="Binary")
    x = pulp.LpVariable.dicts("assign", list(t.keys()), cat="Binary")
    m += pulp.lpSum(w[i] * t[i, j] * x[i, j] for i in I for j in J)
    for i in I:
        m += pulp.lpSum(x[i, j] for j in J) == 1
        for j in J:
            m += x[i, j] <= y[j]
    m += pulp.lpSum(y[j] for j in J) == P
    m.solve(pulp.getSolver("HiGHS", msg=False))
    opened = [j for j in J if y[j].value() > 0.5]
    times = pd.Series({i: min(t[i, j] for j in opened) for i in I})
    return {"depots": P,
            "cities": ", ".join(sites.loc[opened, "NAME"].str.replace(" city", "").str.replace(" town", "")),
            "avg_min": round((times * pop).sum() / pop.sum(), 1),
            "pct_within_60": round(100 * pop[times <= 60].sum() / pop.sum(), 1),
            "worst_min": round(times.max())}

results = pd.DataFrame([solve(P) for P in range(1, 9)])   # try 1 to 8 depots
pd.set_option("display.width", 200)
pd.set_option("display.max_colwidth", 80)
print(results.to_string(index=False))
results.to_csv("tradeoff.csv", index=False)