# Retail Executive BI Dashboard

My Assignment 3 for Business Intelligence & Data Mining: an interactive executive dashboard built with Streamlit and Plotly.

**Live app:** _add your Streamlit Community Cloud URL here after deploying_

![Dashboard overview](docs/dashboard-overview.png)

## What it does
I wanted one page a manager could open and understand in 30 seconds.

- **4 sidebar filters:** date range, country, product group, customer type. If the filters match nothing, the app shows a warning instead of crashing.
- **5 KPI cards** with deltas against the previous period of the same length: net revenue, orders, active customers, average order value and return rate (with a 4% target).
- **4 interactive Plotly charts:** monthly revenue trend, top countries comparison, orders vs average order value with an OLS trendline (relationship), and a country > product group sunburst (drilldown).
- **Automated insight box** that names the top country and product group, and raises a warning when the return rate goes above target.
- **Country scorecard** table with progress bars.
- **Download button** for the filtered data as CSV.

## Data
I used the **Online Retail II** dataset from the UCI Machine Learning Repository: real transactions of a UK-based online gift shop between December 2009 and December 2011, mostly sold to wholesalers.

- Source: https://archive.ics.uci.edu/dataset/502/online+retail+ii
- Licence: Creative Commons Attribution 4.0 (CC BY 4.0)
- Citation: Chen, D. (2012). Online Retail II [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C5CG6D

I couldn't find an open Egyptian retail dataset, so I used this one. Revenue is in British pounds (£).

What I did to clean it (`scripts/prepare_data.py`):
1. Combined the two Excel sheets and dropped duplicate lines.
2. Removed non-product rows (postage, bank charges, manual adjustments) and rows with price <= 0.
3. Marked invoices starting with "C" as returns.
4. The dataset has no category column, so I made 5 simple **product groups from keywords** in the product description (anything else is "Other"). These groups are my own simplification, not part of the original data.
5. Grouped to one row per invoice and product group so the file is ~14 MB and fits on GitHub.

## Project structure
```
app.py                    main dashboard
data/online_retail_clean.csv   cleaned data (loaded with a relative path + @st.cache_data)
scripts/prepare_data.py   how I cleaned the raw Excel file
.streamlit/config.toml    custom green theme
requirements.txt
docs/                     screenshots
```

## Run it locally
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```

## Findings
- The UK is about 85% of sales in the last 12 months, so the other countries look tiny next to it. I excluded the UK from the scatter plot for that reason.
- Return rate is around 4.8%, a bit above my 4% target, and most returned value is in gifts, cards and party items.
- Revenue peaks every November before Christmas. The last month in the data (December 2011) is incomplete, which is why the trend drops at the end.

## Limitations
The data has no cost or profit column, so I used revenue and return rate instead of margin. Product groups come from keywords, so some items may sit in the wrong group.
