
import streamlit as st
import pandas as pd
import requests
import plotly.graph_objects as go
from datetime import datetime

# =========================================================
# INDIA ECONOMIC DASHBOARD - PART 1
# GROWTH AND INFLATION
# =========================================================

st.set_page_config(
    page_title="India Economic Dashboard",
    page_icon="🇮🇳",
    layout="wide"
)

# =========================================================
# DESIGN / STYLING
# =========================================================

st.markdown("""
<style>
    .block-container {
        padding-top: 1.5rem;
        padding-bottom: 1rem;
        padding-left: 3.5rem;
        padding-right: 3.5rem;
    }

    h1 {
        color: #174A7E !important;
        font-size: 32px !important;
        font-weight: 700 !important;
        margin-bottom: 1.2rem !important;
    }

    h3 {
        font-size: 19px !important;
        color: #1F2937 !important;
        margin-bottom: 0.2rem !important;
    }

    div[data-testid="stPlotlyChart"] {
        margin-top: -10px;
        margin-bottom: -10px;
    }

    .latest-value {
        color: #174A7E;
        font-size: 13px;
        font-weight: bold;
        text-align: right;
    }

    .source-text {
        color: #53677D;
        font-size: 11px;
    }

    .section-divider {
        border-top: 1px solid #D9D9D9;
        margin-top: 15px;
        margin-bottom: 20px;
    }
</style>
""", unsafe_allow_html=True)


# =========================================================
# DASHBOARD SETTINGS
# =========================================================

COUNTRY_CODE = "IND"

MIN_YEAR = 2000
MAX_YEAR = 2026

WORLD_BANK_API = "https://api.worldbank.org/v2"


# =========================================================
# INDICATORS
# =========================================================

INDICATORS = {
    "GDP Growth": {
        "code": "NY.GDP.MKTP.KD.ZG",
        "title": "Real GDP growth",
        "subtitle": "Year over year, %",
        "source": "World Bank · World Development Indicators",
        "color": "#4A83D8"
    },

    "Inflation": {
        "code": "FP.CPI.TOTL.ZG",
        "title": "Headline inflation",
        "subtitle": "Year over year, %",
        "source": "World Bank · World Development Indicators",
        "color": "#4A83D8"
    },

    "Industry Growth": {
        "code": "NV.IND.TOTL.KD.ZG",
        "title": "Industrial value-added growth",
        "subtitle": "Year over year, %",
        "source": "World Bank · World Development Indicators",
        "color": "#4A83D8"
    },

    "Manufacturing Growth": {
        "code": "NV.IND.MANF.KD.ZG",
        "title": "Manufacturing value-added growth",
        "subtitle": "Year over year, %",
        "source": "World Bank · World Development Indicators",
        "color": "#4A83D8"
    }
}


# =========================================================
# DATA FETCHING
# =========================================================

@st.cache_data(ttl=86400)
def fetch_indicator(indicator_code):

    url = (
        f"{WORLD_BANK_API}/country/{COUNTRY_CODE}/indicator/"
        f"{indicator_code}"
    )

    params = {
        "format": "json",
        "date": f"{MIN_YEAR}:{MAX_YEAR}",
        "per_page": 1000
    }

    response = requests.get(
        url,
        params=params,
        timeout=30
    )

    response.raise_for_status()

    result = response.json()

    if len(result) < 2 or result[1] is None:
        raise ValueError("No data returned by the World Bank API")

    records = []

    for item in result[1]:

        if item.get("value") is not None:

            records.append({
                "Year": int(item["date"]),
                "Value": float(item["value"])
            })

    df = pd.DataFrame(records)

    if not df.empty:
        df = df.sort_values("Year")

    return df


@st.cache_data(ttl=86400)
def load_all_data():

    results = {}
    errors = {}

    for name, info in INDICATORS.items():

        try:

            results[name] = fetch_indicator(info["code"])

        except Exception as error:

            results[name] = pd.DataFrame(
                columns=["Year", "Value"]
            )

            errors[name] = str(error)

    return results, errors


# =========================================================
# HEADER
# =========================================================

st.title("India · Growth and inflation")


# =========================================================
# YEAR SELECTION
# =========================================================

year_options = list(range(MIN_YEAR, MAX_YEAR + 1))

col_start, col_end, col_refresh = st.columns([1, 1, 1.3])

with col_start:

    start_year = st.selectbox(
        "Start year",
        year_options,
        index=0
    )

with col_end:

    end_year = st.selectbox(
        "End year",
        year_options,
        index=len(year_options) - 1
    )

with col_refresh:

    st.write("")
    st.write("")

    refresh_clicked = st.button(
        "🔄 Refresh data",
        use_container_width=True
    )


# Check selected year range
if start_year > end_year:

    st.error("Start year cannot be greater than end year.")

    st.stop()


# =========================================================
# REFRESH BUTTON
# =========================================================

if refresh_clicked:

    st.cache_data.clear()

    st.rerun()


# =========================================================
# DASHBOARD INFORMATION
# =========================================================

refresh_time = datetime.now().strftime(
    "%d %b %Y · %H:%M:%S"
)

st.caption(
    f"Selected period: {start_year}–{end_year}  |  "
    f"Dashboard refresh: {refresh_time}  |  "
    f"Source: World Bank · World Development Indicators"
)

st.caption(
    "Latest observation dates may differ between indicators "
    "depending on when the source publishes its data."
)

st.markdown(
    '<div class="section-divider"></div>',
    unsafe_allow_html=True
)


# =========================================================
# LOAD DATA
# =========================================================

with st.spinner("Loading India's historical economic data..."):

    data, errors = load_all_data()


# =========================================================
# CHART FUNCTION
# =========================================================

