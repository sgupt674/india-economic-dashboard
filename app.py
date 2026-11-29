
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
# =========================================================
# PART 3 — INDIA: PUBLIC FINANCES & FISCAL POSITION
# REPLACE THE PREVIOUS PART 3 COMPLETELY
# =========================================================

import streamlit as st
import pandas as pd
import requests
import plotly.graph_objects as go
from datetime import datetime

st.markdown("---")

st.title("India · Public finances and fiscal position")

st.caption(
    "Source: Controller General of Accounts (CGA) · "
    "Ministry of Finance, Government of India"
)

# -----------------------------
# FINANCIAL YEAR + MONTH
# -----------------------------

fy_options = [
    f"{y}-{str(y+1)[-2:]}"
    for y in range(2015, 2027)
]

selected_fy = st.selectbox(
    "Financial year",
    fy_options,
    index=len(fy_options)-1,
    key="p3_fy"
)

month_options = [
    "April", "May", "June", "July",
    "August", "September", "October",
    "November", "December", "January",
    "February", "March"
]

selected_month = st.selectbox(
    "Month",
    month_options,
    index=7,
    key="p3_month"
)

refresh_cga = st.button(
    "🔄 Refresh CGA data",
    key="p3_refresh"
)

if refresh_cga:
    st.cache_data.clear()
    st.rerun()


# -----------------------------
# URL BUILDER
# -----------------------------

def cga_get_report_url(financial_year, month):

    start_year = int(
        financial_year.split("-")[0]
    )

    month_number = (
        month_options.index(month) + 1
    )

    if month_number >= 4:

        calendar_year = start_year

    else:

        calendar_year = start_year + 1

    month_folder = (
        f"{month_number:02d}"
        f"{calendar_year}"
    )

    fy_code = (
        str(start_year)[-2:]
        + str(start_year + 1)[-2:]
    )

    url = (
        "https://cga.nic.in/writereaddata/MonthAccount/"
        + month_folder
        + "/DATA"
        + fy_code
        + ".htm"
    )

    return url


# -----------------------------
# DATA RETRIEVAL
# -----------------------------

@st.cache_data(ttl=3600)
def cga_fetch_month(financial_year, month):

    report_url = cga_get_report_url(
        financial_year,
        month
    )

    try:

        response = requests.get(
            report_url,
            timeout=15,
            headers={
                "User-Agent": "Mozilla/5.0"
            }
        )

        response.raise_for_status()

        tables = pd.read_html(
            response.text
        )

        if not tables:

            return (
                pd.DataFrame(),
                report_url,
                "No tables found in the CGA report."
            )

        extracted_rows = []

        for table in tables:

            table = table.fillna("")

            for _, row in table.iterrows():

                row_values = [
                    str(x).strip()
                    for x in row.values
                ]

                row_text = " ".join(
                    row_values
                ).lower()

                # Relevant fiscal indicators
                if not any(
                    keyword in row_text
                    for keyword in [
                        "revenue receipts",
                        "tax revenue",
                        "non-tax revenue",
                        "revenue expenditure",
                        "capital expenditure",
                        "total expenditure",
                        "fiscal deficit",
                        "revenue deficit",
                        "primary deficit",
                        "interest payments"
                    ]
                ):
                    continue

                numeric_values = []

                for value in row_values:

                    cleaned = (
                        value.replace(",", "")
                        .replace("%", "")
                        .replace("₹", "")
                        .strip()
                    )

                    try:

                        numeric_values.append(
                            float(cleaned)
                        )

                    except:

                        continue

                if len(numeric_values) >= 2:

                    extracted_rows.append({
                        "Indicator": row_values[0],
                        "Values": numeric_values,
                        "Raw row": row_values
                    })

        if not extracted_rows:

            return (
                pd.DataFrame(),
                report_url,
                "The CGA page loaded, but indicator rows "
                "could not be identified."
            )

        # Select the cumulative actual value.
        # CGA table layout generally places:
        # Budget estimate -> Actuals -> % of BE -> Previous year %
        results = []

        for item in extracted_rows:

            values = item["Values"]

            actual_value = (
                values[1]
                if len(values) >= 2
                else None
            )

            if actual_value is not None:

                results.append({
                    "Indicator": item["Indicator"],
                    "Cumulative actual (₹ crore)": actual_value
                })

        df = pd.DataFrame(
            results
        )

        return (
            df,
            report_url,
            None
        )

    except requests.exceptions.Timeout:

        return (
            pd.DataFrame(),
            report_url,
            "CGA timed out while responding. "
            "Please try refreshing later."
        )

    except Exception as e:

        return (
            pd.DataFrame(),
            report_url,
            str(e)
        )


