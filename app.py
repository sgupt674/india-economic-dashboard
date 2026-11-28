import streamlit as st
import pandas as pd
import requests
import re
from datetime import datetime
from zoneinfo import ZoneInfo

# ==========================================================
# CONFIG
# ==========================================================

st.set_page_config(
    page_title="India Economic & Financial Dashboard",
    page_icon="🇮🇳",
    layout="wide"
)

st.markdown("""
<style>
.block-container {
    padding-top: 1.5rem;
    padding-bottom: 2rem;
}
h1 {
    color: #153b70;
}
h2 {
    color: #153b70;
    border-bottom: 1px solid #d9d9d9;
    padding-bottom: 0.25rem;
}
[data-testid="stMetricValue"] {
    font-size: 1.6rem;
}
</style>
""", unsafe_allow_html=True)

st.title("🇮🇳 India · Economic & Financial Dashboard")
st.caption(
    "Historical monitoring of India's growth, inflation, monetary policy, "
    "financial markets, exchange rates, external sector and weather."
)

# ==========================================================
# SOURCE URLs
# ==========================================================

WB_BASE = "https://api.worldbank.org/v2/country/IND/indicator/"

RBI_URL = "https://www.rbi.org.in/"
FRED_USDINR_URL = "https://fred.stlouisfed.org/graph/fredgraph.csv?id=DEXINUS"
FRED_EURUSD_URL = "https://fred.stlouisfed.org/graph/fredgraph.csv?id=DEXUSEU"

OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"

DELHI_LAT = 28.6139
DELHI_LON = 77.2090

# ==========================================================
# HTTP HELPER
# ==========================================================

def request_data(url, params=None, timeout=25):

    try:
        response = requests.get(
            url,
            params=params,
            timeout=timeout,
            headers={
                "User-Agent": "IndiaEconomicDashboard/1.0"
            }
        )

        response.raise_for_status()
        return response

    except Exception as e:
        return None


# ==========================================================
# WORLD BANK HISTORICAL DATA
# ==========================================================

@st.cache_data(ttl=86400)
def get_world_bank(indicator_code, start_year=2000):

    url = WB_BASE + indicator_code

    params = {
        "format": "json",
        "per_page": 1000,
        "date": f"{start_year}:2026"
    }

    response = request_data(url, params)

    if response is None:
        return pd.DataFrame()

    try:

        data = response.json()

        if not isinstance(data, list) or len(data) < 2:
            return pd.DataFrame()

        observations = data[1]

        if not observations:
            return pd.DataFrame()

        rows = []

        for item in observations:

            value = item.get("value")

            if value is not None:

                rows.append({
                    "Year": int(item["date"]),
                    "Value": float(value)
                })

        df = pd.DataFrame(rows)

        if not df.empty:
            df = df.sort_values("Year").reset_index(drop=True)

        return df

    except Exception:
        return pd.DataFrame()


# ==========================================================
# RBI CURRENT RATES
# ==========================================================

@st.cache_data(ttl=3600)
def get_rbi_rates():

    response = request_data(RBI_URL)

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

    results = {}

    for name, pattern in patterns.items():

        match = re.search(
            pattern,
            html,
            flags=re.IGNORECASE | re.DOTALL
        )

        if match:

            try:
                results[name] = float(match.group(1))
            except Exception:
                pass

    return results


# ==========================================================
# FRED DATA
# ==========================================================

@st.cache_data(ttl=86400)
def get_fred_series(url, value_name):

    response = request_data(url)

    if response is None:
        return pd.DataFrame()

    try:

        df = pd.read_csv(
            pd.io.common.StringIO(response.text)
        )

        if df.empty:
            return pd.DataFrame()

        df.columns = ["Date", value_name]

        df["Date"] = pd.to_datetime(
            df["Date"],
            errors="coerce"
        )

        df[value_name] = pd.to_numeric(
            df[value_name],
            errors="coerce"
        )

        df = df.dropna().sort_values("Date")

        return df

    except Exception:
        return pd.DataFrame()


# ==========================================================
# FX CURRENT RATES - OPEN ER API
# ==========================================================

