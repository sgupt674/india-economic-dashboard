import streamlit as st
import pandas as pd
import requests
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, date
from zoneinfo import ZoneInfo

# ============================================================
# PAGE CONFIG
# ============================================================

st.set_page_config(
    page_title="India Economic & Financial Dashboard",
    page_icon="🇮🇳",
    layout="wide"
)

st.title("🇮🇳 India Economic & Financial Dashboard")
st.caption(
    "Historical monitoring of India's growth, inflation, monetary policy, "
    "financial markets, exchange rates, external sector and weather."
)

# ============================================================
# CONSTANTS
# ============================================================

CURRENT_YEAR = 2026
INDIA_LAT = 28.6139
INDIA_LON = 77.2090
WEATHER_LOCATION = "New Delhi"

WORLD_BANK_API = "https://api.worldbank.org/v2"
FRANKFURTER_API = "https://api.frankfurter.dev/v1"
OPEN_METEO_API = "https://api.open-meteo.com/v1"

RBI_URL = "https://www.rbi.org.in/"
WORLD_BANK_URL = "https://data.worldbank.org/country/india"
FRANKFURTER_URL = "https://frankfurter.dev/"
OPEN_METEO_URL = "https://open-meteo.com/"

# ============================================================
# GLOBAL YEAR SELECTOR
# ============================================================

st.sidebar.title("Dashboard Controls")

start_year = st.sidebar.selectbox(
    "Start Year",
    options=list(range(1947, CURRENT_YEAR + 1)),
    index=list(range(1947, CURRENT_YEAR + 1)).index(2000),
    key="start_year"
)

end_year = st.sidebar.selectbox(
    "End Year",
    options=list(range(1947, CURRENT_YEAR + 1)),
    index=list(range(1947, CURRENT_YEAR + 1)).index(CURRENT_YEAR),
    key="end_year"
)

if start_year > end_year:
    st.sidebar.error("Start Year cannot be later than End Year.")
    st.stop()

st.sidebar.markdown("---")

if st.sidebar.button("🔄 Refresh official/historical data"):
    st.cache_data.clear()
    st.rerun()

st.sidebar.markdown("---")
st.sidebar.markdown("### Dashboard Coverage")
st.sidebar.markdown("🇮🇳 India")
st.sidebar.markdown("🏦 Monetary policy")
st.sidebar.markdown("📊 Economic statistics")
st.sidebar.markdown("💱 Exchange rates")
st.sidebar.markdown("🌦️ Weather")

st.sidebar.caption(
    "The selected year range controls all historical charts where "
    "the source provides observations for the selected period."
)

# ============================================================
# HELPERS
# ============================================================

def format_latest(value, decimals=2):
    if pd.isna(value):
        return "N/A"
    return f"{value:,.{decimals}f}"


def latest_observation(df, date_col="date", value_col="value"):
    if df is None or df.empty:
        return None, None

    temp = df.dropna(subset=[value_col]).sort_values(date_col)

    if temp.empty:
        return None, None

    row = temp.iloc[-1]
    return row[date_col], row[value_col]


def filter_years(df, start, end, date_col="date"):
    if df is None or df.empty:
        return pd.DataFrame()

    temp = df.copy()

    temp[date_col] = pd.to_datetime(temp[date_col], errors="coerce")
    temp = temp.dropna(subset=[date_col])

    temp = temp[
        (temp[date_col].dt.year >= start) &
        (temp[date_col].dt.year <= end)
    ]

    return temp