# -----------------------------
# LOAD ONLY THE SELECTED REPORT
# -----------------------------

with st.spinner(
    f"Loading CGA report for {selected_month} {selected_fy}..."
):

    cga_df, cga_url, cga_error = (
        cga_fetch_month(
            selected_fy,
            selected_month
        )
    )


# -----------------------------
# STATUS
# -----------------------------

if cga_error:

    st.error(
        "Data retrieval failed: "
        + cga_error
    )

    st.markdown(
        f"[Open official CGA report]({cga_url})"
    )

else:

    st.success(
        f"CGA report retrieved for "
        f"{selected_month} {selected_fy}."
    )

    st.caption(
        "The data represent cumulative actuals "
        "from April up to the selected month."
    )


# -----------------------------
# INDICATOR MATCHING
# -----------------------------

def cga_find_value(
    dataframe,
    keywords
):

    if dataframe.empty:
        return None

    for _, row in dataframe.iterrows():

        label = str(
            row["Indicator"]
        ).lower()

        if any(
            keyword in label
            for keyword in keywords
        ):

            try:

                return float(
                    row[
                        "Cumulative actual (₹ crore)"
                    ]
                )

            except:

                return None

    return None


# -----------------------------
# METRIC CARDS
# -----------------------------

if not cga_df.empty:

    cga_metrics = {
        "Revenue receipts": [
            "revenue receipts"
        ],

        "Total expenditure": [
            "total expenditure"
        ],

        "Fiscal deficit": [
            "fiscal deficit"
        ],

        "Capital expenditure": [
            "capital expenditure"
        ],

        "Revenue deficit": [
            "revenue deficit"
        ],

        "Interest payments": [
            "interest payments"
        ]
    }

    cga_col1, cga_col2, cga_col3 = (
        st.columns(3)
    )

    cga_col4, cga_col5, cga_col6 = (
        st.columns(3)
    )

    cga_cols = [
        cga_col1,
        cga_col2,
        cga_col3,
        cga_col4,
        cga_col5,
        cga_col6
    ]

    for index, (
        metric,
        keywords
    ) in enumerate(
        cga_metrics.items()
    ):

        value = cga_find_value(
            cga_df,
            keywords
        )

        with cga_cols[index]:

            if value is not None:

                st.metric(
                    metric,
                    f"₹ {value:,.0f} crore"
                )

            else:

                st.metric(
                    metric,
                    "Not found"
                )


# -----------------------------
# RAW OFFICIAL DATA TABLE
# -----------------------------

st.markdown("---")

st.markdown(
    "### Retrieved CGA data"
)

if not cga_df.empty:

    st.dataframe(
        cga_df,
        use_container_width=True,
        hide_index=True
    )

    st.download_button(
        "📥 Download CGA data",
        data=cga_df.to_csv(
            index=False
        ),
        file_name=(
            f"India_CGA_{selected_fy}_"
            f"{selected_month}.csv"
        ),
        mime="text/csv",
        key="p3_download"
    )

else:

    st.info(
        "No data table is available because "
        "the report could not be retrieved."
    )


# -----------------------------
# SOURCE / VALIDATION
# -----------------------------

st.markdown("---")

st.markdown(
    "### Source and methodology"
)

st.markdown(
    f"""
**Source:** Controller General of Accounts, Ministry of Finance

**Financial year:** {selected_fy}

**Selected month:** {selected_month}

**Frequency:** Monthly cumulative accounts

**Unit:** ₹ crore

**Interpretation:** Values are cumulative from
April to the selected month, not standalone monthly flows.

[Open the CGA source report]({cga_url})

[Open CGA Monthly Accounts Dashboard](https://cga.gov.in/MonthDashboardReport/Published/list.aspx)
"""
)

st.caption(
    "CGA monthly accounts are provisional and may be revised."
)
