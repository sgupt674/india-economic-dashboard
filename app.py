import streamlit as st
import pandas as pd
import requests
import re
from datetime import datetime
from zoneinfo import ZoneInfo
from io import StringIO

# ============================================================
# PAGE CONFIG
# ============================================================

st.set_page_config(
    page_title="India Economic & Financial Dashboard",
    page_icon="🇮🇳",
    layout="wide"
)

st.markdown("""
<style>
.block-container {
    padding-top: 1.0rem;
    padding-bottom: 2rem;
}
h1 { color: #163c70; }
h2 { color: #163c70; }
.chart-title {
    font-size: 18px;
    font-weight: 600;
}
.latest-value {
    color: #163c70;
    font-weight: 700;
    text-align: right;
}
.source-caption {
    color: #777;
    font-size: 12px;
}
</style>
""", unsafe_allow_html=True)

st.title("🇮🇳 India · Economic & Financial Dashboard")
st.caption(
    "Historical monitoring of India's growth, inflation, monetary policy, "
    "financial markets, currencies, external sector and weather."
)

# ============================================================
# SOURCES
# ============================================================

WB_BASE = "https://api.worldbank.org/v2/country/IND/indicator/"

# Historical RBI rates compiled from RBI Data Bank publications
RBI_MONTHLY_CSV = (
    "https://measure.thisindianlife.today/data/rates-monthly.csv"
)

# FRED public CSV series
FRED_USDINR = (
    "https://fred.stlouisfed.org/graph/fredgraph.csv?id=DEXINUS"
)
FRED_EURUSD = (
    "https://fred.stlouisfed.org/graph/fredgraph.csv?id=DEXUSEU"
)

# Open-Meteo weather API
WEATHER_URL = "https://api.open-meteo.com/v1/forecast"

DELHI_LAT = 28.6139
DELHI_LON = 77.2090

# ============================================================
# SIDEBAR
# ============================================================

st.sidebar.title("Dashboard Controls")

if st.sidebar.button("🔄 Refresh data"):

    st.cache_data.clear()
    st.rerun()

st.sidebar.markdown("---")

st.sidebar.markdown("### Historical range")

start_year = st.sidebar.slider(
    "Start year",
    min_value=1947,
    max_value=2026,
    value=2000
)

end_year = st.sidebar.slider(
    "End year",
    min_value=1947,
    max_value=2026,
    value=2026
)

if start_year > end_year:

    st.sidebar.error(
        "Start year must be before or equal to end year."
    )

    start_year, end_year = end_year, start_year

st.sidebar.markdown("---")

st.sidebar.markdown("""
### Dashboard Sections

📈 Growth & Inflation

🏦 Interest Rates

🌐 Public Finances & External Sector

💱 Currency Monitor

🌦️ Weather Monitor
""")

st.sidebar.caption(
    "Data sources and methodology are disclosed below each indicator."
)

# ============================================================
# HELPERS
# ============================================================

def safe_request(url, params=None, timeout=30):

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


def filter_years(df, date_col, start, end):

    if df is None or df.empty:
        return pd.DataFrame()

    result = df.copy()

    result[date_col] = pd.to_datetime(
        result[date_col],
        errors="coerce"
    )

    result = result.dropna(subset=[date_col])

    result = result[
        (result[date_col].dt.year >= start) &
        (result[date_col].dt.year <= end)
    ]

    return result


def latest_observation(df, date_col, value_col):

    if df is None or df.empty:
        return None

    temp = df.dropna(subset=[value_col])

    if temp.empty:
        return None

    return temp.sort_values(date_col).iloc[-1]


