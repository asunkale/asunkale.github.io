# step2_slotting.py  -  Where should each product live? Test 3 slotting rules on real orders
import pandas as pd
import numpy as np

# 1) Load the pick lines saved by step 1
d = pd.read_csv("order_lines.csv", dtype={"Invoice": str, "StockCode": str},
                parse_dates=["InvoiceDate"])

# 2) Split by date: learn from Dec-May, test on Jun-Dec (orders the plan has never seen)
train = d[d["InvoiceDate"] < "2011-06-01"]
test  = d[d["InvoiceDate"] >= "2011-06-01"]
print("Train lines:", len(train), "| Test lines:", len(test))

# 3) The warehouse: 24 aisles x 50 bays x 2 sides = 2,400 bins
N_AISLES, BAYS = 24, 50
AISLE_GAP = 3.0   # metres between aisles (walking along the front)
BAY_LEN   = 1.0   # metres per bay (walking into an aisle)
bins = [(a, b) for a in range(N_AISLES) for b in range(BAYS) for side in range(2)]

# 4) Products to slot: the 2,400 most-picked in TRAIN, fastest first
freq = train["StockCode"].value_counts()
skus = list(freq.index[:len(bins)])
print("Share of test pick lines these products cover:",
      round(test["StockCode"].isin(skus).mean() * 100, 1), "%")

# 5) Three slotting rules
def slot(rule):
    if rule == "random":   # no logic - how many warehouses really work
        order = np.random.default_rng(1).permutation(len(bins))
        spots = [bins[k] for k in order]
    elif rule == "across": # fast movers at the FRONT of EVERY aisle
        spots = sorted(bins, key=lambda x: (x[1], x[0]))
    elif rule == "within": # fast movers fill the NEAREST AISLES first
        spots = sorted(bins, key=lambda x: (x[0], x[1]))
    return {sku: spots[k] for k, sku in enumerate(skus)}

# 6) Walking distance for one order (return routing):
#    walk along the front to the farthest aisle needed and back,
#    and in each aisle needed, walk in to the deepest bay and back out.
def walk(locations, order_skus):
    aisles = {}
    for s in order_skus:
        if s in locations:
            a, b = locations[s]
            aisles[a] = max(aisles.get(a, -1), b)
    if not aisles:
        return None
    return 2 * max(aisles) * AISLE_GAP + sum(2 * (b + 1) * BAY_LEN for b in aisles.values())

orders = test.groupby("Invoice")["StockCode"].apply(list)

# 7) Score each rule on every test order
rows = []
for rule in ["random", "across", "within"]:
    loc = slot(rule)
    for inv, lst in orders.items():
        m = walk(loc, lst)
        if m is not None:
            rows.append({"rule": rule, "invoice": inv, "lines": len(lst), "metres": m})
res = pd.DataFrame(rows)
res.to_csv("slotting_results.csv", index=False)

# 8) Summary
summary = res.groupby("rule")["metres"].agg(["count", "sum", "mean"])
base = summary.loc["random", "sum"]
print("\nRule     Orders   Total km   m/order   Saving vs random")
for rule in ["random", "across", "within"]:
    s = summary.loc[rule]
    print(f"{rule:8} {int(s['count']):6}   {s['sum']/1000:8.1f}   {s['mean']:7.1f}   {100*(1-s['sum']/base):5.1f}%")

# 9) Does the winner change with order size?
res["size"] = pd.cut(res["lines"], [0, 5, 15, 40, 10000],
                     labels=["1-5 lines", "6-15", "16-40", "41+"])
by = res.pivot_table(index="size", columns="rule", values="metres", aggfunc="mean", observed=True)
print("\nSaving vs random by order size:")
for size, r in by.iterrows():
    print(f"{size:10} across {100*(1-r['across']/r['random']):4.0f}%   within {100*(1-r['within']/r['random']):4.0f}%")