"""Executive BI dashboard for the SAMA weekly point-of-sale data (BIDM Assignment 3)."""
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

# relative path so it also works on Streamlit Cloud (Linux)
DATA = Path(__file__).parent / "data" / "sama_pos_clean.csv"
GROWTH_TARGET = 10.0  # I picked 10% year-on-year growth in spending as my target

st.set_page_config(page_title="Saudi POS Executive Dashboard", page_icon="📊", layout="wide")


@st.cache_data
def load_data() -> pd.DataFrame:
    # cache so the csv is only read once, not on every click
    return pd.read_csv(DATA, parse_dates=["Date"])


def money(x: float) -> str:
    if abs(x) >= 100:
        return f"SAR {x:,.0f}bn"
    return f"SAR {x:,.1f}bn" if abs(x) >= 1 else f"SAR {x * 1e3:,.0f}m"


df = load_data()

# ---------- sidebar filters ----------
st.sidebar.header("🔎 Filters")
dmin, dmax = df["Date"].min().date(), df["Date"].max().date()
default_start = max(dmin, (pd.Timestamp(dmax) - pd.DateOffset(years=1) + pd.Timedelta(days=1)).date())
date_range = st.sidebar.date_input("Week range", (default_start, dmax), min_value=dmin, max_value=dmax)
groups_all = sorted(df["Sector_Group"].unique())
groups = st.sidebar.multiselect("Sector group", groups_all, default=groups_all)
sectors_all = df.groupby("Sector")["Sales_bn"].sum().sort_values(ascending=False).index.tolist()
sectors = st.sidebar.multiselect("Sector", sectors_all, default=sectors_all)
quarters_all = sorted(df["Quarter"].unique())
quarters = st.sidebar.multiselect("Quarter", quarters_all, default=quarters_all)
st.sidebar.caption("Sales are in Saudi riyals (SAR). Weeks start on Sunday.")

if not (isinstance(date_range, tuple) and len(date_range) == 2):
    st.info("Please choose both a start date and an end date.")
    st.stop()

start, end = pd.Timestamp(date_range[0]), pd.Timestamp(date_range[1])
mask_other = df["Sector_Group"].isin(groups) & df["Sector"].isin(sectors) & df["Quarter"].isin(quarters)
f = df[mask_other & df["Date"].between(start, end)]

st.title("📊 Saudi POS Executive Dashboard")
st.caption("SAMA (Saudi Central Bank) weekly point-of-sale transactions by sector, May 2020 - July 2025")

# empty-state handling so the user never sees a traceback
if f.empty:
    st.warning("No data for these filters. Try a wider date range or select more sectors / groups.")
    st.stop()

# previous period of the same length, used for the deltas
span = end - start
prev = df[mask_other & df["Date"].between(start - span - pd.Timedelta(days=1), start - pd.Timedelta(days=1))]
# same weeks one year earlier, used for the growth KPI
last_year = df[mask_other & df["Date"].between(start - pd.DateOffset(years=1), end - pd.DateOffset(years=1))]


def kpis(d: pd.DataFrame):
    sales = d["Sales_bn"].sum()
    txns = d["Transactions_m"].sum()
    weeks = d["Date"].nunique()
    ticket = sales * 1000 / txns if txns else 0.0  # SAR per transaction
    weekly = sales / weeks if weeks else 0.0
    return sales, txns, ticket, weekly


sales_t, txns, ticket, weekly = kpis(f)
p_sales, p_txns, p_ticket, p_weekly = kpis(prev)
ly_sales = last_year["Sales_bn"].sum()
growth = (sales_t / ly_sales - 1) * 100 if ly_sales else None


def pct(a, b):
    return f"{(a / b - 1) * 100:+.1f}% vs previous period" if b else None


c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Total Sales", money(sales_t), pct(sales_t, p_sales))
c2.metric("Transactions", f"{txns:,.0f}m", pct(txns, p_txns))
c3.metric("Avg Ticket", f"SAR {ticket:,.0f}", pct(ticket, p_ticket))
c4.metric("Avg Weekly Sales", money(weekly), pct(weekly, p_weekly))
if growth is None:
    c5.metric("YoY Growth", "n/a", "no data a year earlier")
else:
    c5.metric("YoY Growth", f"{growth:.1f}%", f"{growth - GROWTH_TARGET:+.1f} pts vs {GROWTH_TARGET:.0f}% target")