def draw_chart(
    title,
    df,
    date_col,
    value_col,
    unit="",
    source="",
    frequency="",
    chart_type="line"
):

    st.markdown(f"**{title}**")

    if df is None or df.empty:

        st.warning("No data available for the selected period.")

        return

    temp = df.copy()

    temp[date_col] = pd.to_datetime(
        temp[date_col],
        errors="coerce"
    )

    temp[value_col] = pd.to_numeric(
        temp[value_col],
        errors="coerce"
    )

    temp = temp.dropna(
        subset=[date_col, value_col]
    )

    if temp.empty:

        st.warning("No valid observations.")

        return

    temp = temp.sort_values(date_col)

    chart_data = temp[
        [date_col, value_col]
    ].set_index(date_col)

    if chart_type == "bar":

        st.bar_chart(
            chart_data,
            height=220
        )

    else:

        st.line_chart(
            chart_data,
            height=220
        )

    latest = temp.iloc[-1]

    latest_date = latest[date_col]

    if isinstance(latest_date, pd.Timestamp):

        latest_date_text = latest_date.strftime("%b %Y")

    else:

        latest_date_text = str(latest_date)

    st.markdown(
        f"""
        <div class="latest-value">
        {latest[value_col]:,.2f}{unit} · {latest_date_text}
        </div>
        """,
        unsafe_allow_html=True
    )

    st.caption(
        f"{source} · {frequency}"
    )


def two_column_charts():

    return st.columns(2)


# ============================================================
# WORLD BANK DATA
# ============================================================

@st.cache_data(ttl=86400)
def get_world_bank(indicator):

    url = WB_BASE + indicator

    params = {
        "format": "json",
        "per_page": 1000,
        "date": "1947:2026"
    }

    response = safe_request(
        url,
        params=params
    )

    if response is None:
        return pd.DataFrame()

    try:

        data = response.json()

        if not isinstance(data, list) or len(data) < 2:
            return pd.DataFrame()

        observations = data[1]

        rows = []

        for obs in observations:

            if obs.get("value") is not None:

                rows.append({
                    "Date": pd.to_datetime(
                        str(obs["date"]) + "-01-01"
                    ),
                    "Value": float(obs["value"])
                })

        df = pd.DataFrame(rows)

        if not df.empty:

            df = df.sort_values("Date")

        return df

    except Exception:

        return pd.DataFrame()


# ============================================================
# HISTORICAL RBI POLICY RATES
# ============================================================

@st.cache_data(ttl=86400)
def get_rbi_historical_rates():

    response = safe_request(
        RBI_MONTHLY_CSV
    )

    if response is None:
        return pd.DataFrame()

    try:

        df = pd.read_csv(
            StringIO(response.text)
        )

        if df.empty:
            return pd.DataFrame()

        # Normalize column names
        df.columns = [
            str(c).strip().lower()
            for c in df.columns
        ]

        # Find date column
        date_candidates = [
            c for c in df.columns
            if c in ["date", "month", "period", "observation_date"]
            or "date" in c
            or "month" in c
        ]

        if not date_candidates:
            return pd.DataFrame()

        date_col = date_candidates[0]

        df["Date"] = pd.to_datetime(
            df[date_col],
            errors="coerce"
        )

        # If the date column contains YYYY-MM values
        if df["Date"].isna().all():

            df["Date"] = pd.to_datetime(
                df[date_col].astype(str),
                errors="coerce"
            )

        df = df.dropna(
            subset=["Date"]
        )

        # Standardize likely series column names
        mapping = {}

        for col in df.columns:

            normalized = (
                col.lower()
                .replace("_", " ")
                .replace("-", " ")
            )

            if "repo" in normalized and "reverse" not in normalized:
                mapping[col] = "Repo Rate"

            elif "standing deposit" in normalized or normalized == "sdf":
                mapping[col] = "Deposit Facility"

            elif "reverse repo" in normalized:
                mapping[col] = "Reverse Repo"

            elif "marginal standing" in normalized or normalized == "msf":
                mapping[col] = "MSF"

            elif "bank rate" in normalized:
                mapping[col] = "Bank Rate"

            elif "cash reserve" in normalized or normalized == "crr":
                mapping[col] = "CRR"

            elif "statutory liquidity" in normalized or normalized == "slr":
                mapping[col] = "SLR"

        df = df.rename(
            columns=mapping
        )

        desired = [
            "Date",
            "Repo Rate",
            "Deposit Facility",
            "Reverse Repo",
            "MSF",
            "Bank Rate",
            "CRR",
            "SLR"
        ]

        available = [
            c for c in desired
            if c in df.columns
        ]

        df = df[available].copy()

        for col in available:

            if col != "Date":

                df[col] = pd.to_numeric(
                    df[col],
                    errors="coerce"
                )

        df = df.sort_values("Date")

        return df

    except Exception:

        return pd.DataFrame()


