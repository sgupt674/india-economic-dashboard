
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
# PART 3 — INDIA: PUBLIC FINANCES & FISCAL POSITION
# REPLACEMENT VERSION — USES JSON DATA SOURCE
# ============================================================

import streamlit as st
import pandas as pd
import requests
import plotly.graph_objects as go
from datetime import datetime

st.markdown("---")

st.title("India · Public finances and fiscal position")

st.caption(
    "Source: RBI DBIE fiscal data compilation · "
    "Measure of India · Government of India fiscal accounts"
)

# ------------------------------------------------------------
# DATA SOURCE
# ------------------------------------------------------------

P3_JSON_URL = (
    "https://measure.thisindianlife.today/data/"
    "public-finance-centre-monthly.json"
)

P3_SOURCE_PAGE = (
    "https://measure.thisindianlife.today/data/"
    "public-finance-centre-monthly/"
)

P3_OFFICIAL_RBI = (
    "https://www.rbi.org.in/"
)

# ------------------------------------------------------------
# MONTHS
# ------------------------------------------------------------

P3_MONTHS = [
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
    "January",
    "February",
    "March"
]

P3_MONTH_NUMBER = {
    month: number
    for number, month in enumerate(
        P3_MONTHS,
        start=4
    )
}

# January-March are calendar year after FY start
for month, number in {
    "January": 1,
    "February": 2,
    "March": 3
}.items():

    P3_MONTH_NUMBER[month] = number


# ------------------------------------------------------------
# DATA FETCH
# ------------------------------------------------------------

@st.cache_data(ttl=21600)
def p3_fetch_data():

    response = requests.get(
        P3_JSON_URL,
        timeout=30,
        headers={
            "User-Agent": (
                "Mozilla/5.0 "
                "IndiaEconomicDashboard/1.0"
            )
        }
    )

    response.raise_for_status()

    raw = response.json()

    dates = pd.to_datetime(
        raw.get("dates", []),
        errors="coerce"
    )

    series_data = raw.get(
        "series",
        {}
    )

    data = pd.DataFrame(
        {
            "Date": dates
        }
    )

    for series_key, series_info in (
        series_data.items()
    ):

        values = series_info.get(
            "data",
            []
        )

        # Align series data with dates
        if len(values) == len(dates):

            data[series_key] = values

    data["CalendarYear"] = (
        data["Date"].dt.year
    )

    data["CalendarMonth"] = (
        data["Date"].dt.month
    )

    # Determine financial year
    data["FYStartYear"] = (
        data["CalendarYear"]
    )

    data.loc[
        data["CalendarMonth"] <= 3,
        "FYStartYear"
    ] = (
        data.loc[
            data["CalendarMonth"] <= 3,
            "CalendarYear"
        ]
        - 1
    )

    data["FinancialYear"] = (
        data["FYStartYear"].astype(str)
        + "-"
        + (
            data["FYStartYear"] + 1
        ).astype(str).str[-2:]
    )

    return data, raw


# ------------------------------------------------------------
# REFRESH CONTROL
# ------------------------------------------------------------

p3_refresh = st.button(
    "🔄 Refresh public finance data",
    key="p3_refresh"
)

if p3_refresh:

    p3_fetch_data.clear()

    st.rerun()


# ------------------------------------------------------------
# LOAD DATA
# ------------------------------------------------------------

try:

    with st.spinner(
        "Retrieving public finance data..."
    ):

        p3_data, p3_raw = (
            p3_fetch_data()
        )

    p3_meta = p3_raw.get(
        "meta",
        {}
    )

    p3_latest_period = (
        p3_meta.get(
            "latestPeriod",
            "Unknown"
        )
    )

    p3_vintage = (
        p3_meta.get(
            "vintage",
            "Unknown"
        )
    )

    st.success(
        "Fiscal data loaded successfully."
    )

except Exception as e:

    st.error(
        "Unable to retrieve public finance data: "
        + str(e)
    )

    st.markdown(
        f"[Open data source]({P3_SOURCE_PAGE})"
    )

    st.stop()


# ------------------------------------------------------------
# STATUS INFORMATION
# ------------------------------------------------------------

p3_status_col1, p3_status_col2, p3_status_col3 = (
    st.columns(3)
)

with p3_status_col1:

    st.metric(
        "Latest data period",
        p3_latest_period
    )

with p3_status_col2:

    st.metric(
        "Dataset vintage",
        p3_vintage
    )

with p3_status_col3:

    st.metric(
        "Dashboard refresh",
        datetime.now().strftime(
            "%d %b %Y · %H:%M:%S"
        )
    )