def show_chart(
    df,
    title,
    y_label,
    source,
    latest_text=None,
    date_col="date",
    value_col="value"
):
    if df is None or df.empty:
        st.warning(
            f"No observations are available for {title} "
            f"within {start_year}–{end_year}."
        )
        return

    df = df.copy()
    df[date_col] = pd.to_datetime(df[date_col], errors="coerce")
    df = df.dropna(subset=[date_col, value_col])
    df = df.sort_values(date_col)

    if df.empty:
        st.warning(f"No usable observations for {title}.")
        return

    fig = px.line(
        df,
        x=date_col,
        y=value_col,
        title=title,
        markers=False
    )

    fig.update_layout(
        height=350,
        margin=dict(l=10, r=10, t=45, b=10),
        xaxis_title="",
        yaxis_title=y_label,
        hovermode="x unified",
        showlegend=False
    )

    fig.update_xaxes(
        rangeslider_visible=False,
        showgrid=False
    )

    fig.update_yaxes(
        gridcolor="#E5EAF0"
    )

    st.plotly_chart(fig, use_container_width=True)

    latest_date, latest_value = latest_observation(
        df,
        date_col=date_col,
        value_col=value_col
    )

    if latest_date is not None:
        if latest_text:
            st.markdown(
                f"**{latest_text}: {latest_value:,.2f} · "
                f"{pd.to_datetime(latest_date).strftime('%b %Y')}**"
            )
        else:
            st.markdown(
                f"**Latest observation: {latest_value:,.2f} · "
                f"{pd.to_datetime(latest_date).strftime('%b %Y')}**"
            )

    st.caption(source)


def show_indicator_chart(
    df,
    title,
    unit,
    source,
    latest_label=None
):
    selected = filter_years(
        df,
        start_year,
        end_year
    )

    show_chart(
        selected,
        title,
        unit,
        source,
        latest_text=latest_label
    )


# ============================================================
# WORLD BANK DATA
# ============================================================

@st.cache_data(ttl=3600, show_spinner=False)
def get_world_bank_indicator(indicator_code):
    """
    Retrieves historical World Bank indicator data for India.
    """

    url = (
        f"{WORLD_BANK_API}/country/IND/indicator/"
        f"{indicator_code}?format=json&per_page=20000"
    )

    try:
        response = requests.get(url, timeout=30)
        response.raise_for_status()

        data = response.json()

        if len(data) < 2 or data[1] is None:
            return pd.DataFrame()

        records = []

        for item in data[1]:
            if item.get("value") is not None:
                records.append({
                    "date": pd.to_datetime(
                        str(item["date"]),
                        format="%Y"
                    ),
                    "value": float(item["value"])
                })

        df = pd.DataFrame(records)

        if not df.empty:
            df = df.sort_values("date")

        return df

    except Exception as e:
        return pd.DataFrame()


# ============================================================
# WORLD BANK INDICATORS
# ============================================================

WB_INDICATORS = {
    "GDP Growth": {
        "code": "NY.GDP.MKTP.KD.ZG",
        "unit": "% YoY",
        "source": "World Bank – Annual GDP growth"
    },

    "Consumer Price Inflation": {
        "code": "FP.CPI.TOTL.ZG",
        "unit": "% YoY",
        "source": "World Bank – Annual consumer price inflation"
    },

    "Manufacturing Value-Added Growth": {
        "code": "NV.IND.MANF.KD.ZG",
        "unit": "% YoY",
        "source": "World Bank – Manufacturing value added growth"
    },

    "Central Government Debt": {
        "code": "GC.DOD.TOTL.GD.ZS",
        "unit": "% of GDP",
        "source": "World Bank – Central government debt"
    },

    "Government Net Lending / Borrowing": {
        "code": "GC.NLD.TOTL.GD.ZS",
        "unit": "% of GDP",
        "source": "World Bank – Government net lending/borrowing"
    },

    "Exports of Goods and Services": {
        "code": "NE.EXP.GNFS.CD",
        "unit": "US$",
        "source": "World Bank – Exports of goods and services"
    },

    "Imports of Goods and Services": {
        "code": "NE.IMP.GNFS.CD",
        "unit": "US$",
        "source": "World Bank – Imports of goods and services"
    },

    "Forex Reserves": {
        "code": "FI.RES.TOTL.CD",
        "unit": "US$",
        "source": "World Bank – Total reserves"
    }
}

# ============================================================
# SECTION 1 – GROWTH AND INFLATION
# ============================================================

st.header("1 · Growth and Inflation")

col1, col2 = st.columns(2)