def draw_chart(indicator_name):

    info = INDICATORS[indicator_name]

    df = data[indicator_name].copy()

    # Filter data to selected period
    df = df[
        (df["Year"] >= start_year) &
        (df["Year"] <= end_year)
    ]

    st.markdown(
        f"### {info['title']}"
    )

    st.caption(info["subtitle"])

    # Display error if data unavailable
    if df.empty:

        if indicator_name in errors:

            st.error(
                f"Data retrieval failed: {errors[indicator_name]}"
            )

        else:

            st.warning(
                f"No observations available between "
                f"{start_year} and {end_year}."
            )

        return

    # -----------------------------------------------------
    # X-AXIS TICK VALUES
    # -----------------------------------------------------

    # Every 5 years
    tickvals = list(
        range(start_year, end_year + 1, 5)
    )

    # Always add selected end year
    if end_year not in tickvals:
        tickvals.append(end_year)

    # Explicitly include 2025 and 2026 if they fall
    # inside the selected period
    if start_year <= 2025 <= end_year:
        tickvals.append(2025)

    if start_year <= 2026 <= end_year:
        tickvals.append(2026)

    # Remove duplicates and sort
    tickvals = sorted(set(tickvals))


    # -----------------------------------------------------
    # CREATE CHART
    # -----------------------------------------------------

    fig = go.Figure()

    fig.add_trace(
        go.Scatter(
            x=df["Year"],
            y=df["Value"],
            mode="lines",
            line=dict(
                color=info["color"],
                width=2
            ),
            hovertemplate=(
                "Year: %{x}<br>"
                "Value: %{y:.2f}%"
                "<extra></extra>"
            )
        )
    )


    # -----------------------------------------------------
    # CHART FORMAT
    # -----------------------------------------------------

    fig.update_layout(
        height=235,

        margin=dict(
            l=35,
            r=10,
            t=5,
            b=25
        ),

        plot_bgcolor="white",
        paper_bgcolor="white",

        showlegend=False,
        hovermode="x",

        font=dict(
            family="Arial",
            size=11,
            color="#555555"
        ),

        xaxis=dict(
            title=None,

            showgrid=False,

            tickmode="array",

            tickvals=tickvals,

            ticktext=[
                str(year) for year in tickvals
            ],

            tickfont=dict(size=10),

            linecolor="#CCCCCC",

            range=[
                start_year,
                end_year
            ],

            fixedrange=False
        ),

        yaxis=dict(
            title=None,

            showgrid=True,

            gridcolor="#D9D9D9",

            zeroline=True,

            zerolinecolor="#AAAAAA",

            tickfont=dict(size=10)
        )
    )


    # -----------------------------------------------------
    # DISPLAY CHART
    # -----------------------------------------------------

    st.plotly_chart(
        fig,
        use_container_width=True,
        config={
            "displayModeBar": False
        }
    )


    # -----------------------------------------------------
    # LATEST OBSERVATION IN SELECTED PERIOD
    # -----------------------------------------------------

    latest = df.iloc[-1]

    st.markdown(
        f"""
        <div class="latest-value">
            {latest['Value']:.1f} · {int(latest['Year'])}
        </div>
        """,
        unsafe_allow_html=True
    )


    # -----------------------------------------------------
    # SOURCE
    # -----------------------------------------------------

    st.caption(
        f"Source: {info['source']} | "
        f"Indicator: {info['code']}"
    )


# =========================================================
# DASHBOARD LAYOUT - 2 x 2
# =========================================================

col1, col2 = st.columns(2, gap="medium")

with col1:

    draw_chart("GDP Growth")

with col2:

    draw_chart("Inflation")


col3, col4 = st.columns(2, gap="medium")

with col3:

    draw_chart("Industry Growth")

with col4:

    draw_chart("Manufacturing Growth")


# =========================================================
# HISTORICAL DATA TABLE
# =========================================================

st.markdown(
    '<div class="section-divider"></div>',
    unsafe_allow_html=True
)

st.markdown("### Historical data")

selected_indicator = st.selectbox(
    "Select indicator",
    list(INDICATORS.keys()),
    key="historical_indicator"
)

historical_df = data[selected_indicator].copy()

historical_df = historical_df[
    (historical_df["Year"] >= start_year) &
    (historical_df["Year"] <= end_year)
]

historical_df = historical_df.sort_values(
    "Year",
    ascending=False
)

if not historical_df.empty:

    st.dataframe(
        historical_df,
        use_container_width=True,
        hide_index=True,
        height=250
    )

    st.download_button(
        "Download historical data",
        data=historical_df.to_csv(index=False),
        file_name=f"India_{selected_indicator}.csv",
        mime="text/csv"
    )

else:

    st.info("No data available for the selected period.")


# =========================================================
# SOURCES AND METHODOLOGY
# =========================================================

st.markdown(
    '<div class="section-divider"></div>',
    unsafe_allow_html=True
)

st.markdown("### Sources and methodology")

st.caption("""
Country: India | Historical period: 2000–2026, subject to data availability.

GDP growth: Annual real GDP growth rate.

Inflation: Annual consumer price inflation.

Industry growth: Annual growth in industry value added, including construction.

Manufacturing growth: Annual growth in manufacturing value added.

Source: World Bank World Development Indicators.

Data are retrieved through the official World Bank API.
No missing observations are interpolated or artificially generated.
""")

st.markdown("""
**Official indicator links**

- [GDP Growth](https://data.worldbank.org/indicator/NY.GDP.MKTP.KD.ZG?locations=IN)
- [Inflation](https://data.worldbank.org/indicator/FP.CPI.TOTL.ZG?locations=IN)
- [Industry Growth](https://data.worldbank.org/indicator/NV.IND.TOTL.KD.ZG?locations=IN)
- [Manufacturing Growth](https://data.worldbank.org/indicator/NV.IND.MANF.KD.ZG?locations=IN)
""")

