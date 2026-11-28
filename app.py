import streamlit as st
import requests
import pandas as pd
import re
from datetime import datetime
from zoneinfo import ZoneInfo

# ============================================================
# PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="India Economic & Financial Dashboard",
    page_icon="🇮🇳",
    layout="wide"
)

st.title("🇮🇳 India Economic & Financial Dashboard")
st.markdown(
    "Monitoring India's economy, financial markets, currencies and weather"
)

st.caption(
    "Historical macroeconomic data: World Bank | "
    "USD/INR historical data: FRED | "
    "Policy rates: RBI | Weather: Open-Meteo"
)

# ============================================================
# CONSTANTS
# ============================================================

WB_BASE = "https://api.worldbank.org/v2/country/IND/indicator/"
RBI_URL = "https://www.rbi.org.in/"
FRED_USDINR_URL = "https://fred.stlouisfed.org/graph/fredgraph.csv?id=DEXINUS"

DELHI_LAT = 28.6139
DELHI_LON = 77.2090

# ============================================================
# HELPER FUNCTIONS
# ============================================================

def safe_get(url, params=None, timeout=30):
    try:
        response = requests.get(
            url,
            params=params,
            timeout=timeout,
            headers={"User-Agent": "IndiaEconomicDashboard/1.0"}
        )
        response.raise_for_status()
        return response
    except Exception as e:
        st.warning(f"Data connection issue: {e}")
        return None


# ============================================================
# WORLD BANK DATA
# ============================================================

@st.cache_data(ttl=86400)
def get_world_bank_data(indicator_code, indicator_name):

    url = WB_BASE + indicator_code

    params = {
        "format": "json",
        "per_page": 1000,
        "date": "2000:2025"
    }

    response = safe_get(url, params=params)

    if response is None:
        return pd.DataFrame()

    try:
        json_data = response.json()

        if not isinstance(json_data, list) or len(json_data) < 2:
            return pd.DataFrame()

        observations = json_data[1]

        if observations is None:
            return pd.DataFrame()

        records = []

        for item in observations:
            if item.get("value") is not None:
                records.append({
                    "Year": int(item["date"]),
                    "Value": float(item["value"]),
                    "Indicator": indicator_name
                })

        df = pd.DataFrame(records)

        if not df.empty:
            df = df.sort_values("Year").reset_index(drop=True)

        return df

    except Exception as e:
        st.warning(f"Could not process {indicator_name}: {e}")
        return pd.DataFrame()


# ============================================================
# RBI CURRENT POLICY RATES
# ============================================================

@st.cache_data(ttl=3600)
def get_rbi_rates():

    response = safe_get(RBI_URL)

    if response is None:
        return {}

    html = response.text

    patterns = {
        "Policy Repo Rate": r"Policy Repo Rate.*?([\d.]+)\s*%",
        "Standing Deposit Facility": r"Standing Deposit Facility.*?([\d.]+)\s*%",
        "Marginal Standing Facility": r"Marginal Standing Facility.*?([\d.]+)\s*%",
        "Bank Rate": r"Bank Rate.*?([\d.]+)\s*%",
        "Cash Reserve Ratio": r"Cash Reserve Ratio.*?([\d.]+)\s*%",
        "Statutory Liquidity Ratio": r"Statutory Liquidity Ratio.*?([\d.]+)\s*%"
    }

    rates = {}

    for name, pattern in patterns.items():

        match = re.search(
            pattern,
            html,
            flags=re.IGNORECASE | re.DOTALL
        )

        if match:
            try:
                rates[name] = float(match.group(1))
            except:
                pass

    return rates


# ============================================================
# HISTORICAL USD / INR
# ============================================================

