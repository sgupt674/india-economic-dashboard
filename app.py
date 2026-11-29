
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
# INTEREST RATES AND PUBLIC FINANCES
# REVISED VERSION
# =========================================================

import time
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


st.markdown("---")

st.title("India · Interest rates and public finances")


# =========================================================
# INDICATORS
# =========================================================

PART2_INDICATORS = {

    "Lending Interest Rate": {
        "code": "FR.INR.LEND",
        "title": "Lending interest rate",
        "subtitle": "Percent · Annual",
        "source": "World Bank WDI · IMF",
        "color": "#4A83D8",
        "unit": "%"
    },

    "Government Debt": {
        "code": "GC.DOD.TOTL.GD.ZS",
        "title": "Central government debt",
        "subtitle": "Percent of GDP",
        "source": "World Bank WDI · IMF Government Finance Statistics",
        "color": "#4A83D8",
        "unit": "% of GDP"
    },

    "Fiscal Balance": {
        "code": "GC.NLD.TOTL.GD.ZS",
        "title": "Government fiscal balance",
        "subtitle": "Percent of GDP · Negative = deficit",
        "source": "World Bank WDI · IMF Government Finance Statistics",
        "color": "#4A83D8",
        "unit": "% of GDP"
    },

    "Domestic Credit Growth": {
        "code": "FM.AST.DOMO.ZG.M3",
        "title": "Domestic credit growth",
        "subtitle": "Annual growth, %",
        "source": "World Bank WDI · IMF International Financial Statistics",
        "color": "#4A83D8",
        "unit": "%"
    }
}


# =========================================================
# ROBUST HTTP SESSION
# =========================================================

def create_world_bank_session():

    session = requests.Session()

    retry_strategy = Retry(
        total=4,
        connect=4,
        read=4,
        status=4,
        backoff_factor=1.5,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["GET"]
    )

    adapter = HTTPAdapter(
        max_retries=retry_strategy
    )

    session.mount("https://", adapter)
    session.mount("http://", adapter)

    session.headers.update({
        "User-Agent": "IndiaEconomicDashboard/1.0"
    })

    return session


# =========================================================
# FETCH DATA
# =========================================================

@st.cache_data(ttl=21600)
def fetch_part2_indicator(indicator_code):

    session = create_world_bank_session()

    url = (
        f"https://api.worldbank.org/v2/country/IND/"
        f"indicator/{indicator_code}"
    )

    params = {
        "format": "json",
        "date": "2000:2026",
        "per_page": 1000
    }

    response = session.get(
        url,
        params=params,
        timeout=(15, 60)
    )

    response.raise_for_status()

    result = response.json()

    if not isinstance(result, list) or len(result) < 2:

        raise ValueError(
            "Unexpected response received from World Bank API."
        )

    if result[1] is None:

        return pd.DataFrame(
            columns=["Year", "Value"]
        )

    records = []

    for item in result[1]:

        if item.get("value") is not None:

            records.append({
                "Year": int(item["date"]),
                "Value": float(item["value"])
            })

    df = pd.DataFrame(records)

    if not df.empty:

        df = (
            df.sort_values("Year")
            .reset_index(drop=True)
        )

    return df


# =========================================================
# LOAD PART 2
# =========================================================

@st.cache_data(ttl=21600)
def load_part2_data():

    results = {}
    errors = {}

    for name, info in PART2_INDICATORS.items():

        try:

            results[name] = fetch_part2_indicator(
                info["code"]
            )

        except Exception as error:

            results[name] = pd.DataFrame(
                columns=["Year", "Value"]
            )

            errors[name] = str(error)

    return results, errors


# =========================================================
# REFRESH CONTROL
# =========================================================

part2_refresh_col1, part2_refresh_col2 = st.columns(
    [1, 4]
)

with part2_refresh_col1:

    part2_refresh_clicked = st.button(
        "🔄 Refresh Part 2",
        key="part2_refresh"
    )

if part2_refresh_clicked:

    st.cache_data.clear()

    st.rerun()


# =========================================================
# LOAD DATA
# =========================================================

with st.spinner("Loading Part 2 economic data..."):

    part2_data, part2_errors = load_part2_data()


# =========================================================
# PART 2 CHART FUNCTION
# =========================================================

