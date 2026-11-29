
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

# -------------------- DESIGN --------------------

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
# SETTINGS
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
        "source": "World Bank · WDI",
        "color": "#4A83D8"
    },

    "Inflation": {
        "code": "FP.CPI.TOTL.ZG",
        "title": "Headline inflation",
        "subtitle": "Year over year, %",
        "source": "World Bank · WDI",
        "color": "#4A83D8"
    },

    "Industry Growth": {
        "code": "NV.IND.TOTL.KD.ZG",
        "title": "Industrial value-added growth",
        "subtitle": "Year over year, %",
        "source": "World Bank · WDI",
        "color": "#4A83D8"
    },

    "Manufacturing Growth": {
        "code": "NV.IND.MANF.KD.ZG",
        "title": "Manufacturing value-added growth",
        "subtitle": "Year over year, %",
        "source": "World Bank · WDI",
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
# YEAR DROPDOWNS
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

if start_year > end_year:

    st.error("Start year cannot be greater than end year.")

    st.stop()


# =========================================================
# REFRESH
# =========================================================

if refresh_clicked:

    st.cache_data.clear()

    st.rerun()


# =========================================================
# DATA STATUS
# =========================================================

refresh_time = datetime.now().strftime(
    "%d %b %Y · %H:%M:%S"
)

st.caption(
    f"Selected period: {start_year}–{end_year}  |  "
    f"Dashboard refresh: {refresh_time}  |  "
    f"Source: World Bank · World Development Indicators"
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

    # Apply selected year range
    df = df[
        (df["Year"] >= start_year) &
        (df["Year"] <= end_year)
    ]

    st.markdown(
        f"### {info['title']}"
    )

    st.caption(info["subtitle"])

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

    # Create compact chart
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
            tickmode="auto",
            nticks=6,
            tickfont=dict(size=10),
            linecolor="#CCCCCC"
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

    st.plotly_chart(
        fig,
        use_container_width=True,
        config={
            "displayModeBar": False
        }
    )

    # Latest observation in the selected range
    latest = df.iloc[-1]

    st.markdown(
        f"""
        <div class="latest-value">
            {latest['Value']:.1f} · {int(latest['Year'])}
        </div>
        """,
        unsafe_allow_html=True
    )

    st.caption(
        f"Source: {info['source']} | "
        f"Indicator: {info['code']}"
    )


# =========================================================
# DASHBOARD LAYOUT
# 2 x 2 COMPACT FORMAT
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


# =========================================================
# SOURCES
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

Source: World Bank World Development Indicators. Data are retrieved
through the official World Bank API. No missing observations are
interpolated or artificially generated.
""")

st.markdown("""
**Official indicator links**

- [GDP Growth](https://data.worldbank.org/indicator/NY.GDP.MKTP.KD.ZG?locations=IN)
- [Inflation](https://data.worldbank.org/indicator/FP.CPI.TOTL.ZG?locations=IN)
- [Industry Growth](https://data.worldbank.org/indicator/NV.IND.TOTL.KD.ZG?locations=IN)
- [Manufacturing Growth](https://data.worldbank.org/indicator/NV.IND.MANF.KD.ZG?locations=IN)
""")

st.caption(
    "India Economic Dashboard · International Finance Project"
)
