
import streamlit as st
import pandas as pd
import requests
import plotly.express as px
from datetime import datetime

# ============================================================
# INDIA ECONOMIC DASHBOARD
# PART 1: GROWTH AND INFLATION
# ============================================================

st.set_page_config(
    page_title="India Economic Dashboard",
    page_icon="🇮🇳",
    layout="wide"
)

# -------------------- STYLE --------------------
st.markdown("""
<style>
    .block-container {
        padding-top: 2rem;
        padding-bottom: 2rem;
    }

    h1 {
        color: #174A7E !important;
        font-size: 36px !important;
    }

    h2, h3 {
        color: #1F2937 !important;
    }

    .latest-value {
        color: #174A7E;
        font-weight: 700;
        font-size: 14px;
    }

    .source {
        color: #52677D;
        font-size: 12px;
    }
</style>
""", unsafe_allow_html=True)


# ============================================================
# DASHBOARD SETTINGS
# ============================================================

COUNTRY_CODE = "IND"
START_YEAR = 2000
END_YEAR = 2026

WORLD_BANK_API = "https://api.worldbank.org/v2"


# ============================================================
# INDIA ECONOMIC INDICATORS - PART 1
# ============================================================

INDICATORS = {
    "GDP Growth": {
        "code": "NY.GDP.MKTP.KD.ZG",
        "title": "Real GDP growth",
        "unit": "Year over year, %",
        "frequency": "Annual",
        "source": "World Bank – World Development Indicators",
        "color": "#4A83D8"
    },

    "Inflation": {
        "code": "FP.CPI.TOTL.ZG",
        "title": "Headline inflation",
        "unit": "Year over year, %",
        "frequency": "Annual",
        "source": "World Bank – World Development Indicators",
        "color": "#4A83D8"
    },

    "Industry Growth": {
        "code": "NV.IND.TOTL.KD.ZG",
        "title": "Industrial value-added growth",
        "unit": "Year over year, %",
        "frequency": "Annual",
        "source": "World Bank – World Development Indicators",
        "color": "#4A83D8"
    },

    "Manufacturing Growth": {
        "code": "NV.IND.MANF.KD.ZG",
        "title": "Manufacturing value-added growth",
        "unit": "Year over year, %",
        "frequency": "Annual",
        "source": "World Bank – World Development Indicators",
        "color": "#4A83D8"
    }
}


# ============================================================
# FETCH DATA FROM WORLD BANK
# ============================================================