def draw_part2_chart(indicator_name):

    info = PART2_INDICATORS[indicator_name]

    df = part2_data[indicator_name].copy()

    # Filter using the same year dropdowns as Part 1
    df = df[
        (df["Year"] >= start_year) &
        (df["Year"] <= end_year)
    ]

    st.markdown(
        f"### {info['title']}"
    )

    st.caption(
        info["subtitle"]
    )

    # -----------------------------------------------------
    # DATA ERROR / EMPTY DATA
    # -----------------------------------------------------

    if df.empty:

        if indicator_name in part2_errors:

            st.error(
                "Unable to retrieve this series after "
                "multiple connection attempts."
            )

            st.caption(
                f"Error details: {part2_errors[indicator_name]}"
            )

        else:

            st.warning(
                f"No published observations for "
                f"{start_year}–{end_year}."
            )

        return


    # -----------------------------------------------------
    # X-AXIS LABELS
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

    tickvals = sorted(set(tickvals))


    # -----------------------------------------------------
    # CHART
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
                "Value: %{y:.2f}"
                "<extra></extra>"
            )
        )
    )


    # -----------------------------------------------------
    # COMPACT LAYOUT
    # -----------------------------------------------------

    fig.update_layout(

        height=220,

        margin=dict(
            l=35,
            r=5,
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
            tickvals=tickvals,
            ticktext=[
                str(year) for year in tickvals
            ],
            tickfont=dict(size=9),
            linecolor="#CCCCCC",
            range=[
                start_year,
                end_year
            ]
        ),

        yaxis=dict(
            title=None,
            showgrid=True,
            gridcolor="#D9D9D9",
            zeroline=True,
            zerolinecolor="#AAAAAA",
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

    latest_year = int(latest["Year"])

    latest_value = float(latest["Value"])

    st.markdown(
        f"""
        <div class="latest-value">
            {latest_value:.2f} · {latest_year}
        </div>
        """,
        unsafe_allow_html=True
    )


    # -----------------------------------------------------
    # DATA COVERAGE
    # -----------------------------------------------------

    st.caption(
        f"Latest observation available: {latest_year}"
    )

    st.caption(
        f"Source: {info['source']} | "
        f"Indicator: {info['code']}"
    )


# =========================================================
# 2 x 2 PART 2 DASHBOARD
# =========================================================

part2_col1, part2_col2 = st.columns(
    2,
    gap="medium"
)

with part2_col1:

    draw_part2_chart(
        "Lending Interest Rate"
    )

with part2_col2:

    draw_part2_chart(
        "Government Debt"
    )


part2_col3, part2_col4 = st.columns(
    2,
    gap="medium"
)

with part2_col3:

    draw_part2_chart(
        "Fiscal Balance"
    )

with part2_col4:

    draw_part2_chart(
        "Domestic Credit Growth"
    )


# =========================================================
# PART 2 DATA TABLE
# =========================================================

st.markdown("---")

st.markdown("### Part 2 · Historical data")

part2_selected_indicator = st.selectbox(
    "Select indicator",
    list(PART2_INDICATORS.keys()),
    key="part2_historical_indicator"
)

part2_historical_df = part2_data[
    part2_selected_indicator
].copy()

part2_historical_df = part2_historical_df[
    (part2_historical_df["Year"] >= start_year) &
    (part2_historical_df["Year"] <= end_year)
]

part2_historical_df = part2_historical_df.sort_values(
    "Year",
    ascending=False
)

if not part2_historical_df.empty:

    st.dataframe(
        part2_historical_df,
        use_container_width=True,
        hide_index=True,
        height=250
    )

    st.download_button(
        "Download Part 2 historical data",
        data=part2_historical_df.to_csv(index=False),
        file_name=(
            f"India_{part2_selected_indicator}.csv"
        ),
        mime="text/csv",
        key="part2_download"
    )

else:

    st.info(
        "No data available for the selected period."
    )


# =========================================================
# SOURCES & METHODOLOGY
# =========================================================

st.markdown("---")

st.markdown("### Part 2 · Sources and methodology")

st.markdown("""
**Lending interest rate**

Annual bank lending interest rate (%). This is the average
lending rate charged by banks and is not the RBI policy repo rate.

**Central government debt**

Central government debt as a percentage of GDP. Debt is a
stock measure, not an annual fiscal deficit.

**Government fiscal balance**

Net lending (+) / net borrowing (-) as a percentage of GDP.
Negative observations indicate government borrowing/deficit.

**Domestic credit growth**

Annual growth in claims on other sectors of the domestic
economy relative to broad money.
""")

st.markdown("""
**Official data links**

- [Lending interest rate](https://data.worldbank.org/indicator/FR.INR.LEND?locations=IN)
- [Central government debt](https://data.worldbank.org/indicator/GC.DOD.TOTL.GD.ZS?locations=IN)
- [Government fiscal balance](https://data.worldbank.org/indicator/GC.NLD.TOTL.GD.ZS?locations=IN)
- [Domestic credit growth](https://data.worldbank.org/indicator/FM.AST.DOMO.ZG.M3?locations=IN)
- [RBI Database on Indian Economy](https://data.rbi.org.in/DBIE/)
""")

st.caption(
    "Part 2 · India Economic Dashboard · International Finance Project"
)
