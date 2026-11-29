import streamlit as st
import requests
import pandas as pd
import plotly.express as px
import re
from datetime import date, datetime, timedelta

# ============================================================
# INDIA ECONOMIC & FINANCIAL DASHBOARD
# Re-audited version
# ============================================================

st.set_page_config(
    page_title="India Economic & Financial Dashboard",
    page_icon="🇮🇳",
    layout="wide"
)

st.title("🇮🇳 India · Economic & Financial Dashboard")
st.caption(
    "Economic growth, inflation, monetary conditions, external sector, "
    "exchange rates and weather."
)

# ============================================================
# CONFIGURATION
# ============================================================

TODAY = date.today()
CURRENT_YEAR = TODAY.year

MIN_YEAR = 1947
MAX_YEAR = CURRENT_YEAR

WB_API = "https://api.worldbank.org/v2/country/IND/indicator/"
FX_API = "https://api.frankfurter.dev/v1/"
WEATHER_API = "https://archive-api.open-meteo.com/v1/archive"

RBI_HOME = "https://www.rbi.org.in/"
RBI_REFERENCE_ARCHIVE = (
    "https://www.rbi.org.in/Scripts/ReferenceRateArchive.aspx"
)
RBI_DBIE = "https://data.rbi.org.in/"
MOSPI = "https://www.mospi.gov.in/"
IMD = "https://mausam.imd.gov.in/"
IMD_API_PORTAL = "https://api.imd.gov.in/public/"
WORLD_BANK = "https://api.worldbank.org/"
FRANKFURTER = "https://frankfurter.dev/"
OPEN_METEO = "https://open-meteo.com/"

# Transparent cross-rate assumptions
AED_PER_USD = 3.6725
KWD_PER_USD_APPROX = 0.3066

# ============================================================
# SIDEBAR
# ============================================================

st.sidebar.title("Dashboard Controls")

year_options = list(range(MIN_YEAR, MAX_YEAR + 1))

start_year = st.sidebar.selectbox(
    "Start year",
    year_options,
    index=year_options.index(2022)
    if 2022 in year_options else 0
)

end_year = st.sidebar.selectbox(
    "End year",
    year_options,
    index=year_options.index(MAX_YEAR)
)

if start_year > end_year:
    st.sidebar.error("Start year cannot be later than end year.")
    st.stop()

start_date = f"{start_year}-01-01"
selected_end_date = f"{end_year}-12-31"

# Never request future observations
actual_end_date = min(
    date.fromisoformat(selected_end_date),
    TODAY
)

actual_end = actual_end_date.strftime("%Y-%m-%d")

st.sidebar.markdown("---")
st.sidebar.markdown(
    f"**Selected period:** {start_year}–{end_year}"
)

st.sidebar.caption(
    f"Data requests are capped at {actual_end} "
    "to avoid requesting future observations."
)

if st.sidebar.button("🔄 Refresh data"):
    st.cache_data.clear()
    st.rerun()

# ============================================================
# HELPERS
# ============================================================

def safe_request(url, params=None, timeout=35):
    try:
        response = requests.get(
            url,
            params=params,
            timeout=timeout,
            headers={
                "User-Agent": "IndiaEconomicDashboard/2.0"
            }
        )
        response.raise_for_status()
        return response
    except Exception:
        return None


def filter_annual(df):
    if df.empty:
        return df

    return df[
        (df["Year"] >= start_year) &
        (df["Year"] <= end_year)
    ].copy()


def filter_dates(df, date_col="Date"):
    if df.empty:
        return df

    df = df.copy()

    df[date_col] = pd.to_datetime(df[date_col])

    start = pd.Timestamp(start_date)
    end = pd.Timestamp(actual_end)

    return df[
        (df[date_col] >= start) &
        (df[date_col] <= end)
    ].copy()


def latest_observation(df, date_column="Year"):
    if df.empty:
        return None

    return df.sort_values(date_column).iloc[-1]