st.markdown("---")

st.caption(
    "India Economic Dashboard · International Finance Project"
)

# =========================================================
# PART 2 - INDIA
# INTEREST RATES AND MONETARY CONDITIONS
# OFFICIAL RBI DATA
# =========================================================

import re
from datetime import datetime

from bs4 import BeautifulSoup


st.markdown("---")

st.title("India · Interest rates and monetary conditions")

st.caption(
    "Source: Reserve Bank of India · Major Monetary Policy Rates "
    "and Reserve Requirements"
)


# =========================================================
# OFFICIAL RBI SOURCE
# =========================================================

RBI_RATE_SOURCE = (
    "https://www.rbi.org.in/scripts/PublicationsView.aspx?Id=23865"
)

RBI_SOURCE_NAME = (
    "Reserve Bank of India · Table 40"
)


# =========================================================
# INDICATORS
# =========================================================

RBI_INDICATORS = {

    "Repo Rate": {
        "title": "Central bank policy repo rate",
        "subtitle": "Percent",
        "column_index": 2,
        "color": "#4A83D8"
    },

    "Reverse Repo Rate": {
        "title": "Reverse repo rate",
        "subtitle": "Percent",
        "column_index": 3,
        "color": "#4A83D8"
    },

    "CRR": {
        "title": "Cash reserve ratio (CRR)",
        "subtitle": "Percent of banks' net demand and time liabilities",
        "column_index": 6,
        "color": "#4A83D8"
    },

    "SLR": {
        "title": "Statutory liquidity ratio (SLR)",
        "subtitle": "Percent of banks' net demand and time liabilities",
        "column_index": 7,
        "color": "#4A83D8"
    }
}


# =========================================================
# FETCH AND PARSE RBI TABLE
# =========================================================

@st.cache_data(ttl=43200)
def fetch_rbi_rates():

    response = requests.get(
        RBI_RATE_SOURCE,
        timeout=(20, 60),
        headers={
            "User-Agent": "Mozilla/5.0 IndiaEconomicDashboard"
        }
    )

    response.raise_for_status()

    soup = BeautifulSoup(
        response.text,
        "html.parser"
    )

    # Find the table containing RBI's effective-date history
    target_table = None

    for table in soup.find_all("table"):

        table_text = table.get_text(
            " ",
            strip=True
        ).lower()

        if (
            "effective date" in table_text
            and "repo" in table_text
            and "cash reserve ratio" in table_text
        ):

            target_table = table
            break

    if target_table is None:

        raise ValueError(
            "Could not locate RBI Table 40 on the official website."
        )


    # -----------------------------------------------------
    # PARSE DATA ROWS
    # -----------------------------------------------------

    parsed_rows = []

    date_pattern = re.compile(
        r"^\d{1,2}[-/]\d{1,2}[-/]\d{4}$"
    )

    for row in target_table.find_all("tr"):

        cells = [
            cell.get_text(" ", strip=True)
            for cell in row.find_all(["td", "th"])
        ]

        if len(cells) < 8:

            continue

        date_text = cells[0].strip()

        if not date_pattern.match(date_text):

            continue

        try:

            effective_date = pd.to_datetime(
                date_text,
                dayfirst=True,
                errors="coerce"
            )

        except Exception:

            continue

        if pd.isna(effective_date):

            continue


        parsed_rows.append({
            "Date": effective_date,
            "Bank Rate": cells[1],
            "Repo Rate": cells[2],
            "Reverse Repo Rate": cells[3],
            "SDF": cells[4],
            "MSF": cells[5],
            "CRR": cells[6],
            "SLR": cells[7]
        })


    if not parsed_rows:

        raise ValueError(
            "RBI source was accessed, but no historical rows "
            "could be parsed."
        )


    raw_df = pd.DataFrame(parsed_rows)

    raw_df = raw_df.sort_values(
        "Date"
    ).reset_index(drop=True)


    # -----------------------------------------------------
    # CONVERT VALUES
    # -----------------------------------------------------

    rate_columns = [
        "Bank Rate",
        "Repo Rate",
        "Reverse Repo Rate",
        "SDF",
        "MSF",
        "CRR",
        "SLR"
    ]

    for column in rate_columns:

        raw_df[column] = (
            raw_df[column]
            .replace("-", pd.NA)
            .replace("", pd.NA)
            .astype("string")
            .str.replace(",", "", regex=False)
        )

        raw_df[column] = pd.to_numeric(
            raw_df[column],
            errors="coerce"
        )


    # RBI uses "-" to indicate no change.
    # Forward-fill each rate to create its effective historical level.
    for column in rate_columns:

        raw_df[column] = raw_df[column].ffill()


    return raw_df


# =========================================================
# LOAD RBI DATA
# =========================================================

try:

    rbi_rates_df = fetch_rbi_rates()

    rbi_data_error = None

except Exception as error:

    rbi_rates_df = pd.DataFrame()

    rbi_data_error = str(error)


# =========================================================
# REFRESH BUTTON
# =========================================================

rbi_refresh_col1, rbi_refresh_col2 = st.columns(
    [1, 4]
)

with rbi_refresh_col1:

    rbi_refresh_clicked = st.button(
        "🔄 Refresh RBI data",
        key="rbi_part2_refresh"
    )

if rbi_refresh_clicked:

    st.cache_data.clear()

    st.rerun()


# =========================================================
# SOURCE STATUS
# =========================================================

if rbi_data_error:

    st.error(
        "RBI data could not be retrieved automatically."
    )

    st.caption(
        f"Technical details: {rbi_data_error}"
    )

    st.markdown(
        f"[Open the official RBI source]({RBI_RATE_SOURCE})"
    )