@st.cache_data(ttl=86400)
def get_usd_inr_history():

    response = safe_get(FRED_USDINR_URL)

    if response is None:
        return pd.DataFrame()

    try:
        df = pd.read_csv(
            pd.io.common.StringIO(response.text)
        )

        if df.empty:
            return pd.DataFrame()

        date_column = df.columns[0]
        value_column = df.columns[1]

        df = df.rename(
            columns={
                date_column: "Date",
                value_column: "INR per USD"
            }
        )

        df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
        df["INR per USD"] = pd.to_numeric(
            df["INR per USD"],
            errors="coerce"
        )

        df = df.dropna().sort_values("Date")

        return df

    except Exception as e:
        st.warning(f"USD/INR historical data unavailable: {e}")
        return pd.DataFrame()


# ============================================================
# WEATHER DATA - OPEN METEO
# ============================================================

@st.cache_data(ttl=1800)
def get_delhi_weather():

    url = "https://api.open-meteo.com/v1/forecast"

    params = {
        "latitude": DELHI_LAT,
        "longitude": DELHI_LON,
        "current": (
            "temperature_2m,relative_humidity_2m,"
            "apparent_temperature,precipitation,wind_speed_10m"
        ),
        "daily": (
            "temperature_2m_max,temperature_2m_min,"
            "precipitation_sum,weather_code"
        ),
        "timezone": "Asia/Kolkata",
        "forecast_days": 7
    }

    response = safe_get(url, params=params)

    if response is None:
        return None

    try:
        return response.json()

    except Exception:
        return None


# ============================================================
# DATA REFRESH CONTROL
# ============================================================

if st.sidebar.button("🔄 Refresh data"):

    get_world_bank_data.clear()
    get_rbi_rates.clear()
    get_usd_inr_history.clear()
    get_delhi_weather.clear()

    st.cache_data.clear()

    st.rerun()


st.sidebar.markdown("---")
st.sidebar.subheader("Dashboard Coverage")

st.sidebar.markdown("""
🇮🇳 **India**

🏦 RBI — Monetary policy

📈 World Bank — Economic indicators

💱 FRED — Historical USD/INR

🌦️ Open-Meteo — Weather
""")

st.sidebar.caption(
    "Data sources and observation dates are displayed within each section."
)


# ============================================================
# SECTION A — MONETARY POLICY
# ============================================================

st.header("A. Monetary Policy & Financial Conditions")

st.caption("Source: Reserve Bank of India")

rates = get_rbi_rates()

if rates:

    rate_columns = st.columns(3)

    rate_names = list(rates.keys())

    for i, name in enumerate(rate_names):

        with rate_columns[i % 3]:

            st.metric(
                label=name,
                value=f"{rates[name]:.2f}%"
            )

else:

    st.warning(
        "RBI rates could not be automatically detected. "
        "Please verify current rates directly with RBI."
    )

st.markdown(
    f"[Open Reserve Bank of India official website]({RBI_URL})"
)

st.info(
    "These are current rates retrieved from the RBI website. "
    "Historical policy-rate charts will be added in a later stage."
)


# ============================================================
# SECTION B — CURRENCY MONITOR
# ============================================================

st.header("B. Indian Rupee Currency Monitor")

st.info(
    "**Quotation convention:** INR per 1 unit of foreign currency. "
    "For example, INR per USD means the number of Indian rupees "
    "required to purchase one US dollar."
)

st.subheader("Current currency reference rates")

fx_columns = st.columns(4)

fx_labels = [
    "INR per USD",
    "INR per EUR",
    "INR per AED",
    "INR per KWD"
]

# Existing RBI homepage parser may contain current values.
# If it detects them, show those values.
fx_values = {
    "INR per USD": None,
    "INR per EUR": None,
    "INR per AED": None,
    "INR per KWD": None
}

# Try to parse current FX rates from RBI homepage
@st.cache_data(ttl=3600)
def get_rbi_fx():

    response = safe_get(RBI_URL)

    if response is None:
        return {}

    html = response.text

    patterns = {
        "INR per USD": r"USD.*?([\d.]+)",
        "INR per EUR": r"EUR.*?([\d.]+)",
        "INR per AED": r"AED.*?([\d.]+)"
    }

    result = {}

    for currency, pattern in patterns.items():

        matches = re.findall(
            pattern,
            html,
            flags=re.IGNORECASE | re.DOTALL
        )

        if matches:
            try:
                result[currency] = float(matches[-1])
            except:
                pass

    return result


