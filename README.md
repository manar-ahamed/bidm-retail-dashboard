# Saudi Retail Spending Executive BI Dashboard

My Assignment 3 for Business Intelligence & Data Mining: an interactive executive dashboard built with Streamlit and Plotly.

**Live app:** https://bidm-retail-dashboard.streamlit.app/

![Dashboard overview](docs/dashboard-overview.png)

## What it does
I wanted one page a manager could open and understand in 30 seconds.

- **4 sidebar filters:** week range, sector group, sector, quarter. If the filters match nothing, the app shows a warning instead of crashing.
- **5 KPI cards:** total sales, transactions, average ticket and average weekly sales with deltas against the previous period of the same length, plus year-on-year growth with a 10% target.
- **4 interactive Plotly charts:** monthly sales trend by sector group, top sectors comparison, transactions vs average ticket with an OLS trendline (relationship), and a sector group > sector sunburst (drilldown).
- **Automated insight box** that names the top sector and sector group, and raises a warning when year-on-year growth is below the target.
- **Sector scorecard** table with progress bars.
- **Download button** for the filtered data as CSV.

## Data
I used the weekly **Point of Sale Transactions by Sector and City** data from the Saudi Central Bank (SAMA), published on the KAPSARC open data portal. It is real card-terminal (POS) spending across Saudi Arabia, from May 2020 to July 2025.

- Provider: Saudi Central Bank (SAMA), via KAPSARC Data Portal
- Source: https://data.kapsarc.org/explore/dataset/point-of-sale-transactions-by-sector-and-city/
- Licence: Public Domain, as stated on the dataset page
- Original SAMA page: http://www.sama.gov.sa/en-US/Indices/Pages/POS.aspx

I wanted something different from the usual Kaggle retail files, and I couldn't find an open Egyptian retail dataset, so I used this Saudi one.

What I did to clean it (`scripts/prepare_data.py`):
1. The file has four measures in one column, so I kept the two absolute ones (value in thousand SAR and number of transactions in thousands) and dropped the "Change %" rows.
2. In the raw file the sector rows and the city rows are never crossed (sector rows are national, city rows only have the total). I used the sector rows because they give a long history.
3. Removed the "Total" rows so nothing is counted twice, and pivoted to one row per week and sector (4,590 rows, 17 sectors, 270 weeks).
4. Converted to SAR billions and millions of transactions.
5. The data has no category above sector, so I made 4 **sector groups** myself (Essentials, Dining & Leisure, Home & Electronics, Other). These groups are my own simplification, not part of the original data.

## Project structure
```
app.py                     main dashboard
data/sama_pos_clean.csv    cleaned data (loaded with a relative path + @st.cache_data)
scripts/prepare_data.py    how I cleaned the raw file
.streamlit/config.toml     custom green theme
requirements.txt
docs/                      screenshots
```

## Run it locally
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```

## Findings
- Sales over the last 12 months in the data are about SAR 698 billion, up about 9% on the year before, just under my 10% target.
- Average ticket is only about SAR 63 and went down while the number of transactions went up, so people are paying by card for smaller purchases.
- "Other" is the biggest line but it is a catch-all, so the insight box skips it. Beverage and Food and Restaurants & Cafés are the biggest named sectors.
- The last month (July 2025) has only one week of data, which is why the trend line drops at the end.

## Limitations
This is aggregated data per week and sector, not individual invoices, so there are no customers or products. I used transactions and average ticket instead. It only covers card payments at POS terminals, so cash is missing. The data has no cost or profit column.