else:

    latest_source_date = (
        rbi_rates_df["Date"].max()
    )

    st.caption(
        f"RBI source accessed successfully | "
        f"Latest effective date in source table: "
        f"{latest_source_date.strftime('%d %b %Y')}"
    )


# =========================================================
# CHART FUNCTION
# =========================================================

def draw_rbi_chart(indicator_name):

    info = RBI_INDICATORS[indicator_name]

    st.markdown(
        f"### {info['title']}"
    )

    st.caption(
        info["subtitle"]
    )


    if rbi_data_error:

        st.error(
            "Unable to load the RBI historical rate table."
        )

        return


    column_name = indicator_name

    df = rbi_rates_df[
        ["Date", column_name]
    ].copy()

    df = df.rename(
        columns={
            column_name: "Value"
        }
    )

    df = df.dropna(
        subset=["Value"]
    )


    if df.empty:

        st.warning(
            "No observations available for this series."
        )

        return


    # -----------------------------------------------------
    # FILTER TO SELECTED YEARS
    # -----------------------------------------------------

    start_date = pd.Timestamp(
        f"{start_year}-01-01"
    )

    end_date = pd.Timestamp(
        f"{end_year}-12-31"
    )


    # Include the latest observation before selected start year
    # to establish the correct starting level on the chart.
    previous_df = df[
        df["Date"] < start_date
    ]

    selected_df = df[
        (df["Date"] >= start_date) &
        (df["Date"] <= end_date)
    ]


    if not previous_df.empty:

        baseline = previous_df.iloc[-1:]

        chart_df = pd.concat(
            [baseline, selected_df]
        ).drop_duplicates(
            subset=["Date"]
        )

    else:

        chart_df = selected_df.copy()


    if chart_df.empty:

        st.warning(
            f"No RBI observations available between "
            f"{start_year} and {end_year}."
        )

        return


    # -----------------------------------------------------
    # YEAR TICKS
    # -----------------------------------------------------

    tickvals = list(
        range(start_year, end_year + 1, 5)
    )

    if end_year not in tickvals:

        tickvals.append(end_year)

    if start_year <= 2025 <= end_year:

        tickvals.append(2025)

    if start_year <= 2026 <= end_year:

        tickvals.append(2026)

    tickvals = sorted(
        set(tickvals)
    )


    # -----------------------------------------------------
    # CREATE CHART
    # -----------------------------------------------------

    fig = go.Figure()

    fig.add_trace(
        go.Scatter(
            x=chart_df["Date"],
            y=chart_df["Value"],
            mode="lines",
            line=dict(
                color=info["color"],
                width=2,
                shape="hv"
            ),
            hovertemplate=(
                "Effective date: %{x|%d %b %Y}<br>"
                "Rate: %{y:.2f}%"
                "<extra></extra>"
            )
        )
    )


    # -----------------------------------------------------
    # LAYOUT
    # -----------------------------------------------------

    fig.update_layout(

        height=230,

        margin=dict(
            l=35,
            r=10,
            t=5,
            b=25
        ),

        plot_bgcolor="white",
        paper_bgcolor="white",

        showlegend=False,

        hovermode="x",

        font=dict(
            family="Arial",
            size=10,
            color="#555555"
        ),

        xaxis=dict(
            title=None,
            showgrid=False,
            tickmode="array",
            tickvals=[
                pd.Timestamp(f"{year}-01-01")
                for year in tickvals
            ],
            ticktext=[
                str(year)
                for year in tickvals
            ],
            tickfont=dict(size=9),
            linecolor="#CCCCCC",
            range=[
                start_date,
                end_date
            ]
        ),

        yaxis=dict(
            title=None,
            showgrid=True,
            gridcolor="#D9D9D9",
            zeroline=False,
            tickfont=dict(size=9)
        )
    )


    # -----------------------------------------------------
    # DISPLAY
    # -----------------------------------------------------

    st.plotly_chart(
        fig,
        use_container_width=True,
        config={
            "displayModeBar": False
        }
    )


    # -----------------------------------------------------
    # LATEST OBSERVATION
    # -----------------------------------------------------

    latest = df.iloc[-1]

    latest_date = latest["Date"]

    latest_value = latest["Value"]


    st.markdown(
        f"""
        <div class="latest-value">
            {latest_value:.2f}% ·
            {latest_date.strftime('%d %b %Y')}
        </div>
        """,
        unsafe_allow_html=True
    )


    st.caption(
        f"Source: RBI · Table 40 | "
        f"Latest effective observation: "
        f"{latest_date.strftime('%d %b %Y')}"
    )


# =========================================================
# 2 x 2 RBI DASHBOARD
# =========================================================

if not rbi_data_error:

    rbi_col1, rbi_col2 = st.columns(
        2,
        gap="medium"
    )

    with rbi_col1:

        draw_rbi_chart(
            "Repo Rate"
        )

    with rbi_col2:

        draw_rbi_chart(
            "Reverse Repo Rate"
        )


    rbi_col3, rbi_col4 = st.columns(
        2,
        gap="medium"
    )

    with rbi_col3:

        draw_rbi_chart(
            "CRR"
        )

    with rbi_col4:

        draw_rbi_chart(
            "SLR"
        )


# =========================================================
# HISTORICAL DATA TABLE
# =========================================================

st.markdown("---")

st.markdown(
    "### RBI · Historical policy rates and reserve requirements"
)