@st.cache_data(ttl=3600)
def get_fx_current():

    url = "https://open.er-api.com/v6/latest/INR"

    response = request_data(url)

    if response is None:
        return {}

    try:

        data = response.json()

        if data.get("result") != "success":
            return {}

        rates = data.get("rates", {})

        result = {}

        for currency in ["USD", "EUR", "AED", "KWD"]:

            rate = rates.get(currency)

            if rate and rate != 0:

                # API returns foreign currency per INR.
                # Invert to get INR per 1 foreign currency.
                result[currency] = 1 / rate

        return result

    except Exception:
        return {}


# ==========================================================
# WEATHER
# ==========================================================

@st.cache_data(ttl=1800)
def get_weather():

    params = {
        "latitude": DELHI_LAT,
        "longitude": DELHI_LON,
        "current": (
            "temperature_2m,relative_humidity_2m,"
            "apparent_temperature,precipitation,wind_speed_10m"
        ),
        "daily": (
            "temperature_2m_max,temperature_2m_min,"
            "precipitation_sum"
        ),
        "timezone": "Asia/Kolkata",
        "forecast_days": 7
    }

    response = request_data(
        OPEN_METEO_URL,
        params=params
    )

    if response is None:
        return None

    try:
        return response.json()
    except Exception:
        return None


# ==========================================================
# REFRESH
# ==========================================================

st.sidebar.title("Dashboard Controls")

if st.sidebar.button("🔄 Refresh official / public data"):

    st.cache_data.clear()
    st.rerun()

st.sidebar.markdown("---")

st.sidebar.markdown("""
### Dashboard Coverage

🇮🇳 **India**

📈 Growth & Inflation

🏦 Interest Rates

💱 Exchange Rates

🌐 External Sector

🌦️ Weather Monitor
""")

st.sidebar.caption(
    "Sources and methodologies are disclosed within each section."
)


# ==========================================================
# GENERIC CHART PANEL
# ==========================================================

def chart_panel(
    title,
    df,
    value_col="Value",
    x_col="Year",
    unit="",
    source="",
    frequency="Annual",
    color=None
):

    st.markdown(f"**{title}**")

    if df is None or df.empty:

        st.warning("Data unavailable from source.")

        return

    chart_df = df[[x_col, value_col]].copy()

    chart_df = chart_df.dropna()

    if chart_df.empty:

        st.warning("No valid observations available.")

        return

    chart_df = chart_df.set_index(x_col)

    st.line_chart(
        chart_df,
        height=220
    )

    latest = df.dropna(subset=[value_col]).iloc[-1]

    latest_value = latest[value_col]
    latest_date = latest[x_col]

    if isinstance(latest_date, pd.Timestamp):

        latest_date_text = latest_date.strftime("%d %b %Y")

    else:

        latest_date_text = str(latest_date)

    st.markdown(
        f"""
        <div style="text-align:right;color:#153b70;font-weight:bold;">
        {latest_value:,.2f}{unit} · {latest_date_text}
        </div>
        """,
        unsafe_allow_html=True
    )

    st.caption(
        f"{source} · {frequency}"
    )


# ==========================================================
# SECTION 1 — GROWTH AND INFLATION
# ==========================================================

st.header("1 · Growth and Inflation")

gdp = get_world_bank("NY.GDP.MKTP.KD.ZG")
inflation = get_world_bank("FP.CPI.TOTL.ZG")
manufacturing = get_world_bank("NV.IND.MANF.KD.ZG")

col1, col2 = st.columns(2)

with col1:

    chart_panel(
        "Real GDP growth",
        gdp,
        unit="%",
        source="World Bank",
        frequency="Annual · % YoY"
    )

with col2:

    chart_panel(
        "Consumer price inflation",
        inflation,
        unit="%",
        source="World Bank",
        frequency="Annual · % YoY"
    )

col3, col4 = st.columns(2)

with col3:

    chart_panel(
        "Manufacturing value-added growth",
        manufacturing,
        unit="%",
        source="World Bank",
        frequency="Annual · % YoY"
    )

with col4:

    st.markdown("**Inflation & growth latest observations**")

    if not inflation.empty and not gdp.empty:

        summary = pd.DataFrame({
            "Indicator": [
                "GDP Growth",
                "Inflation"
            ],
            "Latest Value": [
                gdp.iloc[-1]["Value"],
                inflation.iloc[-1]["Value"]
            ],
            "Observation Year": [
                gdp.iloc[-1]["Year"],
                inflation.iloc[-1]["Year"]
            ]
        })

        st.dataframe(
            summary,
            use_container_width=True,
            hide_index=True
        )

    else:

        st.warning("Summary data unavailable.")