def format_latest(df, value_column="Value", date_column="Year"):
    if df.empty:
        return "Latest observation: unavailable"

    latest = latest_observation(df, date_column)

    if date_column == "Year":
        obs_date = str(int(latest[date_column]))
    else:
        obs_date = pd.to_datetime(
            latest[date_column]
        ).strftime("%d %b %Y")

    return (
        f"Latest observation: "
        f"{latest[value_column]:,.2f} · {obs_date}"
    )


def show_line_chart(
    df,
    title,
    y_title,
    x_column="Year",
    y_column="Value",
    date_axis=False
):
    if df.empty:
        st.warning(
            f"No actual observations are available for "
            f"{title} within {start_year}–{end_year}."
        )
        return

    chart_df = df.copy()

    if x_column == "Year":
        # Convert annual numeric year into a true date.
        # This avoids Plotly displaying 2024.5, 2023.5 etc.
        chart_df["ChartDate"] = pd.to_datetime(
            chart_df["Year"].astype(str) + "-01-01"
        )
        x_column = "ChartDate"

    chart = px.line(
        chart_df,
        x=x_column,
        y=y_column,
        title=title
    )

    chart.update_traces(
        line=dict(width=2.5),
        connectgaps=False
    )

    chart.update_layout(
        height=390,
        margin=dict(l=10, r=10, t=45, b=40),
        xaxis_title="Date" if date_axis else "Year",
        yaxis_title=y_title,
        hovermode="x unified",
        template="plotly_white"
    )

    if date_axis or x_column == "ChartDate":
        chart.update_xaxes(
            tickformat="%Y",
            dtick="M12"
        )

    st.plotly_chart(
        chart,
        use_container_width=True
    )


def show_latest_value(df, value_column="Value", date_column="Year"):
    if df.empty:
        st.caption("Latest observation: unavailable")
        return

    latest = latest_observation(df, date_column)

    if date_column == "Year":
        obs = str(int(latest[date_column]))
    else:
        obs = pd.to_datetime(
            latest[date_column]
        ).strftime("%d %b %Y")

    st.markdown(
        f"**Latest observation: "
        f"{latest[value_column]:,.2f} · {obs}**"
    )


# ============================================================
# WORLD BANK DATA
# ============================================================

@st.cache_data(ttl=3600)
def get_world_bank_series(indicator, indicator_name):
    """
    World Bank annual data.
    The World Bank API is queried for the full available history.
    The dashboard selection is applied afterward.
    """

    url = f"{WB_API}{indicator}"

    params = {
        "format": "json",
        "per_page": 2000,
        "date": "1960:2030"
    }

    response = safe_request(url, params)

    if response is None:
        return pd.DataFrame()

    try:
        payload = response.json()

        if (
            not isinstance(payload, list)
            or len(payload) < 2
            or payload[1] is None
        ):
            return pd.DataFrame()

        rows = []

        for item in payload[1]:
            if item.get("value") is not None:
                rows.append({
                    "Year": int(item["date"]),
                    "Value": float(item["value"]),
                    "Indicator": indicator_name
                })

        df = pd.DataFrame(rows)

        if not df.empty:
            df = df.sort_values("Year").reset_index(drop=True)

        return df

    except Exception:
        return pd.DataFrame()


def wb_chart(indicator, title, units):
    full_df = get_world_bank_series(
        indicator,
        title
    )

    df = filter_annual(full_df)

    show_line_chart(
        df,
        title,
        units
    )

    show_latest_value(df)

    st.caption(
        f"Source: World Bank · Annual · {units}"
    )

    if not full_df.empty:
        first_year = int(full_df["Year"].min())
        last_year = int(full_df["Year"].max())

        st.caption(
            f"Actual source coverage: {first_year}–{last_year}. "
            "No observations are extrapolated."
        )

    return df