with col1:
    gdp = get_world_bank_indicator(
        WB_INDICATORS["GDP Growth"]["code"]
    )

    show_indicator_chart(
        gdp,
        "Real GDP Growth",
        "% YoY",
        "Source: World Bank · Annual"
    )

with col2:
    inflation = get_world_bank_indicator(
        WB_INDICATORS["Consumer Price Inflation"]["code"]
    )

    show_indicator_chart(
        inflation,
        "Consumer Price Inflation",
        "% YoY",
        "Source: World Bank · Annual"
    )

col3, col4 = st.columns(2)

with col3:
    manufacturing = get_world_bank_indicator(
        WB_INDICATORS["Manufacturing Value-Added Growth"]["code"]
    )

    show_indicator_chart(
        manufacturing,
        "Manufacturing Value-Added Growth",
        "% YoY",
        "Source: World Bank · Annual"
    )

with col4:
    if not gdp.empty or not inflation.empty:
        summary = []

        for indicator_name, df in [
            ("GDP Growth", gdp),
            ("Inflation", inflation),
            ("Manufacturing Growth", manufacturing)
        ]:
            if not df.empty:
                obs_date, obs_value = latest_observation(df)

                summary.append({
                    "Indicator": indicator_name,
                    "Latest Value": round(obs_value, 2),
                    "Observation Year": obs_date.year
                })

        if summary:
            st.subheader("Latest observations")
            st.dataframe(
                pd.DataFrame(summary),
                use_container_width=True,
                hide_index=True
            )

# ============================================================
# SECTION 2 – INTEREST RATES AND PUBLIC FINANCES
# ============================================================

st.header("2 · Interest Rates and Public Finances")

st.subheader("Current RBI Monetary Policy Rates")

st.markdown(
    "Historical monetary-policy series are being developed separately. "
    "Current published RBI rates are shown below where detected."
)

# RBI current policy-rate information is shown as a link.
# We avoid inventing historical observations.

rbi_col1, rbi_col2, rbi_col3 = st.columns(3)

with rbi_col1:
    st.metric("RBI Official Source", "Reserve Bank of India")

with rbi_col2:
    st.metric("Historical Coverage", "Source verification required")

with rbi_col3:
    st.metric("Current Rates", "See RBI publication")

st.markdown(
    f"[Open RBI official website]({RBI_URL})"
)

st.info(
    "The current RBI rate panel is intentionally not populated with "
    "unverified values. Historical repo, Bank Rate, SDF, MSF, CRR and "
    "SLR series require a verified RBI historical dataset."
)

col1, col2 = st.columns(2)

with col1:
    debt = get_world_bank_indicator(
        WB_INDICATORS["Central Government Debt"]["code"]
    )

    show_indicator_chart(
        debt,
        "Central Government Debt",
        "% of GDP",
        "Source: World Bank · Annual"
    )

with col2:
    government_balance = get_world_bank_indicator(
        WB_INDICATORS["Government Net Lending / Borrowing"]["code"]
    )

    show_indicator_chart(
        government_balance,
        "Government Net Lending / Borrowing",
        "% of GDP",
        "Source: World Bank · Annual"
    )

# ============================================================
# SECTION 3 – EXTERNAL SECTOR
# ============================================================

st.header("3 · External Sector")

col1, col2 = st.columns(2)

with col1:
    exports = get_world_bank_indicator(
        WB_INDICATORS["Exports of Goods and Services"]["code"]
    )

    show_indicator_chart(
        exports,
        "Exports of Goods and Services",
        "US$",
        "Source: World Bank · Annual"
    )

with col2:
    imports = get_world_bank_indicator(
        WB_INDICATORS["Imports of Goods and Services"]["code"]
    )

    show_indicator_chart(
        imports,
        "Imports of Goods and Services",
        "US$",
        "Source: World Bank · Annual"
    )

col3, col4 = st.columns(2)

with col3:
    reserves = get_world_bank_indicator(
        WB_INDICATORS["Forex Reserves"]["code"]
    )

    show_indicator_chart(
        reserves,
        "Foreign Exchange Reserves",
        "US$",
        "Source: World Bank · Annual"
    )