rbi_fx = get_rbi_fx()

for currency in rbi_fx:
    fx_values[currency] = rbi_fx[currency]

for i, currency in enumerate(fx_labels):

    with fx_columns[i]:

        value = fx_values.get(currency)

        if value is not None:

            st.metric(
                currency,
                f"₹{value:,.4f}"
            )

        else:

            st.metric(
                currency,
                "Not available"
            )

        if currency == "INR per KWD":
            st.caption(
                "KWD will be added after a suitable "
                "historical/current source is verified."
            )


# ============================================================
# USD/INR HISTORICAL CHART
# ============================================================

st.subheader("Historical USD/INR Exchange Rate")

usd_inr = get_usd_inr_history()

if not usd_inr.empty:

    st.line_chart(
        usd_inr.set_index("Date")["INR per USD"],
        height=400
    )

    latest_fx = usd_inr.iloc[-1]

    st.metric(
        "Latest available USD/INR observation",
        f"₹{latest_fx['INR per USD']:.4f}",
        help="Historical series published through FRED"
    )

    st.caption(
        f"Latest observation date: "
        f"{latest_fx['Date'].strftime('%d %B %Y')}"
    )

    with st.expander("View USD/INR historical data"):

        st.dataframe(
            usd_inr,
            use_container_width=True,
            hide_index=True
        )

else:

    st.warning(
        "Historical USD/INR series could not be retrieved."
    )

st.caption(
    "Historical USD/INR source: FRED. "
    "This is not necessarily the RBI reference rate."
)

st.markdown(
    "[View FRED USD/INR series](https://fred.stlouisfed.org/series/DEXINUS)"
)


# ============================================================
# SECTION C — INFLATION
# ============================================================

st.header("C. Inflation & Economic Statistics")

st.subheader("Consumer Price Inflation")

cpi_df = get_world_bank_data(
    "FP.CPI.TOTL.ZG",
    "Consumer Price Inflation"
)

if not cpi_df.empty:

    latest_cpi = cpi_df.iloc[-1]

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Latest annual inflation",
        f"{latest_cpi['Value']:.2f}%"
    )

    col2.metric(
        "Observation year",
        int(latest_cpi["Year"])
    )

    col3.metric(
        "Historical observations",
        len(cpi_df)
    )

    st.line_chart(
        cpi_df.set_index("Year")["Value"],
        height=350
    )

    st.caption(
        "Unit: Annual percentage change | "
        "Frequency: Annual | "
        f"Latest observation: {int(latest_cpi['Year'])}"
    )

    with st.expander("View inflation historical data"):

        st.dataframe(
            cpi_df,
            use_container_width=True,
            hide_index=True
        )

else:

    st.error("Inflation data could not be retrieved.")


# ============================================================
# SECTION D — GDP GROWTH
# ============================================================

st.subheader("GDP Growth")

gdp_df = get_world_bank_data(
    "NY.GDP.MKTP.KD.ZG",
    "GDP Growth"
)

if not gdp_df.empty:

    latest_gdp = gdp_df.iloc[-1]

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Latest GDP growth",
        f"{latest_gdp['Value']:.2f}%"
    )

    col2.metric(
        "Observation year",
        int(latest_gdp["Year"])
    )

    col3.metric(
        "Historical observations",
        len(gdp_df)
    )

    st.line_chart(
        gdp_df.set_index("Year")["Value"],
        height=350
    )

    st.caption(
        "Unit: Annual percentage growth | "
        "Frequency: Annual | "
        f"Latest observation: {int(latest_gdp['Year'])}"
    )

    with st.expander("View GDP growth historical data"):

        st.dataframe(
            gdp_df,
            use_container_width=True,
            hide_index=True
        )

else:

    st.error("GDP growth data could not be retrieved.")


# ============================================================
# SECTION E — EXTERNAL SECTOR
# ============================================================