if not rbi_data_error:

    historical_rbi_df = rbi_rates_df.copy()

    historical_rbi_df = historical_rbi_df[
        (historical_rbi_df["Date"].dt.year >= start_year) &
        (historical_rbi_df["Date"].dt.year <= end_year)
    ]

    historical_rbi_df = historical_rbi_df.sort_values(
        "Date",
        ascending=False
    )

    display_columns = [
        "Date",
        "Repo Rate",
        "Reverse Repo Rate",
        "CRR",
        "SLR"
    ]

    historical_rbi_df = historical_rbi_df[
        display_columns
    ]

    historical_rbi_df["Date"] = (
        historical_rbi_df["Date"]
        .dt.strftime("%d %b %Y")
    )

    st.dataframe(
        historical_rbi_df,
        use_container_width=True,
        hide_index=True,
        height=300
    )

    st.download_button(
        "Download RBI historical rates",
        data=historical_rbi_df.to_csv(index=False),
        file_name="India_RBI_Policy_Rates.csv",
        mime="text/csv",
        key="rbi_historical_download"
    )


# =========================================================
# SOURCE & METHODOLOGY
# =========================================================

st.markdown("---")

st.markdown(
    "### Sources and methodology"
)

st.markdown("""
**Policy Repo Rate**

The RBI policy repo rate is the main monetary policy rate
used to signal the monetary policy stance.

**Reverse Repo Rate**

The reverse repo rate is the rate at which the RBI absorbs
liquidity from banks through the relevant facility.

**Cash Reserve Ratio (CRR)**

The proportion of banks' net demand and time liabilities
required to be maintained as cash reserves with the RBI.

**Statutory Liquidity Ratio (SLR)**

The proportion of banks' net demand and time liabilities
required to be maintained in specified liquid assets.

The charts display the effective rate over time. RBI rows
with a dash indicate no change; the prior rate is carried
forward until a new effective rate is recorded.

The charts are not interpolated. They use the effective
dates published by the RBI.
""")

st.markdown(
    f"""
**Primary source:**  
[Reserve Bank of India – Table 40: Major Monetary Policy Rates
and Reserve Requirements]({RBI_RATE_SOURCE})
"""
)

st.caption(
    "Part 2 · India Economic Dashboard · International Finance Project"
)
# ============================================================
# ============================================================
# PART 3 — INDIA: PUBLIC FINANCES & FISCAL POSITION
# Uses Part 1 shared calendar-year range. Fiscal cumulative monthly series
# are charted as FY-end (March) observations where available.
# ============================================================

st.markdown("---")
st.title("India · Public finances and fiscal position")
st.caption("Source: Measure of India compilation of RBI DBIE/CGA public-finance data")

P3_JSON_URL = "https://measure.thisindianlife.today/data/public-finance-centre-monthly.json"
P3_SOURCE_PAGE = "https://measure.thisindianlife.today/data/public-finance-centre-monthly/"
P3_OFFICIAL_SOURCE = "https://cga.nic.in/"

@st.cache_data(ttl=21600)
def p3_fetch_data():
    r = requests.get(P3_JSON_URL, timeout=45, headers={"User-Agent":"IndiaEconomicDashboard/1.0"})
    r.raise_for_status()
    raw = r.json()
    dates = pd.to_datetime(raw.get("dates", []), errors="coerce")
    data = pd.DataFrame({"Date": dates})
    for key, info in raw.get("series", {}).items():
        vals = info.get("data", [])
        if len(vals) == len(dates):
            data[key] = pd.to_numeric(pd.Series(vals), errors="coerce").values
    data = data.dropna(subset=["Date"]).copy()
    data["CalendarYear"] = data["Date"].dt.year
    data["CalendarMonth"] = data["Date"].dt.month
    data["FYStartYear"] = data["CalendarYear"] - (data["CalendarMonth"] <= 3).astype(int)
    data["FinancialYear"] = data["FYStartYear"].astype(str) + "–" + (data["FYStartYear"] + 1).astype(str).str[-2:]
    return data, raw

P3_SERIES_MAP = {
    "Revenue receipts": ["revenue_receipts"],
    "Total expenditure": ["total_expenditure"],
    "Fiscal deficit": ["fiscal_deficit"],
    "Capital expenditure": ["capital_expenditure"],
    "Revenue expenditure": ["revenue_expenditure"],
    "Revenue deficit": ["revenue_deficit"],
    "Interest payments": ["interest_payments"],
    "Primary deficit": ["primary_deficit"],
    "Net tax revenue": ["tax_revenue", "net_tax_revenue"],
    "Non-tax revenue": ["non_tax_revenue"]
}

if st.button("🔄 Refresh public-finance data", key="p3_refresh"):
    p3_fetch_data.clear()
    st.rerun()

try:
    with st.spinner("Loading public-finance dataset..."):
        p3_data, p3_raw = p3_fetch_data()
    p3_meta = p3_raw.get("meta", {})
    p3_vintage = p3_meta.get("vintage", "Not specified by source")
    p3_latest_date = p3_data["Date"].max() if not p3_data.empty else pd.NaT
    p3_latest_label = p3_latest_date.strftime("%B %Y") if pd.notna(p3_latest_date) else "Unavailable"
    st.success("Public-finance dataset retrieved successfully.")
except Exception as e:
    st.error(f"Public-finance data retrieval failed: {e}")
    st.markdown(f"[Open dataset]({P3_SOURCE_PAGE}) · [Official CGA source]({P3_OFFICIAL_SOURCE})")
    p3_data = pd.DataFrame()
    p3_raw = {}
    p3_vintage = "Unavailable"
    p3_latest_label = "Unavailable"