# ============================================================
# 1 · GROWTH AND INFLATION
# ============================================================

st.header("1 · Growth and Inflation")
st.divider()

col1, col2 = st.columns(2)

with col1:
    gdp_df = wb_chart(
        "NY.GDP.MKTP.KD.ZG",
        "Real GDP Growth",
        "% YoY"
    )

with col2:
    inflation_df = wb_chart(
        "FP.CPI.TOTL.ZG",
        "Consumer Price Inflation",
        "% YoY"
    )

col1, col2 = st.columns(2)

with col1:
    manufacturing_df = wb_chart(
        "NV.IND.MANF.KD.ZG",
        "Manufacturing Value-Added Growth",
        "% YoY"
    )

with col2:
    industrial_df = wb_chart(
        "NV.IND.TOTL.KD.ZG",
        "Industry Value-Added Growth",
        "% YoY"
    )

st.subheader("Latest Growth & Inflation Observations")

latest_rows = []

for name, df in [
    ("Real GDP Growth", gdp_df),
    ("Consumer Price Inflation", inflation_df),
    ("Manufacturing Growth", manufacturing_df),
    ("Industry Growth", industrial_df)
]:
    if not df.empty:
        last = latest_observation(df)

        latest_rows.append({
            "Indicator": name,
            "Latest Value": round(last["Value"], 2),
            "Observation Year": int(last["Year"])
        })

if latest_rows:
    st.dataframe(
        pd.DataFrame(latest_rows),
        use_container_width=True,
        hide_index=True
    )
else:
    st.warning(
        "No observations are available for the selected period."
    )

# ============================================================
# 2 · INTEREST RATES AND PUBLIC FINANCES
# ============================================================

st.header("2 · Interest Rates and Public Finances")
st.divider()

st.subheader("International Interest-Rate Indicators")

col1, col2 = st.columns(2)

with col1:
    real_interest_df = wb_chart(
        "FR.INR.RINR",
        "Real Interest Rate",
        "%"
    )

with col2:
    lending_rate_df = wb_chart(
        "FR.INR.LEND",
        "Lending Interest Rate",
        "%"
    )

# ------------------------------------------------------------
# RBI current policy rates
# ------------------------------------------------------------

@st.cache_data(ttl=3600)
def get_rbi_current_rates():
    response = safe_request(RBI_HOME)

    if response is None:
        return {}

    html = response.text

    patterns = {
        "Policy Repo Rate": r"Policy\s*Repo\s*Rate\s*[:|]?\s*([0-9.]+)\s*%",
        "Standing Deposit Facility": r"Standing\s*Deposit\s*Facility\s*Rate\s*[:|]?\s*([0-9.]+)\s*%",
        "Marginal Standing Facility": r"Marginal\s*Standing\s*Facility\s*Rate\s*[:|]?\s*([0-9.]+)\s*%",
        "Bank Rate": r"Bank\s*Rate\s*[:|]?\s*([0-9.]+)\s*%",
        "CRR": r"CRR\s*[:|]?\s*([0-9.]+)\s*%",
        "SLR": r"SLR\s*[:|]?\s*([0-9.]+)\s*%",
        "Fixed Reverse Repo": r"Fixed\s*Reverse\s*Repo\s*Rate\s*[:|]?\s*([0-9.]+)\s*%"
    }

    values = {}

    for name, pattern in patterns.items():
        match = re.search(
            pattern,
            html,
            flags=re.IGNORECASE
        )

        if match:
            values[name] = float(match.group(1))

    # Search for date appearing with current rates
    date_match = re.search(
        r"(?:As at|as on)\s+[^<\n]+",
        html,
        flags=re.IGNORECASE
    )

    if date_match:
        values["Date Label"] = (
            date_match.group(0).strip()
        )

    return values


st.subheader("RBI Current Monetary Policy Rates")

rbi_rates = get_rbi_current_rates()