st.caption(
    "Dashboard refresh time is separate from the "
    "latest observation date available in the dataset."
)


# ------------------------------------------------------------
# FINANCIAL YEAR SELECTOR
# ------------------------------------------------------------

p3_available_fy = sorted(
    p3_data[
        p3_data["FYStartYear"] >= 2000
    ]["FYStartYear"]
    .dropna()
    .astype(int)
    .unique()
)

p3_fy_options = [
    f"{year}-{str(year + 1)[-2:]}"
    for year in p3_available_fy
]

p3_latest_fy = (
    p3_data["FYStartYear"]
    .max()
)

p3_latest_fy_label = (
    f"{int(p3_latest_fy)}-"
    f"{str(int(p3_latest_fy) + 1)[-2:]}"
)

p3_default_fy_index = (
    p3_fy_options.index(
        p3_latest_fy_label
    )
    if p3_latest_fy_label
    in p3_fy_options
    else len(p3_fy_options) - 1
)

p3_col1, p3_col2 = st.columns(
    2
)

with p3_col1:

    p3_selected_fy = st.selectbox(
        "Financial year",
        options=p3_fy_options,
        index=p3_default_fy_index,
        key="p3_financial_year"
    )

with p3_col2:

    p3_selected_month = st.selectbox(
        "Month",
        options=P3_MONTHS,
        index=(
            P3_MONTHS.index("July")
            if "July" in P3_MONTHS
            else 0
        ),
        key="p3_month"
    )


p3_selected_start_year = int(
    p3_selected_fy.split("-")[0]
)


# ------------------------------------------------------------
# CALCULATE SELECTED DATE
# ------------------------------------------------------------

p3_month_number = (
    P3_MONTH_NUMBER[
        p3_selected_month
    ]
)

if p3_month_number >= 4:

    p3_calendar_year = (
        p3_selected_start_year
    )

else:

    p3_calendar_year = (
        p3_selected_start_year + 1
    )


p3_selected_date = pd.Timestamp(
    year=p3_calendar_year,
    month=p3_month_number,
    day=1
)


p3_selected_data = p3_data[
    p3_data["Date"]
    == p3_selected_date
]


# ------------------------------------------------------------
# SERIES MAPPING
# ------------------------------------------------------------

P3_SERIES_MAP = {
    "Revenue receipts": [
        "revenue_receipts"
    ],

    "Total expenditure": [
        "total_expenditure"
    ],

    "Fiscal deficit": [
        "fiscal_deficit"
    ],

    "Capital expenditure": [
        "capital_expenditure"
    ],

    "Revenue expenditure": [
        "revenue_expenditure"
    ],

    "Revenue deficit": [
        "revenue_deficit"
    ],

    "Interest payments": [
        "interest_payments"
    ],

    "Primary deficit": [
        "primary_deficit"
    ],

    "Net tax revenue": [
        "tax_revenue",
        "net_tax_revenue"
    ],

    "Non-tax revenue": [
        "non_tax_revenue"
    ]
}


# ------------------------------------------------------------
# FIND SERIES COLUMN
# ------------------------------------------------------------

def p3_find_series(
    possible_names
):

    for name in possible_names:

        if name in p3_data.columns:

            return name

    return None


# ------------------------------------------------------------
# CHART FUNCTION
# ------------------------------------------------------------

