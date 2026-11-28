"""Executive BI dashboard for the Online Retail II data (BIDM Assignment 3)."""
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

# relative path so it also works on Streamlit Cloud (Linux)
DATA = Path(__file__).parent / "data" / "online_retail_clean.csv"
RETURN_TARGET = 4.0  # I picked 4% as the max return rate I want to see

st.set_page_config(page_title="Retail Executive Dashboard", page_icon="📊", layout="wide")


@st.cache_data
def load_data() -> pd.DataFrame:
    # cache so the csv is only read once, not on every click
    return pd.read_csv(DATA, parse_dates=["Date"], dtype={"Invoice": str})


def money(x: float) -> str:
    return f"£{x / 1e6:,.2f}M" if abs(x) >= 1e6 else f"£{x / 1e3:,.1f}K"


df = load_data()

# ---------- sidebar filters ----------
st.sidebar.header("🔎 Filters")
dmin, dmax = df["Date"].min().date(), df["Date"].max().date()
default_start = max(dmin, (pd.Timestamp(dmax) - pd.DateOffset(years=1) + pd.Timedelta(days=1)).date())
date_range = st.sidebar.date_input("Date range", (default_start, dmax), min_value=dmin, max_value=dmax)
countries_all = df.groupby("Country")["Revenue"].sum().sort_values(ascending=False).index.tolist()
countries = st.sidebar.multiselect("Country", countries_all, default=countries_all)
groups = st.sidebar.multiselect("Product group", sorted(df["Product_Group"].unique()),
                                default=sorted(df["Product_Group"].unique()))
ctypes = st.sidebar.multiselect("Customer type", sorted(df["Customer_Type"].unique()),
                                default=sorted(df["Customer_Type"].unique()))
st.sidebar.caption("Revenue is in GBP (£). Returns are cancelled invoices.")

if not (isinstance(date_range, tuple) and len(date_range) == 2):
    st.info("Please choose both a start date and an end date.")
    st.stop()

start, end = pd.Timestamp(date_range[0]), pd.Timestamp(date_range[1])
mask_other = df["Country"].isin(countries) & df["Product_Group"].isin(groups) & df["Customer_Type"].isin(ctypes)
f = df[mask_other & df["Date"].between(start, end)]

st.title("📊 Retail Executive Dashboard")
st.caption("UCI Online Retail II (UK online gift retailer), Dec 2009 - Dec 2011")

# empty-state handling so the user never sees a traceback
if f.empty:
    st.warning("No data for these filters. Try a wider date range or select more countries / groups.")
    st.stop()

# previous period of the same length, used for the deltas
span = end - start
prev = df[mask_other & df["Date"].between(start - span - pd.Timedelta(days=1), start - pd.Timedelta(days=1))]


def kpis(d: pd.DataFrame):
    sales = d.loc[~d["Is_Return"], "Revenue"].sum()
    returns = -d.loc[d["Is_Return"], "Revenue"].sum()
    sale_rows = d[~d["Is_Return"]]
    orders = sale_rows["Invoice"].nunique()
    custs = sale_rows["Customer_ID"].nunique()
    aov = sales / orders if orders else 0.0
    rate = returns / sales * 100 if sales else 0.0
    return sales - returns, orders, custs, aov, rate


net, orders, custs, aov, rrate = kpis(f)
p_net, p_orders, p_custs, p_aov, p_rate = kpis(prev)


def pct(a, b):
    return f"{(a / b - 1) * 100:+.1f}% vs previous period" if b else None


c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Net Revenue", money(net), pct(net, p_net))
c2.metric("Orders", f"{orders:,}", pct(orders, p_orders))
c3.metric("Active Customers", f"{custs:,}", pct(custs, p_custs))
c4.metric("Avg Order Value", f"£{aov:,.0f}", pct(aov, p_aov))
c5.metric("Return Rate", f"{rrate:.1f}%", f"{rrate - RETURN_TARGET:+.1f} pts vs {RETURN_TARGET:.0f}% target",
          delta_color="inverse")