with col4:
    if not exports.empty and not imports.empty:
        trade = exports.merge(
            imports,
            on="date",
            suffixes=("_exports", "_imports")
        )

        trade["value"] = (
            trade["value_exports"] - trade["value_imports"]
        )

        show_indicator_chart(
            trade,
            "Exports Minus Imports",
            "US$",
            "Calculated from World Bank exports and imports data"
        )

# ============================================================
# SECTION 4 – EXCHANGE RATES
# ============================================================

st.header("4 · Exchange Rates and Currency Monitor")

st.info(
    "Quotation convention: INR per 1 unit of foreign currency. "
    "For example, INR per USD is the number of Indian rupees required "
    "to purchase one US dollar."
)

st.caption(
    "Historical exchange rates are sourced from the ECB reference-rate "
    "database through the Frankfurter API. This historical source begins "
    "in 1999; therefore, selecting years before 1999 will not create "
    "artificial observations."
)

# ============================================================
# FRANKFURTER HISTORICAL DATA
# ============================================================

@st.cache_data(ttl=3600, show_spinner=False)
def get_fx_historical(start_date, end_date):
    """
    Fetch ECB-based historical currency data.

    Frankfurter provides currency values relative to EUR.
    We calculate INR per foreign currency as:

    INR per currency = INR per EUR / foreign currency per EUR
    """

    url = (
        f"{FRANKFURTER_API}/{start_date}..{end_date}"
        "?from=EUR&to=INR,USD,AED,KWD"
    )

    try:
        response = requests.get(url, timeout=60)
        response.raise_for_status()

        data = response.json()

        records = []

        for date_string, rates in data.get("rates", {}).items():

            eur_to_inr = rates.get("INR")
            eur_to_usd = rates.get("USD")
            eur_to_aed = rates.get("AED")
            eur_to_kwd = rates.get("KWD")

            if eur_to_inr is None:
                continue

            date_value = pd.to_datetime(date_string)

            # INR per foreign currency unit
            inr_per_eur = eur_to_inr

            inr_per_usd = (
                eur_to_inr / eur_to_usd
                if eur_to_usd else None
            )

            inr_per_aed = (
                eur_to_inr / eur_to_aed
                if eur_to_aed else None
            )

            inr_per_kwd = (
                eur_to_inr / eur_to_kwd
                if eur_to_kwd else None
            )

            records.append({
                "date": date_value,
                "INR per USD": inr_per_usd,
                "INR per EUR": inr_per_eur,
                "INR per AED": inr_per_aed,
                "INR per KWD": inr_per_kwd
            })

        df = pd.DataFrame(records)

        if not df.empty:
            df = df.sort_values("date")

        return df

    except Exception as e:
        return pd.DataFrame()


# The FX source starts in 1999.
# To display data selected by the sidebar, we retrieve the actual
# source coverage needed for that range.

fx_start_year = max(start_year, 1999)

fx_start_date = f"{fx_start_year}-01-01"

fx_end_date = (
    f"{end_year}-12-31"
    if end_year < CURRENT_YEAR
    else date.today().isoformat()
)

fx_data = get_fx_historical(
    fx_start_date,
    fx_end_date
)

# ============================================================
# FX CURRENT RATE CARDS
# ============================================================

if not fx_data.empty:

    latest_fx = fx_data.sort_values("date").iloc[-1]

    card1, card2, card3, card4 = st.columns(4)

    with card1:
        st.metric(
            "INR per USD",
            f"₹{latest_fx['INR per USD']:,.4f}"
            if pd.notna(latest_fx["INR per USD"])
            else "N/A"
        )

    with card2:
        st.metric(
            "INR per EUR",
            f"₹{latest_fx['INR per EUR']:,.4f}"
            if pd.notna(latest_fx["INR per EUR"])
            else "N/A"
        )

    with card3:
        st.metric(
            "INR per AED",
            f"₹{latest_fx['INR per AED']:,.4f}"
            if pd.notna(latest_fx["INR per AED"])
            else "N/A"
        )

    with card4:
        st.metric(
            "INR per KWD",
            f"₹{latest_fx['INR per KWD']:,.4f}"
            if pd.notna(latest_fx["INR per KWD"])
            else "N/A"
        )

    st.caption(
        f"Latest FX observation available: "
        f"{pd.to_datetime(latest_fx['date']).strftime('%d %b %Y')}"
    )