def p3_draw_chart(
    title,
    series_name,
    subtitle
):

    st.markdown(
        f"### {title}"
    )

    st.caption(
        subtitle
    )

    series_column = (
        p3_find_series(
            series_name
        )
    )

    if series_column is None:

        st.warning(
            "Series not found in the dataset."
        )

        return

    # For every financial year,
    # select the same month
    chart_df = p3_data[
        p3_data["CalendarMonth"]
        == p3_month_number
    ].copy()

    chart_df = chart_df[
        chart_df["FYStartYear"]
        >= 2000
    ]

    chart_df = chart_df[
        chart_df[series_column]
        .notna()
    ]

    chart_df = chart_df.sort_values(
        "FYStartYear"
    )

    if chart_df.empty:

        st.warning(
            "No historical observations "
            "available for this month."
        )

        return

    fig = go.Figure()

    fig.add_trace(
        go.Scatter(
            x=chart_df[
                "FYStartYear"
            ],

            y=chart_df[
                series_column
            ],

            mode="lines",

            line=dict(
                color="#4A83D8",
                width=2.5
            ),

            hovertemplate=(
                "FY starting %{x}<br>"
                "₹ crore: %{y:,.0f}"
                "<extra></extra>"
            )
        )
    )

    # Selected FY marker
    if (
        not p3_selected_data.empty
        and series_column
        in p3_selected_data.columns
    ):

        selected_value = (
            p3_selected_data[
                series_column
            ].iloc[0]
        )

        if pd.notna(
            selected_value
        ):

            fig.add_trace(
                go.Scatter(
                    x=[
                        p3_selected_start_year
                    ],

                    y=[
                        selected_value
                    ],

                    mode="markers",

                    marker=dict(
                        color="#173F73",
                        size=9
                    ),

                    name="Selected FY",

                    hovertemplate=(
                        "Selected FY<br>"
                        "₹ crore: %{y:,.0f}"
                        "<extra></extra>"
                    )
                )
            )

    fig.update_layout(
        height=270,

        margin=dict(
            l=45,
            r=15,
            t=15,
            b=40
        ),

        plot_bgcolor="white",

        paper_bgcolor="white",

        showlegend=False,

        font=dict(
            family="Arial",
            size=11,
            color="#555555"
        ),

        xaxis=dict(
            title=None,

            showgrid=False,

            tickmode="linear",

            dtick=5,

            tickformat="d",

            range=[
                2000,
                2027
            ]
        ),

        yaxis=dict(
            title=None,

            showgrid=True,

            gridcolor="#D9D9D9",

            zeroline=True,

            zerolinecolor="#999999",

            tickformat=","
        )
    )

    st.plotly_chart(
        fig,
        use_container_width=True,
        config={
            "displayModeBar": False
        }
    )

    # Selected financial year value
    if (
        not p3_selected_data.empty
        and series_column
        in p3_selected_data.columns
    ):

        selected_value = (
            p3_selected_data[
                series_column
            ].iloc[0]
        )

        if pd.notna(
            selected_value
        ):

            st.markdown(
                f"**₹ {selected_value:,.0f} crore "
                f"· {p3_selected_fy} · "
                f"{p3_selected_month}**"
            )

        else:

            st.warning(
                "No published observation for "
                "this FY/month combination."
            )

    else:

        st.warning(
            "No observation available for "
            "the selected financial year/month."
        )

    st.caption(
        "Source: RBI DBIE fiscal data compilation · "
        "Measure of India · ₹ crore"
    )


# ------------------------------------------------------------
# CHART LAYOUT
# ------------------------------------------------------------

p3_col1, p3_col2 = st.columns(
    2,
    gap="large"
)


# REVENUE RECEIPTS
with p3_col1:

    p3_draw_chart(
        title="Revenue receipts",
        series_name=(
            P3_SERIES_MAP[
                "Revenue receipts"
            ]
        ),
        subtitle=(
            "₹ crore · cumulative from April"
        )
    )


# TOTAL EXPENDITURE
with p3_col2:

    p3_draw_chart(
        title="Total expenditure",
        series_name=(
            P3_SERIES_MAP[
                "Total expenditure"
            ]
        ),
        subtitle=(
            "₹ crore · cumulative from April"
        )
    )


# FISCAL DEFICIT
with p3_col1:

    p3_draw_chart(
        title="Fiscal deficit",
        series_name=(
            P3_SERIES_MAP[
                "Fiscal deficit"
            ]
        ),
        subtitle=(
            "₹ crore · cumulative from April"
        )
    )


# CAPITAL EXPENDITURE
with p3_col2:

    p3_draw_chart(
        title="Capital expenditure",
        series_name=(
            P3_SERIES_MAP[
                "Capital expenditure"
            ]
        ),
        subtitle=(
            "₹ crore · cumulative from April"
        )
    )


# ------------------------------------------------------------
# ADDITIONAL FISCAL INDICATORS
# ------------------------------------------------------------

st.markdown("---")

st.markdown(
    "### Additional fiscal indicators"
)

p3_col1, p3_col2 = st.columns(
    2,
    gap="large"
)


with p3_col1:

    p3_draw_chart(
        title="Revenue expenditure",
        series_name=(
            P3_SERIES_MAP[
                "Revenue expenditure"
            ]
        ),
        subtitle=(
            "₹ crore · cumulative from April"
        )
    )


with p3_col2:

    p3_draw_chart(
        title="Interest payments",
        series_name=(
            P3_SERIES_MAP[
                "Interest payments"
            ]
        ),
        subtitle=(
            "₹ crore · cumulative from April"
        )
    )