if not p3_data.empty:
    p3_status = st.columns(3)
    p3_status[0].metric("Latest observation", p3_latest_label)
    p3_status[1].metric("Dataset vintage", str(p3_vintage))
    p3_status[2].metric("Dashboard refresh", datetime.now().strftime("%d %b %Y · %H:%M:%S"))
    st.caption("Observation period is displayed as month and year. Dashboard refresh time is not the observation date.")

    # Part 3 shares the same calendar-year controls as Part 1.
    p3_filtered = p3_data[(p3_data["CalendarYear"] >= start_year) & (p3_data["CalendarYear"] <= end_year)].copy()
    p3_annual = p3_filtered[p3_filtered["CalendarMonth"] == 3].copy().sort_values("FYStartYear")

    def p3_col_for(candidates):
        return next((c for c in candidates if c in p3_data.columns), None)

    def p3_chart(title, candidates, subtitle="₹ crore · cumulative FY-end (March)"):
        st.markdown(f"### {title}")
        st.caption(subtitle)
        col = p3_col_for(candidates)
        if col is None:
            st.info("This indicator is not included in the retrieved source dataset.")
            return
        chart = p3_annual[["FYStartYear", col]].dropna().copy()
        if chart.empty:
            st.info("No March/FY-end observations are available for this indicator within the selected date range.")
            return
        fig = go.Figure(go.Scatter(x=chart["FYStartYear"], y=chart[col], mode="lines", line=dict(color="#4A83D8", width=2.5), hovertemplate="FY starting %{x}<br>₹ crore: %{y:,.0f}<extra></extra>"))
        fig.update_layout(height=280, margin=dict(l=45,r=10,t=15,b=35), plot_bgcolor="white", paper_bgcolor="white", showlegend=False, font=dict(family="Arial",size=11,color="#555"), xaxis=dict(title=None,showgrid=False,tickmode="linear",dtick=5,tickformat="d",range=[start_year,end_year]), yaxis=dict(title=None,showgrid=True,gridcolor="#D9D9D9",zeroline=True,zerolinecolor="#999",tickformat=","))
        st.plotly_chart(fig,use_container_width=True,config={"displayModeBar":False})
        latest = chart.sort_values("FYStartYear").iloc[-1]
        fy = int(latest["FYStartYear"])
        st.markdown(f"**₹ {latest[col]:,.0f} crore · FY {fy}–{str(fy+1)[-2:]} (latest available FY-end observation)**")
        st.caption("Source: Measure of India compilation · Annual fiscal-year-end value (March)")

    p3c1,p3c2=st.columns(2,gap="large")
    with p3c1: p3_chart("Revenue receipts",P3_SERIES_MAP["Revenue receipts"])
    with p3c2: p3_chart("Total expenditure",P3_SERIES_MAP["Total expenditure"])
    p3c1,p3c2=st.columns(2,gap="large")
    with p3c1: p3_chart("Fiscal deficit",P3_SERIES_MAP["Fiscal deficit"])
    with p3c2: p3_chart("Capital expenditure",P3_SERIES_MAP["Capital expenditure"])
    st.markdown("### Additional fiscal indicators")
    p3c1,p3c2=st.columns(2,gap="large")
    with p3c1: p3_chart("Revenue expenditure",P3_SERIES_MAP["Revenue expenditure"])
    with p3c2: p3_chart("Interest payments",P3_SERIES_MAP["Interest payments"])
    p3c1,p3c2=st.columns(2,gap="large")
    with p3c1: p3_chart("Revenue deficit",P3_SERIES_MAP["Revenue deficit"])
    with p3c2: p3_chart("Primary deficit",P3_SERIES_MAP["Primary deficit"])

    st.markdown("### Fiscal data table · FY-end (March)")
    p3_cols = [c for c in p3_data.columns if c in sum(P3_SERIES_MAP.values(),[]) and c in p3_annual.columns]
    p3_table = p3_annual[["FinancialYear"] + p3_cols].copy()
    p3_table = p3_table.rename(columns={c:k for k, vals in P3_SERIES_MAP.items() for c in vals if c in p3_table.columns})
    if not p3_table.empty:
        st.dataframe(p3_table.sort_values("FinancialYear",ascending=False),use_container_width=True,hide_index=True)
        st.download_button("📥 Download fiscal data CSV",p3_table.to_csv(index=False),"India_Public_Finances_FY_End.csv","text/csv",key="p3_csv")
    else:
        st.info("No fiscal year-end table rows are available in the selected range.")

    st.markdown("### Data source and methodology")
    st.markdown(f"""
**Data access source:** [Measure of India fiscal-data compilation]({P3_SOURCE_PAGE})  
**Underlying official source:** [Controller General of Accounts (CGA)]({P3_OFFICIAL_SOURCE}) / Government of India fiscal releases  
**Dataset vintage:** {p3_vintage}  
**Latest observation:** {p3_latest_label}  
**Frequency:** Monthly source data; charts use March (FY-end) observations where available.  
**Units:** ₹ crore.  
**Transformation:** Financial year is April–March. Source cumulative values are represented by March observations for full-year totals. Part 1's shared calendar-year range filters the observation years. Missing values remain missing—never converted to zero or interpolated.
""")
else:
    st.info("Part 3 data is unavailable because the source could not be loaded. Part 1 and Part 2 remain available.")

st.caption("India Economic Dashboard · Part 3 · Public finances and fiscal position")

# ============================================================
# PART 4 — INDIA: EXCHANGE RATES & EXTERNAL TRADE
# Exchange rates now use RBI/FBIL reference rates (daily observations)
# rather than World Bank/ECB rates, which caused the discrepancies.
# ============================================================

st.markdown("---")
st.title("India · Exchange rates and external trade")
st.caption("Historical annual indicators · Shared year range from Part 1")

P4_WB_CODES = {
    "Exports of goods and services": "NE.EXP.GNFS.CD",
    "Imports of goods and services": "NE.IMP.GNFS.CD",
    "Trade balance (goods and services)": "NE.RSB.GNFS.CD"
}
P4_WB_SOURCE = "https://api.worldbank.org/v2/country/IND/indicator/"
# Daily reference-rate archive compiled from RBI Reference Rate Archive (1998–2018)
# and FBIL reference rates (2018 onward); RBI publishes FBIL reference rates.
P4_RBI_LONG_CSV = "https://raw.githubusercontent.com/the-solipsist/rbi-forex-reference-rates/main/rbi_forex_reference_rates_long.csv"
P4_RBI_OFFICIAL_PAGE = "https://www.rbi.org.in/Scripts/PublicationsView.aspx?id=24048"
P4_RBI_ARCHIVE = "https://www.rbi.org.in/Scripts/ReferenceRateArchive.aspx"
P4_RBI_ARCHIVE_DATASET_INFO = "https://github.com/the-solipsist/rbi-forex-reference-rates"