st.header("D. External Sector & Trade")

# Exports
exports_df = get_world_bank_data(
    "NE.EXP.GNFS.CD",
    "Exports of Goods and Services"
)

# Imports
imports_df = get_world_bank_data(
    "NE.IMP.GNFS.CD",
    "Imports of Goods and Services"
)

# Forex reserves
reserves_df = get_world_bank_data(
    "FI.RES.TOTL.CD",
    "Total Reserves Including Gold"
)

if not exports_df.empty and not imports_df.empty:

    trade_df = pd.merge(
        exports_df[["Year", "Value"]],
        imports_df[["Year", "Value"]],
        on="Year",
        suffixes=("_Exports", "_Imports")
    )

    trade_df = trade_df.rename(
        columns={
            "Value_Exports": "Exports",
            "Value_Imports": "Imports"
        }
    )

    trade_df["Trade Balance"] = (
        trade_df["Exports"] - trade_df["Imports"]
    )

    trade_df = trade_df.sort_values("Year")

    latest_trade = trade_df.iloc[-1]

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Latest exports",
        f"${latest_trade['Exports']/1e9:,.1f}B"
    )

    col2.metric(
        "Latest imports",
        f"${latest_trade['Imports']/1e9:,.1f}B"
    )

    col3.metric(
        "Trade balance",
        f"${latest_trade['Trade Balance']/1e9:,.1f}B"
    )

    st.subheader("Exports vs Imports")

    trade_chart = trade_df.set_index("Year")[
        ["Exports", "Imports"]
    ] / 1e9

    st.line_chart(
        trade_chart,
        height=350
    )

    st.caption(
        "Unit: USD billions | "
        "Frequency: Annual | "
        "Source: World Bank"
    )

    st.subheader("Trade Balance")

    st.line_chart(
        trade_df.set_index("Year")["Trade Balance"] / 1e9,
        height=300
    )

    with st.expander("View trade historical data"):

        display_trade = trade_df.copy()

        display_trade["Exports USD billions"] = (
            display_trade["Exports"] / 1e9
        )

        display_trade["Imports USD billions"] = (
            display_trade["Imports"] / 1e9
        )

        display_trade["Trade Balance USD billions"] = (
            display_trade["Trade Balance"] / 1e9
        )

        st.dataframe(
            display_trade[
                [
                    "Year",
                    "Exports USD billions",
                    "Imports USD billions",
                    "Trade Balance USD billions"
                ]
            ],
            use_container_width=True,
            hide_index=True
        )

else:

    st.warning(
        "Trade historical data could not be retrieved."
    )


# ============================================================
# FOREX RESERVES
# ============================================================

st.subheader("Foreign Exchange Reserves")

if not reserves_df.empty:

    latest_reserves = reserves_df.iloc[-1]

    col1, col2 = st.columns(2)

    col1.metric(
        "Latest total reserves",
        f"${latest_reserves['Value']/1e9:,.1f}B"
    )

    col2.metric(
        "Observation year",
        int(latest_reserves["Year"])
    )

    st.line_chart(
        reserves_df.set_index("Year")["Value"] / 1e9,
        height=350
    )

    st.caption(
        "Unit: USD billions | "
        "Frequency: Annual | "
        "Source: World Bank"
    )

    with st.expander("View forex reserves historical data"):

        reserves_display = reserves_df.copy()

        reserves_display["Reserves USD billions"] = (
            reserves_display["Value"] / 1e9
        )

        st.dataframe(
            reserves_display[
                ["Year", "Reserves USD billions"]
            ],
            use_container_width=True,
            hide_index=True
        )

else:

    st.warning("Forex reserves data could not be retrieved.")


# ============================================================
# SECTION E — WEATHER MONITOR
# ============================================================

st.header("E. Delhi Weather Monitor")

weather = get_delhi_weather()

