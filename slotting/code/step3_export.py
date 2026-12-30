# step3_export.py  -  Save everything the web page needs into page_data.json
import json
import pandas as pd
import numpy as np

d = pd.read_csv("order_lines.csv", dtype={"Invoice": str, "StockCode": str},
                parse_dates=["InvoiceDate"])
train = d[d["InvoiceDate"] < "2011-06-01"]
test  = d[d["InvoiceDate"] >= "2011-06-01"]

N_AISLES, BAYS = 24, 50
bins = [(a, b) for a in range(N_AISLES) for b in range(BAYS) for side in range(2)]
skus = list(train["StockCode"].value_counts().index[:len(bins)])

def slot(rule):
    if rule == "random":
        order = np.random.default_rng(1).permutation(len(bins))
        spots = [bins[k] for k in order]
    elif rule == "across":
        spots = sorted(bins, key=lambda x: (x[1], x[0]))
    elif rule == "within":
        spots = sorted(bins, key=lambda x: (x[0], x[1]))
    return {sku: spots[k] for k, sku in enumerate(skus)}

# Heat map: how many TEST picks land on each (aisle, bay) under each rule
test_counts = test["StockCode"].value_counts()
heat = {}
locs = {}
for rule in ["random", "across", "within"]:
    loc = slot(rule)
    locs[rule] = loc
    grid = np.zeros((N_AISLES, BAYS), dtype=int)
    for sku, (a, b) in loc.items():
        grid[a, b] += int(test_counts.get(sku, 0))
    heat[rule] = grid.tolist()

# Sample orders so the page can draw a picker's route (seeded so it is repeatable)
orders = test.groupby("Invoice")["StockCode"].apply(list)
sizes = orders.apply(len)
rng = np.random.default_rng(7)
samples = []
for lo, hi in [(3, 5), (10, 15), (25, 40)]:
    pool = orders[(sizes >= lo) & (sizes <= hi)]
    for inv in rng.choice(pool.index, 4, replace=False):
        lst = pool[inv]
        samples.append({"invoice": inv, "lines": len(lst),
                        "picks": {r: [list(locs[r][s]) for s in lst if s in locs[r]]
                                  for r in locs}})

# Results from step 2
res = pd.read_csv("slotting_results.csv")
summary = res.groupby("rule")["metres"].agg(["count", "sum", "mean"]).round(1)
res["size"] = pd.cut(res["lines"], [0, 5, 15, 40, 10000],
                     labels=["1-5", "6-15", "16-40", "41+"])
by = res.pivot_table(index="size", columns="rule", values="metres",
                     aggfunc="mean", observed=True).round(1)
counts = res[res["rule"] == "random"]["size"].value_counts()

data = {
    "layout": {"aisles": N_AISLES, "bays": BAYS, "aisle_gap": 3.0, "bay_len": 1.0},
    "facts": {"lines": len(d), "orders": int(d["Invoice"].nunique()),
              "products": int(d["StockCode"].nunique()), "train_lines": len(train),
              "test_lines": len(test), "test_orders": int(summary.loc["random", "count"]),
              "coverage": round(float(test["StockCode"].isin(skus).mean()) * 100, 1)},
    "summary": {r: {"km": round(summary.loc[r, "sum"] / 1000, 1),
                    "m_per_order": summary.loc[r, "mean"]} for r in summary.index},
    "by_size": [{"size": str(s), "orders": int(counts[s]),
                 **{r: by.loc[s, r] for r in by.columns}} for s in by.index],
    "heat": heat,
    "samples": samples,
}
with open("page_data.json", "w") as f:
    json.dump(data, f, separators=(",", ":"))
print("Saved page_data.json:", len(samples), "sample orders,",
      round(len(json.dumps(data)) / 1024), "KB")