else:
    st.warning(
        "The historical FX API did not return data. "
        "The source response is empty or unavailable."
    )

# ============================================================
# FX HISTORICAL CHARTS
# ============================================================

st.subheader(
    f"Historical Currency Movements · {start_year}–{end_year}"
)

if not fx_data.empty:

    selected_fx = filter_years(
        fx_data,
        start_year,
        end_year
    )

    fx_col1, fx_col2 = st.columns(2)

    with fx_col1:
        show_chart(
            selected_fx,
            "INR per USD",
            "Indian Rupees per US Dollar",
            "Source: ECB reference-rate data via Frankfurter",
            value_col="INR per USD"
        )

    with fx_col2:
        show_chart(
            selected_fx,
            "INR per EUR",
            "Indian Rupees per Euro",
            "Source: ECB reference-rate data via Frankfurter",
            value_col="INR per EUR"
        )

    fx_col3, fx_col4 = st.columns(2)

    with fx_col3:
        show_chart(
            selected_fx,
            "INR per AED",
            "Indian Rupees per UAE Dirham",
            "Calculated cross-rate using EUR reference rates",
            value_col="INR per AED"
        )

    with fx_col4:
        show_chart(
            selected_fx,
            "INR per KWD",
            "Indian Rupees per Kuwaiti Dinar",
            "Calculated cross-rate using EUR reference rates",
            value_col="INR per KWD"
        )

else:
    st.warning(
        "Historical FX charts could not be loaded. "
        "Please use the Refresh button and check the source diagnostics."
    )

# ============================================================
# SECTION 5 – WEATHER
# ============================================================

st.header("5 · Weather Monitor")

st.caption(
    "Weather location: New Delhi, India. "
    "The historical weather charts also respond to the global year selector."
)

# ============================================================
# HISTORICAL WEATHER DATA
# ============================================================

@st.cache_data(ttl=3600, show_spinner=False)
def get_weather_history(start_date, end_date):

    url = (
        f"{OPEN_METEO_API}/archive"
        f"?latitude={INDIA_LAT}"
        f"&longitude={INDIA_LON}"
        f"&start_date={start_date}"
        f"&end_date={end_date}"
        "&daily=temperature_2m_max,temperature_2m_min,"
        "relative_humidity_2m_mean,wind_speed_10m_max,"
        "precipitation_sum"
        "&timezone=Asia%2FKolkata"
    )

    try:
        response = requests.get(url, timeout=60)
        response.raise_for_status()

        data = response.json()

        daily = data.get("daily", {})

        if not daily or "time" not in daily:
            return pd.DataFrame()

        df = pd.DataFrame({
            "date": pd.to_datetime(daily["time"]),
            "Maximum Temperature": daily.get(
                "temperature_2m_max", []
            ),
            "Minimum Temperature": daily.get(
                "temperature_2m_min", []
            ),
            "Humidity": daily.get(
                "relative_humidity_2m_mean", []
            ),
            "Wind Speed": daily.get(
                "wind_speed_10m_max", []
            ),
            "Precipitation": daily.get(
                "precipitation_sum", []
            )
        })

        return df

    except Exception:
        return pd.DataFrame()


# Open-Meteo archive starts in 1940 for many variables.
weather_start_year = max(start_year, 1940)

weather_start_date = f"{weather_start_year}-01-01"

weather_end_date = (
    f"{end_year}-12-31"
    if end_year < CURRENT_YEAR
    else date.today().isoformat()
)

weather_data = get_weather_history(
    weather_start_date,
    weather_end_date
)