@st.cache_data(ttl=86400)
def fetch_indicator(indicator_code):

    url = (
        f"{WORLD_BANK_API}/country/{COUNTRY_CODE}/indicator/"
        f"{indicator_code}"
    )

    params = {
        "format": "json",
        "date": f"{START_YEAR}:{END_YEAR}",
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
        return pd.DataFrame(columns=["Year", "Value"])

    records = []

    for item in result[1]:

        if item["value"] is not None:

            records.append({
                "Year": int(item["date"]),
                "Value": float(item["value"])
            })

    df = pd.DataFrame(records)

    if not df.empty:
        df = df.sort_values("Year")

    return df


# ============================================================
# LOAD INDIA DATA
# ============================================================

@st.cache_data(ttl=86400)
def load_all_data():

    all_data = {}

    for name, info in INDICATORS.items():

        try:
            all_data[name] = fetch_indicator(info["code"])

        except Exception as e:
            all_data[name] = pd.DataFrame(
                columns=["Year", "Value"]
            )

    return all_data


# ============================================================
# HEADER
# ============================================================

st.title("🇮🇳 India · Growth and inflation")

st.markdown("""
Monitoring India's economic growth, inflation and industrial performance
through historical economic data.
""")

st.markdown("---")


# ============================================================
# REFRESH CONTROLS
# ============================================================

col1, col2, col3 = st.columns([1, 1, 2])

with col1:

    if st.button("🔄 Refresh data now"):

        st.cache_data.clear()

        st.rerun()

with col2:

    st.write(f"**Historical period:** {START_YEAR}–{END_YEAR}")

with col3:

    st.write(
        "**Data source:** World Bank – World Development Indicators"
    )


# ============================================================
# REFRESH TIMESTAMP
# ============================================================

refresh_time = datetime.now().strftime(
    "%d %b %Y, %H:%M:%S"
)

st.caption(
    f"Dashboard session loaded: {refresh_time}"
)

st.caption(
    "The dashboard refresh time is separate from the latest "
    "observation date published for each indicator."
)

st.markdown("---")


# ============================================================
# LOAD DATA
# ============================================================

with st.spinner("Retrieving India's historical economic data..."):

    data = load_all_data()


# ============================================================
# CHART FUNCTION
# ============================================================

def display_chart(indicator_name):

    info = INDICATORS[indicator_name]

    df = data[indicator_name].copy()

    st.subheader(info["title"])

    st.caption(
        f"{info['unit']} | Frequency: {info['frequency']}"
    )

    if df.empty:

        st.error(
            "Data could not be retrieved. "
            "Please try refreshing the dashboard."
        )

        return

    # Latest observation
    latest = df.iloc[-1]

    latest_year = int(latest["Year"])

    latest_value = latest["Value"]

    # Create chart
    fig = px.line(
        df,
        x="Year",
        y="Value"
    )

    fig.update_traces(
        line=dict(
            color=info["color"],
            width=2.5
        )
    )

    fig.update_layout(
        height=320,
        margin=dict(
            l=5,
            r=5,
            t=10,
            b=10
        ),
        xaxis_title="",
        yaxis_title="",
        plot_bgcolor="white",
        paper_bgcolor="white",
        showlegend=False,
        hovermode="x unified",
        xaxis=dict(
            showgrid=False,
            tickmode="linear",
            dtick=5
        ),
        yaxis=dict(
            showgrid=True,
            gridcolor="#D9D9D9",
            zeroline=True,
            zerolinecolor="#999999"
        )
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    # Latest value
    st.markdown(
        f"""
        <div class="latest-value">
            {latest_value:.2f}% · {latest_year}
        </div>
        """,
        unsafe_allow_html=True
    )

    # Source
    st.caption(
        f"Source: {info['source']} | "
        f"Indicator: {info['code']}"
    )


# ============================================================
# INDIA DASHBOARD - 2 x 2 CHART LAYOUT
# ============================================================

# Row 1
col1, col2 = st.columns(2)

with col1:
    display_chart("GDP Growth")

with col2:
    display_chart("Inflation")


# Row 2
col3, col4 = st.columns(2)

with col3:
    display_chart("Industry Growth")

with col4:
    display_chart("Manufacturing Growth")


# ============================================================
# HISTORICAL DATA
# ============================================================

st.markdown("---")

st.header("Historical data")

selected_indicator = st.selectbox(
    "Choose an indicator",
    list(INDICATORS.keys())
)

selected_df = data[selected_indicator].copy()

if not selected_df.empty:

    selected_df["Year"] = selected_df["Year"].astype(int)

    selected_df = selected_df.sort_values(
        "Year",
        ascending=False
    )

    st.dataframe(
        selected_df,
        use_container_width=True,
        hide_index=True
    )

    csv_file = selected_df.to_csv(
        index=False
    ).encode("utf-8")

    st.download_button(
        "Download historical data as CSV",
        data=csv_file,
        file_name=f"India_{selected_indicator.replace(' ', '_')}.csv",
        mime="text/csv"
    )


# ============================================================
# SOURCES & METHODOLOGY
# ============================================================

st.markdown("---")

st.header("Sources and methodology")

st.markdown("""
**Country:** India

**Historical period:** 2000–2026, subject to availability.

**Source:** World Bank – World Development Indicators.

**GDP growth:** Annual percentage growth in real GDP.

**Headline inflation:** Annual percentage change in consumer prices.

**Industrial growth:** Annual growth in industry value added.

**Manufacturing growth:** Annual growth in manufacturing value added.

Data are retrieved from the World Bank API. The dashboard displays
actual published observations and does not create artificial data
for missing years.
""")

st.markdown("### Official data links")

st.markdown("""
- [India GDP Growth – World Bank](https://data.worldbank.org/indicator/NY.GDP.MKTP.KD.ZG?locations=IN)
- [India Inflation – World Bank](https://data.worldbank.org/indicator/FP.CPI.TOTL.ZG?locations=IN)
- [India Industry Growth – World Bank](https://data.worldbank.org/indicator/NV.IND.TOTL.KD.ZG?locations=IN)
- [India Manufacturing Growth – World Bank](https://data.worldbank.org/indicator/NV.IND.MANF.KD.ZG?locations=IN)
- [World Bank API documentation](https://datahelpdesk.worldbank.org/knowledgebase/articles/898599-indicator-api-queries)
""")

st.markdown("---")

st.caption(
    "India Economic Dashboard | International Finance Assignment"
)