if weather:

    current = weather.get("current", {})
    daily = weather.get("daily", {})

    st.subheader("Current Weather Conditions")

    weather_columns = st.columns(5)

    current_metrics = [
        ("Temperature", "temperature_2m", "°C"),
        ("Feels Like", "apparent_temperature", "°C"),
        ("Humidity", "relative_humidity_2m", "%"),
        ("Precipitation", "precipitation", "mm"),
        ("Wind Speed", "wind_speed_10m", "km/h")
    ]

    for i, (label, key, unit) in enumerate(current_metrics):

        with weather_columns[i]:

            value = current.get(key)

            if value is not None:

                st.metric(
                    label,
                    f"{value}{unit}"
                )

            else:

                st.metric(
                    label,
                    "N/A"
                )

    st.subheader("7-Day Weather Forecast")

    if daily and "time" in daily:

        weather_forecast = pd.DataFrame({
            "Date": daily["time"],
            "Maximum Temperature (°C)": daily.get(
                "temperature_2m_max", []
            ),
            "Minimum Temperature (°C)": daily.get(
                "temperature_2m_min", []
            ),
            "Precipitation (mm)": daily.get(
                "precipitation_sum", []
            )
        })

        st.dataframe(
            weather_forecast,
            use_container_width=True,
            hide_index=True
        )

        st.subheader("Forecast Temperature")

        temperature_chart = weather_forecast.set_index("Date")[
            [
                "Maximum Temperature (°C)",
                "Minimum Temperature (°C)"
            ]
        ]

        st.line_chart(
            temperature_chart,
            height=350
        )

        st.subheader("Forecast Precipitation")

        st.bar_chart(
            weather_forecast.set_index("Date")[
                "Precipitation (mm)"
            ],
            height=300
        )

else:

    st.warning(
        "Weather data could not be retrieved at this time."
    )


# ============================================================
# SOURCE & METHODOLOGY
# ============================================================

st.header("F. Data Sources & Methodology")

sources = pd.DataFrame({
    "Indicator": [
        "Monetary policy rates",
        "CPI Inflation",
        "GDP Growth",
        "Exports",
        "Imports",
        "Trade Balance",
        "Foreign Exchange Reserves",
        "Historical USD/INR",
        "Delhi Weather"
    ],
    "Source": [
        "Reserve Bank of India",
        "World Bank",
        "World Bank",
        "World Bank",
        "World Bank",
        "Calculated: Exports - Imports",
        "World Bank",
        "FRED",
        "Open-Meteo"
    ],
    "Frequency": [
        "Current published rates",
        "Annual",
        "Annual",
        "Annual",
        "Annual",
        "Annual",
        "Annual",
        "Daily",
        "Current + forecast"
    ],
    "Units": [
        "%",
        "Annual %",
        "Annual %",
        "USD",
        "USD",
        "USD",
        "USD",
        "INR per USD",
        "°C / mm / km/h"
    ]
})

st.dataframe(
    sources,
    use_container_width=True,
    hide_index=True
)

st.markdown("### Source links")

st.markdown("""
- [Reserve Bank of India](https://www.rbi.org.in/)
- [World Bank Indicators API](https://api.worldbank.org/)
- [FRED USD/INR historical series](https://fred.stlouisfed.org/series/DEXINUS)
- [Open-Meteo API](https://open-meteo.com/)
""")

st.markdown("### Data interpretation")

st.markdown("""
- World Bank macroeconomic indicators are **annual**, so the latest observation may lag the current year.
- USD/INR historical values are sourced from FRED and may differ from RBI reference rates.
- Trade balance is calculated as exports minus imports.
- Weather is current and forecast data, not an economic time-series indicator.
- The dashboard refresh time is separate from each dataset's latest observation date.
""")

# ============================================================
# REFRESH TIMESTAMP
# ============================================================

now = datetime.now(ZoneInfo("Asia/Kolkata"))

st.divider()

st.caption(
    f"Dashboard page generated: "
    f"{now.strftime('%d %B %Y, %I:%M:%S %p IST')}"
)

st.caption(
    "Historical datasets may have different latest observation dates. "
    "Please check the dates displayed under each indicator."
)