if rbi_rates:

    policy_keys = [
        "Policy Repo Rate",
        "Standing Deposit Facility",
        "Marginal Standing Facility",
        "Bank Rate",
        "Fixed Reverse Repo",
        "CRR",
        "SLR"
    ]

    available_keys = [
        key for key in policy_keys
        if key in rbi_rates
    ]

    if available_keys:

        rate_columns = st.columns(
            min(4, len(available_keys))
        )

        for i, key in enumerate(available_keys):
            with rate_columns[i % len(rate_columns)]:
                st.metric(
                    key,
                    f"{rbi_rates[key]:.2f}%"
                )

        st.caption(
            "Source: RBI official website. "
            "These are current rates, not historical annual observations."
        )

        if "Date Label" in rbi_rates:
            st.caption(
                f"RBI rate observation: {rbi_rates['Date Label']}"
            )

    else:
        st.warning(
            "The RBI page was reached, but its current-rate fields "
            "could not be parsed reliably."
        )

else:
    st.warning(
        "RBI current policy-rate data could not be retrieved. "
        "Please verify directly from RBI."
    )

st.markdown(
    f"[RBI Official Website]({RBI_HOME})"
)

st.markdown(
    f"[RBI Database on Indian Economy]({RBI_DBIE})"
)

# ------------------------------------------------------------
# Public finances
# ------------------------------------------------------------

col1, col2 = st.columns(2)

with col1:
    debt_df = wb_chart(
        "GC.DOD.TOTL.GD.ZS",
        "Government Debt",
        "% of GDP"
    )

with col2:
    balance_df = wb_chart(
        "GC.NLD.TOTL.GD.ZS",
        "Government Net Lending / Borrowing",
        "% of GDP"
    )

# ============================================================
# 3 · EXTERNAL SECTOR
# ============================================================

st.header("3 · External Sector")
st.divider()

col1, col2 = st.columns(2)

with col1:
    exports_df = wb_chart(
        "NE.EXP.GNFS.CD",
        "Exports of Goods and Services",
        "US$"
    )

with col2:
    imports_df = wb_chart(
        "NE.IMP.GNFS.CD",
        "Imports of Goods and Services",
        "US$"
    )

col1, col2 = st.columns(2)

with col1:
    reserves_df = wb_chart(
        "FI.RES.TOTL.CD",
        "Foreign Exchange Reserves",
        "US$"
    )

with col2:

    if (
        not exports_df.empty
        and not imports_df.empty
    ):

        trade = pd.merge(
            exports_df[["Year", "Value"]],
            imports_df[["Year", "Value"]],
            on="Year",
            suffixes=("_Exports", "_Imports")
        )

        trade["Value"] = (
            trade["Value_Exports"]
            - trade["Value_Imports"]
        )

        trade["Indicator"] = "Exports minus Imports"

        trade = filter_annual(trade)

        show_line_chart(
            trade,
            "Exports Minus Imports",
            "US$"
        )

        show_latest_value(trade)

        st.caption(
            "Source: World Bank. Calculated as exports less imports."
        )

    else:
        st.warning(
            "Trade balance data unavailable for the selected period."
        )

# ============================================================
# 4 · EXCHANGE RATES AND CURRENCY MONITOR
# ============================================================

st.header("4 · Exchange Rates and Currency Monitor")
st.divider()

st.info(
    "Quotation convention: INR per 1 unit of foreign currency. "
    "For example, INR per USD means rupees required to buy one US dollar."
)

st.caption(
    "Historical exchange rates are retrieved from the Frankfurter "
    "reference-rate API. Currency coverage and observation dates vary. "
    "AED and KWD are calculated cross-rates and are not presented as "
    "direct RBI historical quotations."
)