# ============================================================
# FRED FX SERIES
# ============================================================

@st.cache_data(ttl=86400)
def get_fred_csv(url, value_name):

    response = safe_request(url)

    if response is None:
        return pd.DataFrame()

    try:

        df = pd.read_csv(
            StringIO(response.text)
        )

        if df.empty:
            return pd.DataFrame()

        df.columns = [
            "Date",
            value_name
        ]

        df["Date"] = pd.to_datetime(
            df["Date"],
            errors="coerce"
        )

        df[value_name] = pd.to_numeric(
            df[value_name],
            errors="coerce"
        )

        df = df.dropna(
            subset=["Date", value_name]
        )

        df = df.sort_values("Date")

        return df

    except Exception:

        return pd.DataFrame()


# ============================================================
# CURRENT FX RATES
# ============================================================

@st.cache_data(ttl=3600)
def get_current_fx():

    url = "https://open.er-api.com/v6/latest/INR"

    response = safe_request(url)

    if response is None:
        return {}

    try:

        data = response.json()

        if data.get("result") != "success":
            return {}

        rates = data.get("rates", {})

        result = {}

        for currency in [
            "USD", "EUR", "AED", "KWD"
        ]:

            rate = rates.get(currency)

            if rate:

                # Convert foreign currency per INR
                # into INR per 1 foreign currency
                result[currency] = 1 / rate

        return result

    except Exception:

        return {}


# ============================================================
# WEATHER - DELHI
# ============================================================

@st.cache_data(ttl=1800)
def get_weather():

    params = {

        "latitude": DELHI_LAT,
        "longitude": DELHI_LON,

        "current": (
            "temperature_2m,"
            "relative_humidity_2m,"
            "apparent_temperature,"
            "precipitation,"
            "wind_speed_10m"
        ),

        "hourly": (
            "temperature_2m,"
            "relative_humidity_2m,"
            "wind_speed_10m,"
            "precipitation"
        ),

        "daily": (
            "temperature_2m_max,"
            "temperature_2m_min,"
            "relative_humidity_2m_max,"
            "relative_humidity_2m_min,"
            "wind_speed_10m_max,"
            "precipitation_sum"
        ),

        "forecast_days": 7,
        "timezone": "Asia/Kolkata"
    }

    response = safe_request(
        WEATHER_URL,
        params=params
    )

    if response is None:
        return None

    try:

        return response.json()

    except Exception:

        return None


# ============================================================
# SECTION 1 — GROWTH AND INFLATION
# ============================================================

st.header("1 · Growth and Inflation")

gdp = get_world_bank("NY.GDP.MKTP.KD.ZG")
inflation = get_world_bank("FP.CPI.TOTL.ZG")
manufacturing = get_world_bank("NV.IND.MANF.KD.ZG")

gdp = filter_years(
    gdp,
    "Date",
    start_year,
    end_year
)

inflation = filter_years(
    inflation,
    "Date",
    start_year,
    end_year
)

manufacturing = filter_years(
    manufacturing,
    "Date",
    start_year,
    end_year
)

col1, col2 = st.columns(2)

with col1:

    draw_chart(
        "Real GDP growth",
        gdp,
        "Date",
        "Value",
        "%",
        "World Bank",
        "Annual · % YoY"
    )

with col2:

    draw_chart(
        "Consumer price inflation",
        inflation,
        "Date",
        "Value",
        "%",
        "World Bank",
        "Annual · % YoY"
    )

col3, col4 = st.columns(2)

with col3:

    draw_chart(
        "Manufacturing value-added growth",
        manufacturing,
        "Date",
        "Value",
        "%",
        "World Bank",
        "Annual · % YoY"
    )

with col4:

    st.markdown("**Latest observations**")

    summary = []

    for name, df in [
        ("GDP Growth", gdp),
        ("Inflation", inflation),
        ("Manufacturing", manufacturing)
    ]:

        if not df.empty:

            latest = df.iloc[-1]

            summary.append({
                "Indicator": name,
                "Value": f"{latest['Value']:.2f}%",
                "Year": latest["Date"].year
            })

    if summary:

        st.dataframe(
            pd.DataFrame(summary),
            use_container_width=True,
            hide_index=True
        )

    else:

        st.warning("No observations in selected range.")