# ==========================================================
# SECTION 2 — INTEREST RATES AND PUBLIC FINANCES
# ==========================================================

st.header("2 · Interest Rates and Public Finances")

rbi_rates = get_rbi_rates()

st.subheader("Current RBI Monetary Policy Rates")

if rbi_rates:

    rate_cols = st.columns(3)

    for i, (name, value) in enumerate(rbi_rates.items()):

        with rate_cols[i % 3]:

            st.metric(
                name,
                f"{value:.2f}%"
            )

else:

    st.warning(
        "RBI policy rates could not be automatically retrieved. "
        "Please refer to the official RBI website."
    )

st.caption("Source: Reserve Bank of India · Current published rates")

st.markdown(
    f"[RBI official website]({RBI_URL})"
)

# Annual public-finance indicators

government_debt = get_world_bank("GC.DOD.TOTL.GD.ZS")
government_balance = get_world_bank("GC.NLD.TOTL.GD.ZS")

col1, col2 = st.columns(2)

with col1:

    chart_panel(
        "Central government debt",
        government_debt,
        unit="%",
        source="World Bank",
        frequency="Annual · % of GDP"
    )

with col2:

    chart_panel(
        "Government net lending / borrowing",
        government_balance,
        unit="%",
        source="World Bank",
        frequency="Annual · % of GDP"
    )


# ==========================================================
# SECTION 3 — EXTERNAL SECTOR
# ==========================================================

st.header("3 · External Sector")

exports = get_world_bank("NE.EXP.GNFS.CD")
imports = get_world_bank("NE.IMP.GNFS.CD")
reserves = get_world_bank("FI.RES.TOTL.CD")

trade = pd.DataFrame()

if not exports.empty and not imports.empty:

    trade = pd.merge(
        exports,
        imports,
        on="Year",
        suffixes=("_Exports", "_Imports")
    )

    trade["Trade Balance"] = (
        trade["Value_Exports"] -
        trade["Value_Imports"]
    )

    trade = trade.sort_values("Year")

col1, col2 = st.columns(2)

with col1:

    if not trade.empty:

        trade_chart = trade[[
            "Year",
            "Value_Exports",
            "Value_Imports"
        ]].copy()

        trade_chart = trade_chart.set_index("Year")

        trade_chart.columns = [
            "Exports",
            "Imports"
        ]

        trade_chart = trade_chart / 1e9

        st.markdown("**Exports and Imports**")

        st.line_chart(
            trade_chart,
            height=220
        )

        latest_trade = trade.iloc[-1]

        st.markdown(
            f"""
            <div style="text-align:right;color:#153b70;font-weight:bold;">
            Exports: ${latest_trade['Value_Exports']/1e9:,.1f}B ·
            Imports: ${latest_trade['Value_Imports']/1e9:,.1f}B ·
            {int(latest_trade['Year'])}
            </div>
            """,
            unsafe_allow_html=True
        )

        st.caption(
            "World Bank · Annual · USD billions"
        )

    else:

        st.warning("Trade data unavailable.")

with col2:

    if not trade.empty:

        balance_chart = trade[
            ["Year", "Trade Balance"]
        ].set_index("Year") / 1e9

        st.markdown("**Trade Balance**")

        st.line_chart(
            balance_chart,
            height=220
        )

        latest_balance = trade.iloc[-1]

        st.markdown(
            f"""
            <div style="text-align:right;color:#153b70;font-weight:bold;">
            ${latest_balance['Trade Balance']/1e9:,.1f}B ·
            {int(latest_balance['Year'])}
            </div>
            """,
            unsafe_allow_html=True
        )

        st.caption(
            "Calculated: exports minus imports · USD billions"
        )

    else:

        st.warning("Trade balance data unavailable.")

col3, col4 = st.columns(2)

with col3:

    chart_panel(
        "Foreign exchange reserves",
        reserves,
        unit="",
        source="World Bank",
        frequency="Annual · USD"
    )

with col4:

    st.markdown("**External sector summary**")

    if not trade.empty and not reserves.empty:

        latest_trade = trade.iloc[-1]
        latest_reserves = reserves.iloc[-1]

        st.metric(
            "Latest Trade Balance",
            f"${latest_trade['Trade Balance']/1e9:,.1f}B"
        )

        st.metric(
            "Latest Forex Reserves",
            f"${latest_reserves['Value']/1e9:,.1f}B"
        )

    else:

        st.warning("External sector summary unavailable.")