@st.cache_data(ttl=3600)
def get_fx_history(start, end):
    """
    Historical EUR-based exchange rates.

    INR per USD = EUR/INR ÷ EUR/USD
    INR per EUR = EUR/INR
    INR per AED = INR/USD ÷ AED per USD peg
    INR per KWD = INR/USD ÷ approximate KWD per USD reference
    """

    if start > end:
        return pd.DataFrame()

    url = f"{FX_API}{start}..{end}"

    params = {
        "from": "EUR",
        "to": "INR,USD"
    }

    response = safe_request(url, params)

    if response is None:
        return pd.DataFrame()

    try:
        data = response.json()

        rates = data.get("rates", {})

        rows = []

        for dt, values in rates.items():

            eur_inr = values.get("INR")
            eur_usd = values.get("USD")

            if (
                eur_inr is None
                or eur_usd is None
                or eur_usd == 0
            ):
                continue

            inr_usd = eur_inr / eur_usd

            rows.append({
                "Date": pd.to_datetime(dt),
                "INR per USD": inr_usd,
                "INR per EUR": eur_inr,
                "INR per AED": inr_usd / AED_PER_USD,
                "INR per KWD": inr_usd / KWD_PER_USD_APPROX
            })

        df = pd.DataFrame(rows)

        if not df.empty:
            df = df.sort_values("Date")

        return df

    except Exception:
        return pd.DataFrame()


# Prevent requests into the future
fx_df = get_fx_history(
    start_date,
    actual_end
)

fx_df = filter_dates(
    fx_df,
    "Date"
)

if not fx_df.empty:

    latest_fx = fx_df.sort_values("Date").iloc[-1]

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "INR per USD",
        f"₹{latest_fx['INR per USD']:.4f}"
    )

    c2.metric(
        "INR per EUR",
        f"₹{latest_fx['INR per EUR']:.4f}"
    )

    c3.metric(
        "INR per AED",
        f"₹{latest_fx['INR per AED']:.4f}"
    )

    c4.metric(
        "INR per KWD",
        f"₹{latest_fx['INR per KWD']:.4f}"
    )

    st.caption(
        "Latest historical FX observation in selected period: "
        f"{latest_fx['Date'].strftime('%d %b %Y')}"
    )

    col1, col2 = st.columns(2)

    with col1:
        show_line_chart(
            fx_df,
            "INR per USD",
            "INR per 1 USD",
            x_column="Date",
            y_column="INR per USD",
            date_axis=True
        )

    with col2:
        show_line_chart(
            fx_df,
            "INR per EUR",
            "INR per 1 EUR",
            x_column="Date",
            y_column="INR per EUR",
            date_axis=True
        )

    col3, col4 = st.columns(2)

    with col3:
        show_line_chart(
            fx_df,
            "INR per AED",
            "INR per 1 AED",
            x_column="Date",
            y_column="INR per AED",
            date_axis=True
        )

    with col4:
        show_line_chart(
            fx_df,
            "INR per KWD",
            "INR per 1 KWD",
            x_column="Date",
            y_column="INR per KWD",
            date_axis=True
        )

    st.caption(
        "AED calculation: INR per USD ÷ 3.6725 AED per USD. "
        "KWD calculation: INR per USD ÷ approximate 0.3066 KWD per USD. "
        "The KWD series is an approximate cross-rate, not a direct RBI quote."
    )

else:
    st.warning(
        "No historical FX observations were returned for the selected period. "
        "Frankfurter historical data starts in 1999, so earlier selected "
        "years will correctly show no FX observations."
    )

# ============================================================
# 5 · WEATHER MONITOR
# ============================================================

st.header("5 · Weather Monitor")
st.divider()

st.caption(
    "Location: New Delhi, India. Historical daily weather is aggregated "
    "into monthly observations. Historical weather and forecasts are "
    "separate datasets."
)

# Weather data cannot extend into the future.
weather_end = actual_end