@st.cache_data(ttl=86400)
def p4_fetch_wb(code):
    url = P4_WB_SOURCE + code
    response = requests.get(url, params={"format":"json","date":f"{MIN_YEAR}:{MAX_YEAR}","per_page":1000}, timeout=35)
    response.raise_for_status()
    payload = response.json()
    if not isinstance(payload,list) or len(payload)<2 or payload[1] is None:
        return pd.DataFrame(columns=["Year","Value"])
    records=[{"Year":int(x["date"]),"Value":float(x["value"])} for x in payload[1] if x.get("value") is not None]
    return pd.DataFrame(records).sort_values("Year") if records else pd.DataFrame(columns=["Year","Value"])

@st.cache_data(ttl=86400)
def p4_fetch_rbi_annual_rates():
    """Fetch daily RBI/FBIL reference-rate archive and calculate calendar-year averages.
    For the current year, this is a year-to-date average, not a full-year average.
    """
    response = requests.get(P4_RBI_LONG_CSV, headers={"User-Agent":"IndiaEconomicDashboard/1.0"}, timeout=45)
    response.raise_for_status()
    raw = pd.read_csv(pd.io.common.StringIO(response.text))
    required = {"date", "currency", "rate"}
    if not required.issubset(set(raw.columns)):
        raise ValueError(f"RBI/FBIL archive CSV schema unexpected: {list(raw.columns)}")
    raw["Date"] = pd.to_datetime(raw["date"], errors="coerce")
    raw["Year"] = raw["Date"].dt.year
    raw["Currency"] = raw["currency"].astype(str).str.upper().str.strip()
    raw["Value"] = pd.to_numeric(raw["rate"], errors="coerce")
    raw = raw.dropna(subset=["Date", "Year", "Value"])
    raw = raw[raw["Currency"].isin(["USD", "EUR"])]
    annual = raw.groupby(["Currency", "Year"], as_index=False).agg(Value=("Value", "mean"), Days=("Value", "count"))
    annual["Year"] = annual["Year"].astype(int)
    annual["Value"] = annual["Value"].astype(float)
    annual["PartialYear"] = annual["Year"] == datetime.now().year
    annual["SourceFrequency"] = "Average of daily RBI/FBIL reference rates"
    usd = annual[annual["Currency"] == "USD"][["Year","Value","Days","PartialYear","SourceFrequency"]].sort_values("Year")
    eur = annual[annual["Currency"] == "EUR"][["Year","Value","Days","PartialYear","SourceFrequency"]].sort_values("Year")
    if usd.empty or eur.empty:
        raise ValueError("RBI/FBIL archive returned no USD or EUR rates")
    latest_daily = raw.sort_values("Date").groupby("Currency", as_index=False).tail(1)[["Date","Currency","Value"]]
    return usd, eur, latest_daily

if st.button("🔄 Refresh exchange-rate and trade data", key="p4_refresh"):
    p4_fetch_wb.clear()
    p4_fetch_rbi_annual_rates.clear()
    st.rerun()

p4_datasets = {}
p4_errors = {}
for label, code in P4_WB_CODES.items():
    try:
        p4_datasets[label] = p4_fetch_wb(code)
    except Exception as e:
        p4_errors[label] = str(e)

try:
    p4_usd_rbi, p4_eur_rbi, p4_latest_daily = p4_fetch_rbi_annual_rates()
    p4_datasets["USD/INR exchange rate"] = p4_usd_rbi
    p4_datasets["EUR/INR exchange rate"] = p4_eur_rbi
except Exception as e:
    p4_errors["USD/INR exchange rate"] = str(e)
    p4_errors["EUR/INR exchange rate"] = str(e)

p4_status = st.columns(2)
p4_status[0].metric("Dashboard refresh", datetime.now().strftime("%d %b %Y · %H:%M:%S"))
p4_latest_years = [int(df["Year"].max()) for df in p4_datasets.values() if not df.empty]
p4_status[1].metric("Latest observation across series", str(max(p4_latest_years, default="Unavailable")))
st.caption("Exchange-rate charts show annual averages of daily RBI/FBIL reference rates. The latest exact daily reference rates are displayed separately below; current-year chart averages are year-to-date.")
if "p4_latest_daily" in locals() and not p4_latest_daily.empty:
    latest_usd = p4_latest_daily[p4_latest_daily["Currency"] == "USD"].iloc[-1]
    latest_eur = p4_latest_daily[p4_latest_daily["Currency"] == "EUR"].iloc[-1]
    exact_cols = st.columns(2)
    exact_cols[0].metric("Latest RBI/FBIL USD/INR reference rate", f"₹{latest_usd['Value']:,.4f}", f"As of {latest_usd['Date'].strftime('%d %b %Y')}")
    exact_cols[1].metric("Latest RBI/FBIL EUR/INR reference rate", f"₹{latest_eur['Value']:,.4f}", f"As of {latest_eur['Date'].strftime('%d %b %Y')}")