# ============================================================
# SECTION 2 — INTEREST RATES
# ============================================================

st.header("2 · Interest Rates and Public Finances")

rates = get_rbi_historical_rates()

if not rates.empty:

    rates = filter_years(
        rates,
        "Date",
        start_year,
        end_year
    )

    st.caption(
        "Historical rates are monthly observations. "
        "The available history varies by instrument."
    )

    # First 2 x 2 historical trend layout
    col1, col2 = st.columns(2)

    with col1:

        if "Repo Rate" in rates.columns:

            draw_chart(
                "Policy Repo Rate",
                rates,
                "Date",
                "Repo Rate",
                "%",
                "RBI Data Bank compilation",
                "Monthly"
            )

        else:

            st.warning("Repo rate series unavailable.")

    with col2:

        if "Bank Rate" in rates.columns:

            draw_chart(
                "Bank Rate",
                rates,
                "Date",
                "Bank Rate",
                "%",
                "RBI Data Bank compilation",
                "Monthly"
            )

        else:

            st.warning("Bank Rate series unavailable.")

    col3, col4 = st.columns(2)

    with col3:

        if "Deposit Facility" in rates.columns:

            draw_chart(
                "Standing Deposit Facility (SDF)",
                rates,
                "Date",
                "Deposit Facility",
                "%",
                "RBI Data Bank compilation",
                "Monthly"
            )

        elif "Reverse Repo" in rates.columns:

            draw_chart(
                "Reverse Repo Rate",
                rates,
                "Date",
                "Reverse Repo",
                "%",
                "RBI Data Bank compilation",
                "Monthly"
            )

        else:

            st.warning("Deposit/reverse repo series unavailable.")

    with col4:

        if "MSF" in rates.columns:

            draw_chart(
                "Marginal Standing Facility (MSF)",
                rates,
                "Date",
                "MSF",
                "%",
                "RBI Data Bank compilation",
                "Monthly"
            )

        else:

            st.warning("MSF series unavailable.")

    col5, col6 = st.columns(2)

    with col5:

        if "CRR" in rates.columns:

            draw_chart(
                "Cash Reserve Ratio (CRR)",
                rates,
                "Date",
                "CRR",
                "%",
                "RBI Data Bank compilation",
                "Monthly"
            )

        else:

            st.warning("CRR series unavailable.")

    with col6:

        if "SLR" in rates.columns:

            draw_chart(
                "Statutory Liquidity Ratio (SLR)",
                rates,
                "Date",
                "SLR",
                "%",
                "RBI Data Bank compilation",
                "Monthly"
            )

        else:

            st.warning("SLR series unavailable.")

else:

    st.warning(
        "Historical RBI policy-rate dataset could not be loaded. "
        "Current policy rates and historical rates are separate data sources."
    )

    st.markdown(
        "[Open RBI Data Bank](https://data.rbi.org.in/DBIE/#/dbie/home)"
    )

# ============================================================
# SECTION 3 — PUBLIC FINANCES
# ============================================================

st.header("3 · Public Finances")

government_debt = get_world_bank("GC.DOD.TOTL.GD.ZS")
government_balance = get_world_bank("GC.NLD.TOTL.GD.ZS")

government_debt = filter_years(
    government_debt,
    "Date",
    start_year,
    end_year
)

government_balance = filter_years(
    government_balance,
    "Date",
    start_year,
    end_year
)

col1, col2 = st.columns(2)

with col1:

    draw_chart(
        "Government debt",
        government_debt,
        "Date",
        "Value",
        "%",
        "World Bank",
        "Annual · % GDP"
    )

with col2:

    draw_chart(
        "Government net lending / borrowing",
        government_balance,
        "Date",
        "Value",
        "%",
        "World Bank",
        "Annual · % GDP"
    )


# ============================================================
# SECTION 4 — EXTERNAL SECTOR
# ============================================================

st.header("4 · External Sector")

exports = get_world_bank("NE.EXP.GNFS.CD")
imports = get_world_bank("NE.IMP.GNFS.CD")
reserves = get_world_bank("FI.RES.TOTL.CD")

exports = filter_years(
    exports,
    "Date",
    start_year,
    end_year
)