with p3_col1:

    p3_draw_chart(
        title="Revenue deficit",
        series_name=(
            P3_SERIES_MAP[
                "Revenue deficit"
            ]
        ),
        subtitle=(
            "₹ crore · cumulative from April"
        )
    )


with p3_col2:

    p3_draw_chart(
        title="Primary deficit",
        series_name=(
            P3_SERIES_MAP[
                "Primary deficit"
            ]
        ),
        subtitle=(
            "₹ crore · cumulative from April"
        )
    )


# ------------------------------------------------------------
# SELECTED PERIOD DATA TABLE
# ------------------------------------------------------------

st.markdown("---")

st.markdown(
    "### Selected period — data table"
)

if not p3_selected_data.empty:

    p3_table_rows = []

    for indicator, names in (
        P3_SERIES_MAP.items()
    ):

        column_name = (
            p3_find_series(
                names
            )
        )

        if column_name is None:

            continue

        value = (
            p3_selected_data[
                column_name
            ].iloc[0]
        )

        if pd.notna(
            value
        ):

            p3_table_rows.append(
                {
                    "Indicator": indicator,
                    "Value (₹ crore)": value
                }
            )

    if p3_table_rows:

        p3_table = pd.DataFrame(
            p3_table_rows
        )

        st.dataframe(
            p3_table,
            use_container_width=True,
            hide_index=True
        )

        st.download_button(
            "📥 Download selected fiscal data",

            data=p3_table.to_csv(
                index=False
            ),

            file_name=(
                "India_Public_Finances_"
                + p3_selected_fy
                + "_"
                + p3_selected_month
                + ".csv"
            ),

            mime="text/csv",

            key="p3_download"
        )

else:

    st.info(
        "The selected FY/month has no published observation."
    )


# ------------------------------------------------------------
# HISTORICAL DATA TABLE
# ------------------------------------------------------------

st.markdown("---")

st.markdown(
    "### Historical fiscal data"
)

p3_historical_rows = []

for index, row in p3_data.iterrows():

    if (
        row["CalendarMonth"]
        != p3_month_number
    ):

        continue

    historical_record = {
        "Financial year": row[
            "FinancialYear"
        ],

        "Month": p3_selected_month
    }

    for indicator, names in (
        P3_SERIES_MAP.items()
    ):

        column_name = (
            p3_find_series(
                names
            )
        )

        if (
            column_name is not None
            and pd.notna(
                row[column_name]
            )
        ):

            historical_record[
                indicator
            ] = row[
                column_name
            ]

    p3_historical_rows.append(
        historical_record
    )


if p3_historical_rows:

    p3_historical_table = (
        pd.DataFrame(
            p3_historical_rows
        )
    )

    st.dataframe(
        p3_historical_table.sort_values(
            "Financial year",
            ascending=False
        ),

        use_container_width=True,

        hide_index=True
    )

    st.download_button(
        "📥 Download historical fiscal data",

        data=(
            p3_historical_table
            .to_csv(
                index=False
            )
        ),

        file_name=(
            "India_Public_Finances_"
            + p3_selected_month
            + "_Historical.csv"
        ),

        mime="text/csv",

        key="p3_historical_download"
    )


# ------------------------------------------------------------
# SOURCE / METHODOLOGY
# ------------------------------------------------------------

st.markdown("---")

st.markdown(
    "### Data source and methodology"
)

st.markdown("""
**Primary underlying source:** Reserve Bank of India,
Database on Indian Economy (DBIE), Union Government
Accounts at a Glance, sourced from CGA releases.

**Data access source:** Measure of India — a compilation
of RBI DBIE fiscal data in a downloadable JSON format.

**Coverage:** Historical monthly observations beginning
in 2000, subject to missing observations in the source.

**Units:** ₹ crore.

**Frequency:** Monthly.

**Transformation:** Fiscal figures are cumulative from
April to the selected month of each financial year.
The charts compare the same month across financial years.

**Interpretation:** These are cumulative figures—not
monthly standalone flows. For example, selecting July
shows April through July cumulative figures.

**Data quality:** Some historical months are marked
missing by the compiler where source figures were
repeated or failed reconciliation checks. Missing
observations are not converted to zero.
""")

st.markdown(
    f"""
**Data compilation source:** [Measure of India]({P3_SOURCE_PAGE})

**Underlying official source:** [Reserve Bank of India]({P3_OFFICIAL_RBI})

**Dataset vintage:** {p3_vintage}

**Latest available period in dataset:** {p3_latest_period}
"""
)

st.caption(
    "India Economic Dashboard · Part 3 · "
    "Public finances and fiscal position"
)