# ==========================================================
# SECTION 4 — EXCHANGE RATES
# ==========================================================

st.header("4 · Exchange Rates and Currency Monitor")

st.info(
    "**Quotation convention:** INR per 1 unit of foreign currency. "
    "A higher rate means more Indian rupees are needed to buy "
    "one unit of the foreign currency."
)

current_fx = get_fx_current()

fx_cols = st.columns(4)

currency_names = [
    ("USD", "US Dollar"),
    ("EUR", "Euro"),
    ("AED", "UAE Dirham"),
    ("KWD", "Kuwaiti Dinar")
]

for i, (currency, name) in enumerate(currency_names):

    with fx_cols[i]:

        value = current_fx.get(currency)

        if value is not None:

            st.metric(
                f"INR per {currency}",
                f"₹{value:,.4f}"
            )

        else:

            st.metric(
                f"INR per {currency}",
                "Unavailable"
            )

        st.caption(name)

st.caption(
    "Current reference rates: ExchangeRate-API open endpoint. "
    "Rates are inverted from currency-per-INR into INR-per-currency."
)

# Historical USD INR
usd_inr = get_fred_series(
    FRED_USDINR_URL,
    "INR per USD"
)

# Historical USD per EUR from FRED
eur_usd = get_fred_series(
    FRED_EURUSD_URL,
    "USD per EUR"
)

col1, col2 = st.columns(2)

with col1:

    chart_panel(
        "Nominal exchange rate · USD",
        usd_inr,
        value_col="INR per USD",
        x_col="Date",
        unit=" INR",
        source="FRED",
        frequency="Daily"
    )

with col2:

    if not usd_inr.empty and not eur_usd.empty:

        eur_cross = pd.merge(
            usd_inr,
            eur_usd,
            on="Date",
            how="inner"
        )

        eur_cross["INR per EUR"] = (
            eur_cross["INR per USD"] *
            eur_cross["USD per EUR"]
        )

        chart_panel(
            "Nominal exchange rate · EUR",
            eur_cross,
            value_col="INR per EUR",
            x_col="Date",
            unit=" INR",
            source="FRED · Calculated cross-rate",
            frequency="Daily"
        )

    else:

        st.warning(
            "EUR/INR historical cross-rate data unavailable."
        )

col3, col4 = st.columns(2)

with col3:

    if not usd_inr.empty and current_fx.get("AED"):

        # Historical approximation using current USD/AED relationship
        usd_aed = 3.6725

        aed_df = usd_inr.copy()

        aed_df["INR per AED"] = (
            aed_df["INR per USD"] / usd_aed
        )

        chart_panel(
            "Nominal exchange rate · AED",
            aed_df,
            value_col="INR per AED",
            x_col="Date",
            unit=" INR",
            source="Calculated cross-rate · USD/AED peg assumption",
            frequency="Daily approximation"
        )

        st.caption(
            "Historical AED series approximated using the USD/AED peg."
        )

    else:

        st.warning("AED historical approximation unavailable.")

with col4:

    if not usd_inr.empty and current_fx.get("KWD"):

        current_kwd_per_usd = (
            current_fx["USD"] / current_fx["KWD"]
        )

        kwd_df = usd_inr.copy()

        kwd_df["INR per KWD"] = (
            kwd_df["INR per USD"] /
            current_kwd_per_usd
        )

        chart_panel(
            "Nominal exchange rate · KWD",
            kwd_df,
            value_col="INR per KWD",
            x_col="Date",
            unit=" INR",
            source="Calculated cross-rate",
            frequency="Daily approximation"
        )

        st.caption(
            "Historical KWD series uses the latest USD/KWD cross relationship."
        )

    else:

        st.warning("KWD historical approximation unavailable.")


# ==========================================================
# SECTION 5 — WEATHER MONITOR
# ==========================================================

st.header("5 · Delhi Weather Monitor")

weather = get_weather()