def p4_chart(label, subtitle, source, unit_format=None):
    st.markdown(f"### {label}")
    st.caption(subtitle)
    df = p4_datasets.get(label, pd.DataFrame(columns=["Year","Value"]))
    if df.empty:
        err = p4_errors.get(label)
        if err:
            st.error(f"Data retrieval failed for this indicator: {err}")
        else:
            st.info("No source observations are available for this indicator.")
        return
    chart = df[(df["Year"] >= start_year) & (df["Year"] <= end_year)].copy()
    if chart.empty:
        st.info(f"No observations available in selected calendar-year range ({start_year}–{end_year}).")
        return
    partial_col = "PartialYear" in chart.columns
    chart = chart.sort_values("Year")
    hover_extra = ""
    if "Days" in chart.columns:
        hover_extra = "<br>Daily observations averaged: %{customdata}"
    customdata = chart["Days"] if "Days" in chart.columns else None
    fig = go.Figure(go.Scatter(x=chart["Year"], y=chart["Value"], mode="lines", line=dict(color="#4A83D8", width=2.5), customdata=customdata, hovertemplate="Year: %{x}<br>Annual average: %{y:,.4f}" + hover_extra + "<extra></extra>"))
    ticks = list(range(start_year, end_year + 1, 5))
    if end_year not in ticks:
        ticks.append(end_year)
    fig.update_layout(height=280, margin=dict(l=50,r=10,t=15,b=35), plot_bgcolor="white", paper_bgcolor="white", showlegend=False, font=dict(family="Arial",size=11,color="#555"), xaxis=dict(title=None,showgrid=False,tickmode="array",tickvals=ticks,ticktext=[str(t) for t in ticks],range=[start_year,end_year]), yaxis=dict(title=None,showgrid=True,gridcolor="#D9D9D9",tickformat=unit_format or ","))
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar":False})
    latest = chart.iloc[-1]
    year_label = f"{int(latest['Year'])} YTD" if partial_col and bool(latest.get("PartialYear",False)) else str(int(latest["Year"]))
    st.markdown(f"**{latest['Value']:,.4f} · {year_label}**")
    if "Days" in latest.index:
        latest_days = int(latest["Days"])
        source_detail = f"Daily RBI/FBIL reference rates · Annual average based on {latest_days} observations"
    else:
        source_detail = source
    st.caption(f"Source: {source_detail} · Latest observation: {year_label}; chart range: {start_year}–{end_year}.")

p4c1, p4c2 = st.columns(2, gap="large")
with p4c1:
    p4_chart("USD/INR exchange rate", "Indian rupees per 1 U.S. dollar · Annual average of daily RBI/FBIL reference rates", "RBI/FBIL reference rates", ",.4f")
with p4c2:
    p4_chart("EUR/INR exchange rate", "Indian rupees per 1 euro · Annual average of daily RBI/FBIL reference rates", "RBI/FBIL reference rates", ",.4f")
p4c1, p4c2 = st.columns(2, gap="large")
with p4c1:
    p4_chart("Exports of goods and services", "Current U.S. dollars · Annual", "World Bank WDI · NE.EXP.GNFS.CD", ",.2f")
with p4c2:
    p4_chart("Imports of goods and services", "Current U.S. dollars · Annual", "World Bank WDI · NE.IMP.GNFS.CD", ",.2f")
p4c1, p4c2 = st.columns(2, gap="large")
with p4c1:
    p4_chart("Trade balance (goods and services)", "Current U.S. dollars · Annual · Positive = surplus; negative = deficit", "World Bank WDI · NE.RSB.GNFS.CD", ",.2f")
with p4c2:
    st.markdown("### Exchange-rate quotation convention")
    st.write("Both exchange-rate charts are quoted as Indian rupees per one unit of foreign currency (INR/USD and INR/EUR). A rising rate means the rupee depreciates against that currency; a falling rate means it appreciates, all else equal.")
    st.markdown("### Data sources")
    st.markdown(f"""- [RBI daily exchange-rate publication]({P4_RBI_OFFICIAL_PAGE}) — daily reference rates in ₹ per unit of foreign currency.
- [RBI Reference Rate Archive]({P4_RBI_ARCHIVE})
- [RBI/FBIL historical daily archive and methodology]({P4_RBI_ARCHIVE_DATASET_INFO}) — compiled daily observations used to calculate annual averages.
- [World Bank WDI – India](https://data.worldbank.org/country/india) — external trade series.""")

st.markdown("### Part 4 data table")
p4_table_parts = []
for name, df in p4_datasets.items():
    if not df.empty:
        f = df[(df["Year"] >= start_year) & (df["Year"] <= end_year)].copy()
        if not f.empty:
            f["Indicator"] = name
            if "PartialYear" in f.columns:
                f["Observation period"] = f.apply(lambda r: f"{int(r['Year'])} YTD" if bool(r["PartialYear"]) else str(int(r["Year"])), axis=1)
            else:
                f["Observation period"] = f["Year"].astype(int).astype(str)
            p4_table_parts.append(f[["Indicator","Observation period","Year","Value"]])
if p4_table_parts:
    p4_table = pd.concat(p4_table_parts, ignore_index=True).sort_values(["Indicator","Year"])
    st.dataframe(p4_table, use_container_width=True, hide_index=True)
    st.download_button("📥 Download Part 4 data CSV", p4_table.to_csv(index=False), "India_Exchange_Rates_External_Trade.csv", "text/csv", key="p4_download")
else:
    st.info("No observations were returned for Part 4 in the selected date range.")

st.markdown("### Data notes")
st.markdown("""- **USD/INR and EUR/INR:** calculated from daily RBI/FBIL reference rates (INR per one unit of currency), using calendar-year averages. The current year is a year-to-date average, not a full-year average. Daily observations are retained in the source archive; the chart shows annual averages.
- **Exports/imports/trade balance:** current USD, annual national-accounts series from World Bank WDI; goods and services combined, not merchandise-only customs trade.
- Historical series are shown only where observations exist. No values are invented, interpolated, or extrapolated.
- Observation year and dashboard refresh time are shown separately.
""")
st.caption("India Economic Dashboard · Part 4 · Exchange rates and external trade")