# ---------- automated insight ----------
st.subheader("💡 Automated insight")
sales = f[~f["Is_Return"]]
by_country = sales.groupby("Country")["Revenue"].sum().sort_values(ascending=False)
by_group = sales.groupby("Product_Group")["Revenue"].sum().sort_values(ascending=False)
st.success(f"🏆 **Top country:** {by_country.index[0]} brings in {money(by_country.iloc[0])} "
           f"({by_country.iloc[0] / by_country.sum() * 100:.1f}% of sales). "
           f"Best product group: **{by_group.index[0]}** ({by_group.iloc[0] / by_group.sum() * 100:.1f}%).")
if rrate > RETURN_TARGET:
    ret = f[f["Is_Return"]].groupby("Product_Group")["Revenue"].sum().abs().sort_values(ascending=False)
    worst = ret.index[0] if len(ret) else "n/a"
    st.warning(f"⚠️ **Action needed:** return rate is {rrate:.1f}%, above my {RETURN_TARGET:.0f}% target. "
               f"Most returned value is in **{worst}**, so check quality and descriptions there.")
else:
    st.info(f"✅ Return rate is {rrate:.1f}%, inside the {RETURN_TARGET:.0f}% target.")

# ---------- charts ----------
a, b = st.columns(2)
monthly = sales.groupby([pd.Grouper(key="Date", freq="MS"), "Product_Group"])["Revenue"].sum().reset_index()
fig1 = px.line(monthly, x="Date", y="Revenue", color="Product_Group", markers=True,
               title="Trend: monthly revenue by product group")
fig1.update_layout(yaxis_title="Revenue (£)", hovermode="x unified")
a.plotly_chart(fig1, width="stretch")

top = by_country.head(10).reset_index()
fig2 = px.bar(top, x="Revenue", y="Country", orientation="h", title="Comparison: top 10 countries by revenue",
              color="Revenue", color_continuous_scale="Greens")
fig2.update_layout(yaxis={"categoryorder": "total ascending"}, coloraxis_showscale=False, xaxis_title="Revenue (£)")
b.plotly_chart(fig2, width="stretch")

c, d = st.columns(2)
rel = sales.groupby("Country").agg(Revenue=("Revenue", "sum"), Orders=("Invoice", "nunique")).reset_index()
rel["AOV"] = rel["Revenue"] / rel["Orders"]
rel = rel[rel["Country"] != "United Kingdom"]  # UK is so big it squashes the chart
fig3 = px.scatter(rel, x="Orders", y="AOV", size="Revenue", hover_name="Country", log_x=True,
                  trendline="ols" if len(rel) > 2 else None,
                  title="Relationship: orders vs avg order value (non-UK countries)")
fig3.update_layout(yaxis_title="Avg order value (£)")
c.plotly_chart(fig3, width="stretch")

sun = sales[sales["Country"].isin(by_country.head(8).index)]
fig4 = px.sunburst(sun, path=["Country", "Product_Group"], values="Revenue",
                   title="Drilldown: country > product group (top 8 countries)")
d.plotly_chart(fig4, width="stretch")

# ---------- scorecard + download ----------
st.subheader("🏢 Country scorecard")
sc = sales.groupby("Country").agg(Revenue=("Revenue", "sum"), Orders=("Invoice", "nunique"),
                                  Customers=("Customer_ID", "nunique")).reset_index()
sc = sc.sort_values("Revenue", ascending=False).head(15)
st.dataframe(sc, hide_index=True, width="stretch",
             column_config={"Revenue": st.column_config.ProgressColumn("Revenue (£)", format="£%.0f",
                                                                      min_value=0, max_value=float(sc["Revenue"].max()))})

st.download_button("⬇️ Download filtered data (CSV)", f.to_csv(index=False).encode("utf-8"),
                   file_name="filtered_retail_data.csv", mime="text/csv")