if weather:

    current = weather.get("current", {})
    daily = weather.get("daily", {})

    st.subheader("Current conditions")

    weather_cols = st.columns(5)

    metrics = [
        ("Temperature", "temperature_2m", "°C"),
        ("Feels Like", "apparent_temperature", "°C"),
        ("Humidity", "relative_humidity_2m", "%"),
        ("Precipitation", "precipitation", " mm"),
        ("Wind", "wind_speed_10m", " km/h")
    ]

    for i, (label, key, unit) in enumerate(metrics):

        with weather_cols[i]:

            value = current.get(key)

            if value is not None:

                st.metric(
                    label,
                    f"{value}{unit}"
                )

            else:

                st.metric(label, "N/A")

    if daily and "time" in daily:

        forecast = pd.DataFrame({
            "Date": daily["time"],
            "Maximum Temperature": daily.get(
                "temperature_2m_max", []
            ),
            "Minimum Temperature": daily.get(
                "temperature_2m_min", []
            ),
            "Precipitation": daily.get(
                "precipitation_sum", []
            )
        })

        col1, col2 = st.columns(2)

        with col1:

            st.markdown("**7-day temperature forecast**")

            temp_df = forecast[
                [
                    "Date",
                    "Maximum Temperature",
                    "Minimum Temperature"
                ]
            ].set_index("Date")

            st.line_chart(
                temp_df,
                height=250
            )

        with col2:

            st.markdown("**7-day precipitation forecast**")

            precip_df = forecast[
                ["Date", "Precipitation"]
            ].set_index("Date")

            st.bar_chart(
                precip_df,
                height=250
            )

        st.markdown("**Forecast table**")

        st.dataframe(
            forecast,
            use_container_width=True,
            hide_index=True
        )

else:

    st.warning(
        "Weather service could not be reached."
    )


# ==========================================================
# DATA SOURCES AND NOTES
# ==========================================================

st.header("6 · Sources and Methodology")

sources = pd.DataFrame({
    "Indicator": [
        "GDP Growth",
        "CPI Inflation",
        "Manufacturing Growth",
        "Government Debt",
        "Government Balance",
        "Exports",
        "Imports",
        "Trade Balance",
        "Forex Reserves",
        "USD/INR",
        "EUR/INR",
        "AED/INR",
        "KWD/INR",
        "Weather"
    ],
    "Source": [
        "World Bank",
        "World Bank",
        "World Bank",
        "World Bank",
        "World Bank",
        "World Bank",
        "World Bank",
        "Calculated from exports/imports",
        "World Bank",
        "FRED",
        "FRED cross-rate calculation",
        "USD/AED peg approximation",
        "Calculated cross-rate",
        "Open-Meteo"
    ],
    "Frequency": [
        "Annual",
        "Annual",
        "Annual",
        "Annual",
        "Annual",
        "Annual",
        "Annual",
        "Annual",
        "Annual",
        "Daily",
        "Daily",
        "Daily approximation",
        "Daily approximation",
        "Current / forecast"
    ]
})

st.dataframe(
    sources,
    use_container_width=True,
    hide_index=True
)

st.markdown("### Official and data-source links")

st.markdown("""
- [Reserve Bank of India](https://www.rbi.org.in/)
- [World Bank India Indicators](https://data.worldbank.org/country/india)
- [World Bank API](https://api.worldbank.org/)
- [FRED USD/INR](https://fred.stlouisfed.org/series/DEXINUS)
- [FRED USD/EUR](https://fred.stlouisfed.org/series/DEXUSEU)
- [ExchangeRate-API](https://www.exchangerate-api.com/)
- [Open-Meteo](https://open-meteo.com/)
""")

st.markdown("""
### Methodology & limitations

- World Bank macroeconomic indicators are annual and may lag the current year.
- RBI rates are intended to represent current published rates.
- USD/INR historical data is sourced from FRED.
- EUR/INR is calculated using USD/INR and USD/EUR.
- AED historical movement is approximated using the USD/AED peg.
- KWD historical movement is approximated using the latest USD/KWD relationship.
- Current exchange rates are displayed as INR per one foreign currency unit.
- Trade balance is calculated as exports minus imports.
- Weather is current and forecast data, not an economic indicator.
- The dashboard refresh timestamp is separate from observation dates.
""")

# ==========================================================
# REFRESH TIMESTAMP
# ==========================================================

now = datetime.now(
    ZoneInfo("Asia/Kolkata")
)

st.divider()

st.caption(
    f"Dashboard generated: "
    f"{now.strftime('%d %B %Y · %I:%M:%S %p IST')}"
)

st.caption(
    "Each indicator may have a different latest observation date. "
    "The date shown below each chart refers to that series' latest available observation."
)
