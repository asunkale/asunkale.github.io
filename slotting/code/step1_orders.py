# step1_orders.py  -  Load real e-commerce orders and turn them into pick lines
import pandas as pd

print("Reading Excel (takes about 1-2 minutes)...")
d = pd.read_excel("online_retail_II.xlsx", sheet_name="Year 2010-2011")

d["StockCode"] = d["StockCode"].astype(str)
d = d[~d["Invoice"].astype(str).str.startswith("C")]     # drop cancelled orders
d = d[(d["Quantity"] > 0) & (d["Price"] > 0)]             # drop returns and free items
d = d[d["StockCode"].str.match(r"^\d{5}")]               # keep real products (drop postage, fees)
d = d.drop_duplicates(subset=["Invoice", "StockCode"])   # one pick line per product per order
d = d[["Invoice", "StockCode", "InvoiceDate"]]

d.to_csv("order_lines.csv", index=False)                  # save so we never re-read the Excel
print(len(d), "pick lines in", d["Invoice"].nunique(), "orders")
print("Products:", d["StockCode"].nunique())
print("Date range:", d["InvoiceDate"].min(), "to", d["InvoiceDate"].max())