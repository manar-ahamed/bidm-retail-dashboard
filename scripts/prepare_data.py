"""Cleans the UCI Online Retail II dataset and shrinks it so it fits on GitHub.

Raw file (not committed, ~45 MB): online_retail_II.xlsx from
https://archive.ics.uci.edu/dataset/502/online+retail+ii
Usage: python scripts/prepare_data.py path/to/online_retail_II.xlsx
"""
import sys
from pathlib import Path
import pandas as pd

src = sys.argv[1]
sheets = pd.read_excel(src, sheet_name=None)
df = pd.concat(sheets.values(), ignore_index=True)

# the two sheets overlap in December 2010, so I drop exact duplicate lines
df = df.drop_duplicates()
df = df.rename(columns={"Customer ID": "Customer_ID", "InvoiceDate": "Date"})

# remove non-product lines (postage, bank charges, manual adjustments...) and bad prices
non_product = ["POST", "D", "M", "DOT", "CRUK", "S", "B", "AMAZONFEE", "ADJUST", "ADJUST2", "TEST001", "TEST002"]
df = df[~df["StockCode"].astype(str).str.upper().isin(non_product)]
df = df[~df["StockCode"].astype(str).str.upper().str.startswith("BANK")]
df = df[df["Price"] > 0]
df["Description"] = df["Description"].fillna("").str.upper()

# invoices starting with C are cancellations/returns
df["Is_Return"] = df["Invoice"].astype(str).str.startswith("C")
df["Revenue"] = df["Quantity"] * df["Price"]  # negative for returns

# the dataset has no category column, so I made simple product groups from keywords in the description
groups = {
    "Lighting & Candles": ["LIGHT", "CANDLE", "LANTERN", "LAMP", "T-LIGHT", "TEALIGHT"],
    "Kitchen & Dining": ["MUG", "CUP", "PLATE", "BOWL", "JAR", "TEA", "CAKE", "SPOON", "KITCHEN", "BAKING", "TEAPOT", "CUTLERY", "GLASS"],
    "Bags & Storage": ["BAG", "BOX", "BASKET", "TIN", "STORAGE", "CASE", "HOLDER"],
    "Gifts, Cards & Party": ["CARD", "WRAP", "PARTY", "GIFT", "CHRISTMAS", "BIRTHDAY", "RIBBON", "BALLOON", "PAPER"],
    "Home Decor": ["HEART", "FRAME", "CLOCK", "SIGN", "DECORATION", "CUSHION", "VINTAGE", "DOORMAT", "HANGING", "METAL", "WOODEN", "MIRROR"],
}


def group_of(desc: str) -> str:
    for name, words in groups.items():
        if any(w in desc for w in words):
            return name
    return "Other"


lookup = {d: group_of(d) for d in df["Description"].unique()}
df["Product_Group"] = df["Description"].map(lookup)
df["Customer_Type"] = df["Customer_ID"].notna().map({True: "Registered", False: "Guest"})
df["Customer_ID"] = df["Customer_ID"].astype("Int64")
df["Date"] = df["Date"].dt.floor("D")

# one row per invoice and product group keeps the file small but still lets me count orders
out = (df.groupby(["Invoice", "Date", "Country", "Customer_ID", "Customer_Type", "Is_Return", "Product_Group"],
                  dropna=False)
         .agg(Quantity=("Quantity", "sum"), Revenue=("Revenue", "sum"), Lines=("StockCode", "count"))
         .reset_index())
out["Revenue"] = out["Revenue"].round(2)
Path("data").mkdir(exist_ok=True)
out.to_csv("data/online_retail_clean.csv", index=False)
print(out.shape, out["Date"].min(), out["Date"].max())