@st.cache_data(ttl=3600)
def get_weather_history(start, end):

    params = {
        "latitude": 28.6139,
        "longitude": 77.2090,
        "start_date": start,
        "end_date": end,
        "daily": (
            "temperature_2m_mean,"
            "relative_humidity_2m_mean,"
            "wind_speed_10m_mean,"
            "precipitation_sum"
        ),
        "timezone": "Asia/Kolkata"
    }

    response = safe_request(
        WEATHER_API,
        params
    )

    if response is None:
        return pd.DataFrame()

    try:
        data = response.json()

        daily = data.get("daily", {})

        if not daily or not daily.get("time"):
            return pd.DataFrame()

        df = pd.DataFrame({
            "Date": pd.to_datetime(
                daily.get("time", [])
            ),
            "Temperature": daily.get(
                "temperature_2m_mean", []
            ),
            "Humidity": daily.get(
                "relative_humidity_2m_mean", []
            ),
            "Wind": daily.get(
                "wind_speed_10m_mean", []
            ),
            "Precipitation": daily.get(
                "precipitation_sum", []
            )
        })

        if df.empty:
            return df

        # Remove missing values safely
        df = df.dropna(
            subset=["Date"]
        )

        df["Month"] = (
            df["Date"]
            .dt.to_period("M")
            .dt.to_timestamp()
        )

        monthly = (
            df.groupby("Month")
            .agg({
                "Temperature": "mean",
                "Humidity": "mean",
                "Wind": "mean",
                "Precipitation": "sum"
            })
            .reset_index()
        )

        return monthly

    except Exception:
        return pd.DataFrame()


weather_df = get_weather_history(
    start_date,
    weather_end
)

if not weather_df.empty:

    col1, col2 = st.columns(2)

    with col1:
        show_line_chart(
            weather_df,
            "Monthly Average Temperature",
            "°C",
            x_column="Month",
            y_column="Temperature",
            date_axis=True
        )

    with col2:
        show_line_chart(
            weather_df,
            "Monthly Average Relative Humidity",
            "%",
            x_column="Month",
            y_column="Humidity",
            date_axis=True
        )

    col3, col4 = st.columns(2)

    with col3:
        show_line_chart(
            weather_df,
            "Monthly Average Wind Speed",
            "km/h",
            x_column="Month",
            y_column="Wind",
            date_axis=True
        )

    with col4:
        show_line_chart(
            weather_df,
            "Monthly Precipitation",
            "mm",
            x_column="Month",
            y_column="Precipitation",
            date_axis=True
        )

    latest_weather = weather_df.sort_values(
        "Month"
    ).iloc[-1]

    st.caption(
        "Latest historical weather month: "
        f"{latest_weather['Month'].strftime('%b %Y')}"
    )

    st.caption(
        "Source: Open-Meteo Historical Weather API. "
        "Monthly temperature, humidity and wind are averages of daily values; "
        "precipitation is the sum of daily precipitation."
    )

else:
    st.warning(
        "Historical weather could not be retrieved for the selected period. "
        "The request is capped at the latest completed date to prevent "
        "future-date API errors."
    )

# ============================================================
# 6 · SOURCES AND METHODOLOGY
# ============================================================

st.header("6 · Sources and Methodology")
st.divider()

