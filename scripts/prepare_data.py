"""Cleans the SAMA weekly point-of-sale (POS) data and turns it into one tidy table.

Raw file (not committed): Point of Sale Transactions by Sector and City, published by the
Saudi Central Bank (SAMA) on the KAPSARC open data portal:
https://data.kapsarc.org/explore/dataset/point-of-sale-transactions-by-sector-and-city/

Usage:
    python scripts/prepare_data.py                      # downloads the csv for you
    python scripts/prepare_data.py raw/sama_pos.csv     # or use a file you already have
"""
import sys
import urllib.request
from pathlib import Path

import pandas as pd

URL = ("https://data.kapsarc.org/api/explore/v2.1/catalog/datasets/"
       "point-of-sale-transactions-by-sector-and-city/exports/csv?delimiter=%2C")

if len(sys.argv) > 1:
    src = Path(sys.argv[1])
else:
    src = Path("raw/sama_pos.csv")
    src.parent.mkdir(exist_ok=True)
    urllib.request.urlretrieve(URL, src)

raw = pd.read_csv(src, encoding="utf-8-sig")
raw.columns = ["Date", "Measure", "Sector", "City", "Value"]

# the file mixes four measures in one column. I only keep the two absolute ones,
# the "Change %" rows are just growth rates that I can calculate myself
raw = raw[raw["Measure"].isin(["Value of Transactions (In Thousand SAR)",
                               "Number of Transactions (In Thousand)"])]

# sectors and cities are never crossed in this file: the sector rows all have City = "Total",
# and the city rows all have Sector = "Total". So I keep the sector side (national level)
raw = raw[(raw["City"] == "Total") & (raw["Sector"] != "Total")]

df = raw.pivot_table(index=["Date", "Sector"], columns="Measure", values="Value", aggfunc="sum").reset_index()
df.columns.name = None
df = df.rename(columns={"Value of Transactions (In Thousand SAR)": "Sales_k",
                        "Number of Transactions (In Thousand)": "Transactions_k"})
df = df.dropna()
df = df[(df["Sales_k"] > 0) & (df["Transactions_k"] > 0)]
df["Date"] = pd.to_datetime(df["Date"])  # first day of the week (Sunday)

# friendlier units: SAR billions and millions of transactions
df["Sales_bn"] = (df["Sales_k"] / 1e6).round(4)
df["Transactions_m"] = (df["Transactions_k"] / 1e3).round(4)

# the data has no category column above sector, so I grouped the 17 sectors myself
groups = {
    "Essentials": ["Beverage and Food", "Health", "Gas Stations", "Public Utilities",
                   "Telecommunication", "Education", "Transportation"],
    "Dining & Leisure": ["Restaurants & Café", "Clothing and Footwear", "Recreation and Culture",
                         "Jewelry", "Hotels"],
    "Home & Electronics": ["Furniture", "Electronic & Electric Devices", "Construction & Building Materials"],
    "Other": ["Miscellaneous Goods and Services", "Other"],
}
lookup = {s: g for g, items in groups.items() for s in items}
df["Sector_Group"] = df["Sector"].map(lookup)
assert df["Sector_Group"].notna().all(), "a sector is missing from my groups"
df["Quarter"] = "Q" + df["Date"].dt.quarter.astype(str)

out = df[["Date", "Sector", "Sector_Group", "Quarter", "Sales_bn", "Transactions_m"]]
out = out.sort_values(["Date", "Sector"])
Path("data").mkdir(exist_ok=True)
out.to_csv("data/sama_pos_clean.csv", index=False)
print(out.shape, out["Date"].min().date(), out["Date"].max().date(), out["Sector"].nunique(), "sectors")