imports = filter_years(
    imports,
    "Date",
    start_year,
    end_year
)

reserves = filter_years(
    reserves,
    "Date",
    start_year,
    end_year
)

trade = pd.merge(
    exports,
    imports,
    on="Date",
    suffixes=("_Exports", "_Imports")
)

if not trade.empty:

    trade["Trade Balance"] = (
        trade["Value_Exports"] -
        trade["Value_Imports"]
    )

col1, col2 = st.columns(2)

with col1:

    if not trade.empty:

        chart_data = trade[
            ["Date", "Value_Exports", "Value_Imports"]
        ].copy()

        chart_data["Exports"] = (
            chart_data["Value_Exports"] / 1e9
        )

        chart_data["Imports"] = (
            chart_data["Value_Imports"] / 1e9
        )

        chart_data = chart_data[
            ["Date", "Exports", "Imports"]
        ].set_index("Date")

        st.markdown("**Exports and Imports**")

        st.line_chart(
            chart_data,
            height=220
        )

        st.caption(
            "World Bank · Annual · USD billions"
        )

    else:

        st.warning("Trade data unavailable.")

with col2:

    if not trade.empty:

        balance = trade[
            ["Date", "Trade Balance"]
        ].copy()

        balance["Trade Balance"] = (
            balance["Trade Balance"] / 1e9
        )

        balance = balance.set_index("Date")

        st.markdown("**Trade Balance**")

        st.line_chart(
            balance,
            height=220
        )

        st.caption(
            "Calculated exports minus imports · USD billions"
        )

    else:

        st.warning("Trade balance unavailable.")

col3, col4 = st.columns(2)

with col3:

    draw_chart(
        "Foreign exchange reserves",
        reserves,
        "Date",
        "Value",
        "",
        "World Bank",
        "Annual · USD"
    )

with col4:

    st.markdown("**External sector indicators**")

    if not trade.empty:

        latest = trade.iloc[-1]

        st.metric(
            "Latest trade balance",
            f"${latest['Trade Balance']/1e9:,.1f} billion"
        )

    if not reserves.empty:

        latest_reserves = reserves.iloc[-1]

        st.metric(
            "Latest forex reserves",
            f"${latest_reserves['Value']/1e9:,.1f} billion"
        )


# ============================================================
# SECTION 5 — EXCHANGE RATES
# ============================================================

st.header("5 · Exchange Rates and Currency Monitor")

st.info(
    "Quotation convention: **INR per 1 unit of foreign currency**. "
    "For example, INR per USD is the rupees required to buy one US dollar."
)

current_fx = get_current_fx()

fx_cols = st.columns(4)

for i, currency in enumerate(
    ["USD", "EUR", "AED", "KWD"]
):

    with fx_cols[i]:

        if currency in current_fx:

            st.metric(
                f"INR per {currency}",
                f"₹{current_fx[currency]:,.4f}"
            )

        else:

            st.metric(
                f"INR per {currency}",
                "Unavailable"
            )

# Historical USD/INR
usd_inr = get_fred_csv(
    FRED_USDINR,
    "INR per USD"
)

usd_inr = filter_years(
    usd_inr,
    "Date",
    start_year,
    end_year
)

# Historical EUR/INR cross-rate
eur_usd = get_fred_csv(
    FRED_EURUSD,
    "USD per EUR"
)

eur_usd = filter_years(
    eur_usd,
    "Date",
    start_year,
    end_year
)

if not usd_inr.empty and not eur_usd.empty:

    eur_inr = pd.merge(
        usd_inr,
        eur_usd,
        on="Date",
        how="inner"
    )

    eur_inr["INR per EUR"] = (
        eur_inr["INR per USD"] *
        eur_inr["USD per EUR"]
    )

else:

    eur_inr = pd.DataFrame()

col1, col2 = st.columns(2)

with col1:

    draw_chart(
        "INR per USD",
        usd_inr,
        "Date",
        "INR per USD",
        " INR",
        "FRED",
        "Daily"
    )

with col2:

    draw_chart(
        "INR per EUR",
        eur_inr,
        "Date",
        "INR per EUR",
        " INR",
        "Calculated cross-rate using FRED",
        "Daily"
    )

# AED approximation using the USD peg
col3, col4 = st.columns(2)