sources = pd.DataFrame([
    {
        "Indicator": "GDP, inflation, industry, manufacturing",
        "Source": "World Bank",
        "Frequency": "Annual",
        "URL": "https://api.worldbank.org/"
    },
    {
        "Indicator": "Government debt and fiscal balance",
        "Source": "World Bank",
        "Frequency": "Annual",
        "URL": "https://api.worldbank.org/"
    },
    {
        "Indicator": "Exports, imports and reserves",
        "Source": "World Bank",
        "Frequency": "Annual",
        "URL": "https://api.worldbank.org/"
    },
    {
        "Indicator": "Current monetary-policy rates",
        "Source": "Reserve Bank of India",
        "Frequency": "Current published rate",
        "URL": "https://www.rbi.org.in/"
    },
    {
        "Indicator": "Historical exchange rates",
        "Source": "Frankfurter reference-rate API",
        "Frequency": "Daily business-day reference rates",
        "URL": "https://frankfurter.dev/"
    },
    {
        "Indicator": "Historical weather",
        "Source": "Open-Meteo historical weather",
        "Frequency": "Daily observations aggregated monthly",
        "URL": "https://open-meteo.com/"
    },
    {
        "Indicator": "Official Indian weather forecasts and warnings",
        "Source": "India Meteorological Department",
        "Frequency": "Current and forecast",
        "URL": "https://mausam.imd.gov.in/"
    },
    {
        "Indicator": "Indian official macroeconomic statistics",
        "Source": "MoSPI",
        "Frequency": "Monthly/quarterly/annual, depending on series",
        "URL": "https://www.mospi.gov.in/"
    },
    {
        "Indicator": "Indian financial and monetary statistics",
        "Source": "RBI DBIE",
        "Frequency": "Series-dependent",
        "URL": "https://data.rbi.org.in/"
    }
])

st.dataframe(
    sources,
    use_container_width=True,
    hide_index=True
)

# ------------------------------------------------------------
# Methodology
# ------------------------------------------------------------

with st.expander("Exchange-rate methodology"):
    st.markdown(
        """
        **Quotation convention:** INR per 1 unit of foreign currency.

        **INR per USD:** calculated using EUR/INR divided by EUR/USD.

        **INR per EUR:** EUR/INR reference rate.

        **INR per AED:** calculated using INR/USD divided by
        3.6725 AED per USD.

        **INR per KWD:** calculated using INR/USD divided by an
        approximate 0.3066 KWD per USD reference.

        AED and KWD cross-rates are clearly identified as calculations,
        not direct RBI-published INR exchange rates.
        """
    )

with st.expander("Historical data availability"):
    st.markdown(
        """
        The selected date range does not guarantee that every source
        contains data for every year.

        **World Bank:** many annual macroeconomic indicators begin in
        1960 or later. Selecting 1947 is allowed, but observations
        before the actual source coverage will not be invented.

        **Exchange rates:** historical daily reference-rate data begins
        in 1999 in the source used by this dashboard.

        **Weather:** historical archive data is used only through the
        latest completed date. Future dates are not requested.

        The dashboard reports the latest observation available for
        each indicator separately from the selected end year.
        """
    )

with st.expander("Official-source priority"):
    st.markdown(
        """
        Official sources are prioritized where a directly accessible
        dataset or endpoint is available:

        - Reserve Bank of India (RBI)
        - RBI Database on Indian Economy (DBIE)
        - Ministry of Statistics and Programme Implementation (MoSPI)
        - India Meteorological Department (IMD)
        - World Bank for internationally comparable historical
          macroeconomic datasets

        Where a direct official historical dataset cannot be reliably
        retrieved programmatically, the dashboard clearly identifies
        the secondary source and does not label it as official Indian data.
        """
    )

with st.expander("Data limitations"):
    st.markdown(
        """
        - Annual indicators may lag the current year.
        - Historical data can be revised by the source.
        - The latest observation date may differ by indicator.
        - Historical exchange-rate series may not cover all currencies.
        - AED and KWD are cross-rate estimates in this version.
        - Weather data is historical reanalysis, not a direct IMD
          station observation.
        - Current RBI rates are separate from historical rate series.
        - Missing values are not interpolated or fabricated.
        """
    )

# ============================================================
# FOOTER
# ============================================================

st.divider()

st.caption(
    f"Dashboard page refresh: "
    f"{datetime.now().strftime('%d %b %Y, %H:%M:%S')}"
)

st.caption(
    f"Selected period: {start_year}–{end_year} | "
    f"Data requests capped at: {actual_end}"
)

st.caption(
    "For educational and economic monitoring purposes. "
    "Source publication dates and revisions vary by indicator."
)