# ---------- automated insight ----------
st.subheader("💡 Automated insight")
by_sector = f.groupby("Sector")["Sales_bn"].sum().sort_values(ascending=False)
named = by_sector.drop(["Other"], errors="ignore")  # "Other" is a catch-all, so it can't be the top sector
if named.empty:
    named = by_sector
by_group = f.groupby("Sector_Group")["Sales_bn"].sum().sort_values(ascending=False)
st.success(f"🏆 **Top sector:** {named.index[0]} brings in {money(named.iloc[0])} "
           f"({named.iloc[0] / by_sector.sum() * 100:.1f}% of spending). "
           f"Biggest sector group: **{by_group.index[0]}** ({by_group.iloc[0] / by_group.sum() * 100:.1f}%).")
if growth is None:
    st.info("There is no data for the same weeks a year earlier, so I can't calculate growth for this range.")
elif growth < GROWTH_TARGET:
    yoy = (f.groupby("Sector")["Sales_bn"].sum() / last_year.groupby("Sector")["Sales_bn"].sum() - 1).dropna()
    weakest = yoy.idxmin() if len(yoy) else "n/a"
    st.warning(f"⚠️ **Action needed:** spending grew {growth:.1f}% year on year, below my {GROWTH_TARGET:.0f}% target. "
               f"The weakest sector is **{weakest}**, so look at what is slowing it down.")
else:
    st.info(f"✅ Spending grew {growth:.1f}% year on year, above the {GROWTH_TARGET:.0f}% target.")

# ---------- charts ----------
a, b = st.columns(2)
monthly = f.groupby([pd.Grouper(key="Date", freq="MS"), "Sector_Group"])["Sales_bn"].sum().reset_index()
fig1 = px.line(monthly, x="Date", y="Sales_bn", color="Sector_Group", markers=True,
               title="Trend: monthly sales by sector group")
fig1.update_layout(yaxis_title="Sales (SAR bn)", hovermode="x unified")
a.plotly_chart(fig1, width="stretch")

top = by_sector.head(10).reset_index()
fig2 = px.bar(top, x="Sales_bn", y="Sector", orientation="h", title="Comparison: top 10 sectors by sales",
              color="Sales_bn", color_continuous_scale="Greens")
fig2.update_layout(yaxis={"categoryorder": "total ascending"}, coloraxis_showscale=False, xaxis_title="Sales (SAR bn)")
b.plotly_chart(fig2, width="stretch")

c, d = st.columns(2)
rel = f.groupby("Sector").agg(Sales_bn=("Sales_bn", "sum"), Transactions_m=("Transactions_m", "sum")).reset_index()
rel["Ticket"] = rel["Sales_bn"] * 1000 / rel["Transactions_m"]
fig3 = px.scatter(rel, x="Transactions_m", y="Ticket", size="Sales_bn", hover_name="Sector", log_x=True,
                  trendline="ols" if len(rel) > 2 else None, trendline_options={"log_x": True},
                  title="Relationship: transactions vs avg ticket (by sector)")
fig3.update_layout(xaxis_title="Transactions (millions)", yaxis_title="Avg ticket (SAR)")
c.plotly_chart(fig3, width="stretch")

fig4 = px.sunburst(f, path=["Sector_Group", "Sector"], values="Sales_bn",
                   title="Drilldown: sector group > sector")
d.plotly_chart(fig4, width="stretch")

# ---------- scorecard + download ----------
st.subheader("🏢 Sector scorecard")
sc = f.groupby("Sector").agg(Sales_bn=("Sales_bn", "sum"), Transactions_m=("Transactions_m", "sum")).reset_index()
sc["Avg_Ticket"] = sc["Sales_bn"] * 1000 / sc["Transactions_m"]
sc = sc.sort_values("Sales_bn", ascending=False).head(15)
st.dataframe(sc, hide_index=True, width="stretch",
             column_config={"Sales_bn": st.column_config.ProgressColumn("Sales (SAR bn)", format="%.1f",
                                                                        min_value=0, max_value=float(sc["Sales_bn"].max())),
                            "Transactions_m": st.column_config.NumberColumn("Transactions (m)", format="%.0f"),
                            "Avg_Ticket": st.column_config.NumberColumn("Avg ticket (SAR)", format="%.0f")})

st.download_button("⬇️ Download filtered data (CSV)", f.to_csv(index=False).encode("utf-8"),
                   file_name="filtered_pos_data.csv", mime="text/csv")