with col3:

    if not usd_inr.empty:

        aed = usd_inr.copy()

        # USD/AED peg approximation
        aed["INR per AED"] = (
            aed["INR per USD"] / 3.6725
        )

        draw_chart(
            "INR per AED",
            aed,
            "Date",
            "INR per AED",
            " INR",
            "Calculated using USD/AED peg",
            "Daily approximation"
        )

    else:

        st.warning("AED historical series unavailable.")

with col4:

    if not usd_inr.empty:

        kwd = usd_inr.copy()

        # Approximate USD/KWD relationship
        # Current cross-rate is used as a proxy for historical periods
        usd_per_kwd = 3.25

        kwd["INR per KWD"] = (
            kwd["INR per USD"] / usd_per_kwd
        )

        draw_chart(
            "INR per KWD",
            kwd,
            "Date",
            "INR per KWD",
            " INR",
            "Calculated cross-rate approximation",
            "Daily approximation"
        )

        st.caption(
            "KWD historical data is approximated. "
            "It is not a directly observed RBI historical reference-rate series."
        )

    else:

        st.warning("KWD historical series unavailable.")


# ============================================================
# SECTION 6 — WEATHER
# ============================================================

st.header("6 · Delhi Weather Monitor")

weather = get_weather()

if weather:

    current = weather.get(
        "current",
        {}
    )

    hourly = weather.get(
        "hourly",
        {}
    )

    daily = weather.get(
        "daily",
        {}
    )

    st.subheader("Current conditions")

    current_cols = st.columns(5)

    current_metrics = [
        ("Temperature", "temperature_2m", "°C"),
        ("Feels Like", "apparent_temperature", "°C"),
        ("Humidity", "relative_humidity_2m", "%"),
        ("Precipitation", "precipitation", " mm"),
        ("Wind Speed", "wind_speed_10m", " km/h")
    ]

    for i, (label, key, unit) in enumerate(
        current_metrics
    ):

        with current_cols[i]:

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

    # --------------------------------------------------------
    # DAILY FORECAST
    # --------------------------------------------------------

    if daily and "time" in daily:

        forecast = pd.DataFrame({
            "Date": daily.get("time", []),
            "Maximum Temperature": daily.get(
                "temperature_2m_max", []
            ),
            "Minimum Temperature": daily.get(
                "temperature_2m_min", []
            ),
            "Maximum Humidity": daily.get(
                "relative_humidity_2m_max", []
            ),
            "Minimum Humidity": daily.get(
                "relative_humidity_2m_min", []
            ),
            "Maximum Wind Speed": daily.get(
                "wind_speed_10m_max", []
            ),
            "Precipitation": daily.get(
                "precipitation_sum", []
            )
        })

        forecast["Date"] = pd.to_datetime(
            forecast["Date"]
        )

        st.subheader("7-Day Forecast")

        col1, col2 = st.columns(2)

        with col1:

            temp_df = forecast[
                [
                    "Date",
                    "Maximum Temperature",
                    "Minimum Temperature"
                ]
            ].set_index("Date")

            st.markdown("**Temperature trend**")

            st.line_chart(
                temp_df,
                height=220
            )

        with col2:

            humidity_df = forecast[
                [
                    "Date",
                    "Maximum Humidity",
                    "Minimum Humidity"
                ]
            ].set_index("Date")

            st.markdown("**Humidity trend**")

            st.line_chart(
                humidity_df,
                height=220
            )

        col3, col4 = st.columns(2)

        with col3:

            wind_df = forecast[
                [
                    "Date",
                    "Maximum Wind Speed"
                ]
            ].set_index("Date")

            st.markdown("**Wind speed trend**")

            st.line_chart(
                wind_df,
                height=220
            )

        with col4:

            precipitation_df = forecast[
                [
                    "Date",
                    "Precipitation"
                ]
            ].set_index("Date")

            st.markdown("**Precipitation forecast**")

            st.bar_chart(
                precipitation_df,
                height=220
            )

        st.markdown("**Forecast table**")

        st.dataframe(
            forecast,
            use_container_width=True,
            hide_index=True
        )

    # --------------------------------------------------------
    # HOURLY WEATHER TRENDS
    # --------------------------------------------------------

    if hourly and "time" in hourly:

        hourly_df = pd.DataFrame({
            "Date": hourly.get("time", []),
            "Temperature": hourly.get(
                "temperature_2m", []
            ),
            "Humidity": hourly.get(
                "relative_humidity_2m", []
            ),
            "Wind Speed": hourly.get(
                "wind_speed_10m", []
            ),
            "Precipitation": hourly.get(
                "precipitation", []
            )
        })

        hourly_df["Date"] = pd.to_datetime(
            hourly_df["Date"]
        )

        st.subheader("Hourly Weather Movement")

        col1, col2 = st.columns(2)

        with col1:

            hourly_temp = hourly_df[
                [
                    "Date",
                    "Temperature"
                ]
            ].set_index("Date")

            st.markdown("**Hourly temperature**")

            st.line_chart(
                hourly_temp,
                height=220
            )

        with col2:

            hourly_humidity = hourly_df[
                [
                    "Date",
                    "Humidity"
                ]
            ].set_index("Date")

            st.markdown("**Hourly humidity**")

            st.line_chart(
                hourly_humidity,
                height=220
            )

        col3, col4 = st.columns(2)

        with col3:

            hourly_wind = hourly_df[
                [
                    "Date",
                    "Wind Speed"
                ]
            ].set_index("Date")

            st.markdown("**Hourly wind speed**")

            st.line_chart(
                hourly_wind,
                height=220
            )

        with col4:

            hourly_rain = hourly_df[
                [
                    "Date",
                    "Precipitation"
                ]
            ].set_index("Date")

            st.markdown("**Hourly precipitation**")

            st.bar_chart(
                hourly_rain,
                height=220
            )