if not weather_data.empty:

    selected_weather = filter_years(
        weather_data,
        start_year,
        end_year
    )

    st.subheader(
        f"Historical Weather Trends · {start_year}–{end_year}"
    )

    weather_col1, weather_col2 = st.columns(2)

    with weather_col1:
        temp = selected_weather.copy()

        temp["Average Temperature"] = (
            temp["Maximum Temperature"] +
            temp["Minimum Temperature"]
        ) / 2

        show_chart(
            temp,
            "Average Temperature",
            "°C",
            "Source: Open-Meteo historical archive",
            value_col="Average Temperature"
        )

    with weather_col2:
        show_chart(
            selected_weather,
            "Average Relative Humidity",
            "%",
            "Source: Open-Meteo historical archive",
            value_col="Humidity"
        )

    weather_col3, weather_col4 = st.columns(2)

    with weather_col3:
        show_chart(
            selected_weather,
            "Maximum Wind Speed",
            "km/h",
            "Source: Open-Meteo historical archive",
            value_col="Wind Speed"
        )

    with weather_col4:
        show_chart(
            selected_weather,
            "Daily Precipitation",
            "mm",
            "Source: Open-Meteo historical archive",
            value_col="Precipitation"
        )

else:
    st.warning(
        "Historical weather data could not be retrieved "
        "for the selected period."
    )

# ============================================================
# SECTION 6 – DATA SOURCES AND METHODOLOGY
# ============================================================

st.header("6 · Sources and Methodology")

source_table = pd.DataFrame([
    {
        "Indicator": "GDP Growth",
        "Source": "World Bank",
        "Frequency": "Annual",
        "Unit": "% YoY",
        "Link": WORLD_BANK_URL
    },
    {
        "Indicator": "Inflation",
        "Source": "World Bank",
        "Frequency": "Annual",
        "Unit": "% YoY",
        "Link": WORLD_BANK_URL
    },
    {
        "Indicator": "Manufacturing Growth",
        "Source": "World Bank",
        "Frequency": "Annual",
        "Unit": "% YoY",
        "Link": WORLD_BANK_URL
    },
    {
        "Indicator": "Public Finances",
        "Source": "World Bank",
        "Frequency": "Annual",
        "Unit": "% GDP",
        "Link": WORLD_BANK_URL
    },
    {
        "Indicator": "Exchange Rates",
        "Source": "ECB reference rates via Frankfurter",
        "Frequency": "Daily",
        "Unit": "INR per foreign currency",
        "Link": FRANKFURTER_URL
    },
    {
        "Indicator": "Weather",
        "Source": "Open-Meteo",
        "Frequency": "Daily",
        "Unit": "°C, %, km/h, mm",
        "Link": OPEN_METEO_URL
    }
])

st.dataframe(
    source_table,
    use_container_width=True,
    hide_index=True
)

with st.expander("Exchange-rate methodology"):
    st.markdown("""
    **Quotation convention:** INR per 1 unit of foreign currency.

    Historical ECB reference rates are expressed relative to EUR.

    The cross-rates are calculated as:

    - **INR per EUR:** EUR-to-INR reference rate
    - **INR per USD:** EUR-to-INR ÷ EUR-to-USD
    - **INR per AED:** EUR-to-INR ÷ EUR-to-AED
    - **INR per KWD:** EUR-to-INR ÷ EUR-to-KWD

    These are reference/cross rates and may differ from commercial bank,
    card, cash exchange or market transaction rates.

    Historical ECB-based data begins in 1999. Therefore, selections
    before 1999 will not display exchange-rate observations.
    """)

with st.expander("Historical data limitations"):
    st.markdown("""
    - World Bank macroeconomic indicators are annual and may not yet
      contain a 2026 observation.
    - Annual GDP and inflation series may show 2025 as the latest
      observation even when the dashboard is accessed in 2026.
    - Historical FX reference data begins in 1999.
    - Daily weather archive data availability depends on the variable.
    - The latest observation date is shown separately from the dashboard
      refresh date.
    - No future or fabricated data points are added.
    """)

# ============================================================
# REFRESH TIMESTAMP
# ============================================================

refresh_time = datetime.now(
    ZoneInfo("Asia/Kolkata")
).strftime("%d %B %Y, %H:%M IST")

st.markdown("---")
st.caption(
    f"Dashboard refreshed during this session: {refresh_time}"
)