else:

    st.warning(
        "Weather service could not be reached."
    )


# ============================================================
# SOURCES / METHODOLOGY
# ============================================================

st.header("7 · Sources and Methodology")

source_table = pd.DataFrame({
    "Indicator": [
        "GDP Growth",
        "Inflation",
        "Manufacturing Growth",
        "Policy Rates",
        "Public Finances",
        "Exports & Imports",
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
        "RBI Data Bank historical compilation",
        "World Bank",
        "World Bank",
        "World Bank",
        "FRED",
        "Calculated cross-rate",
        "Calculated USD/AED peg",
        "Calculated approximate cross-rate",
        "Open-Meteo"
    ],
    "Frequency": [
        "Annual",
        "Annual",
        "Annual",
        "Monthly",
        "Annual",
        "Annual",
        "Annual",
        "Daily",
        "Daily",
        "Daily approximation",
        "Daily approximation",
        "Hourly / daily forecast"
    ]
})

st.dataframe(
    source_table,
    use_container_width=True,
    hide_index=True
)

st.markdown("""
### Data-source links

- [Reserve Bank of India](https://www.rbi.org.in/)
- [RBI Data Bank](https://data.rbi.org.in/DBIE/#/dbie/home)
- [World Bank India Indicators](https://data.worldbank.org/country/india)
- [FRED USD/INR](https://fred.stlouisfed.org/series/DEXINUS)
- [FRED USD/EUR](https://fred.stlouisfed.org/series/DEXUSEU)
- [Open-Meteo](https://open-meteo.com/)
""")

st.markdown("""
### Methodology notes

- The year selector applies to the historical economic, financial and FX sections.
- World Bank macroeconomic indicators are annual and cannot show intra-year movements.
- Historical RBI rates are monthly.
- Repo history begins later than Bank Rate history.
- SDF and MSF series only exist from their introduction dates.
- EUR/INR is calculated using USD/INR and USD/EUR.
- AED/INR is approximated using the USD/AED peg.
- KWD/INR is an approximation and is not represented as a direct historical RBI reference rate.
- Trade balance is calculated as exports minus imports.
- Weather charts show forecast data, not historical climate data.
- Weather forecast includes temperature, humidity, wind and precipitation.
""")

# ============================================================
# REFRESH TIMESTAMP
# ============================================================

now = datetime.now(
    ZoneInfo("Asia/Kolkata")
)

st.divider()

st.caption(
    f"Dashboard rendered: {now.strftime('%d %B %Y · %I:%M:%S %p IST')}"
)

st.caption(
    "The latest observation date is shown separately below each chart."
)
