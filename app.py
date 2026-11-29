import streamlit as st
import requests
import pandas as pd
import plotly.express as px
from datetime import date, datetime
import io

# ==========================================================
# INDIA ECONOMIC & FINANCIAL DASHBOARD
# Rebuilt source architecture: FRED + IMF/WB reference data
# ==========================================================

st.set_page_config(
    page_title="India Economic & Financial Dashboard",
    page_icon="🇮🇳",
    layout="wide"
)

st.title("🇮🇳 India | Economic & Financial Dashboard")
st.caption(
    "Macroeconomic indicators, financial markets, exchange rates, "
    "external sector and weather monitoring."
)

TODAY = date.today()
CURRENT_YEAR = TODAY.year

# ----------------------------------------------------------
# SOURCES / CONFIGURATION
# ----------------------------------------------------------

FRED_CSV_URL = "https://fred.stlouisfed.org/graph/fredgraph.csv"

WORLD_BANK_API = "https://api.worldbank.org/v2/country/IND/indicator/"

FRANKFURTER_API = "https://api.frankfurter.dev/v1/"

WEATHER_ARCHIVE_API = "https://archive-api.open-meteo.com/v1/archive"
WEATHER_FORECAST_API = "https://api.open-meteo.com/v1/forecast"

IMD_API = "https://api.imd.gov.in/api/v1/"

AED_PER_USD = 3.6725
KWD_PER_USD = 0.3066

# ----------------------------------------------------------
# SIDEBAR
# ----------------------------------------------------------

st.sidebar.title("Dashboard Controls")

start_year = st.sidebar.selectbox(
    "Start year",
    options=list(range(1947, CURRENT_YEAR + 1)),
    index=list(range(1947, CURRENT_YEAR + 1)).index(2022)
    if 2022 <= CURRENT_YEAR else 0
)

end_year = st.sidebar.selectbox(
    "End year",
    options=list(range(1947, CURRENT_YEAR + 1)),
    index=list(range(1947, CURRENT_YEAR + 1)).index(CURRENT_YEAR)
)

if start_year > end_year:
    st.sidebar.error("Start year cannot be greater than end year.")
    st.stop()

start_date = f"{start_year}-01-01"
end_date = f"{end_year}-12-31"

st.sidebar.markdown("---")
st.sidebar.write(f"**Selected period:** {start_year}–{end_year}")

if st.sidebar.button("🔄 Refresh data"):
    st.cache_data.clear()
    st.rerun()

# ----------------------------------------------------------
# HELPERS
# ----------------------------------------------------------

def safe_get(url, params=None, timeout=30):
    try:
        response = requests.get(
            url,
            params=params,
            timeout=timeout,
            headers={
                "User-Agent": "IndiaEconomicFinancialDashboard/1.0"
            }
        )
        response.raise_for_status()
        return response
    except Exception:
        return None


def filter_period(df, start, end, date_col="Date"):
    if df is None or df.empty:
        return pd.DataFrame()

    df = df.copy()
    df[date_col] = pd.to_datetime(df[date_col], errors="coerce")
    df = df.dropna(subset=[date_col])

    df = df[
        (df[date_col].dt.year >= start) &
        (df[date_col].dt.year <= end)
    ]

    return df.sort_values(date_col)


def latest_row(df, date_col="Date"):
    if df is None or df.empty:
        return None

    return df.sort_values(date_col).iloc[-1]


def show_chart(
    df,
    title,
    y_title,
    source,
    frequency,
    date_col="Date",
    value_col="Value"
):
    st.subheader(title)

    if df is None or df.empty:
        st.warning(
            f"No observations returned for {title} "
            f"within {start_year}–{end_year}."
        )
        st.caption(f"Source: {source} | Frequency: {frequency}")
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
        markers=False
    )

    fig.update_layout(
        height=380,
        template="plotly_white",
        margin=dict(l=10, r=10, t=25, b=20),
        xaxis_title="Date",
        yaxis_title=y_title,
        hovermode="x unified"
    )

    fig.update_xaxes(
        type="date",
        tickformat="%Y",
        dtick="M12"
    )

    fig.update_traces(
        line=dict(width=2.3),
        connectgaps=False
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    last = latest_row(df, date_col)

    st.markdown(
        f"**Latest observation: {last[value_col]:,.2f} "
        f"· {last[date_col].strftime('%b %Y')}**"
    )

    st.caption(
        f"Source: {source} | Frequency: {frequency} | "
        f"Observations shown: {len(df)}"
    )


# ----------------------------------------------------------
# WORLD BANK SERIES
# ----------------------------------------------------------

@st.cache_data(ttl=3600)
def get_world_bank_series(indicator):
    url = f"{WORLD_BANK_API}{indicator}"

    params = {
        "format": "json",
        "per_page": 2000,
        "date": "1947:2030"
    }

    response = safe_get(url, params)

    if response is None:
        return pd.DataFrame()

    try:
        payload = response.json()

        if len(payload) < 2 or payload[1] is None:
            return pd.DataFrame()

        rows = []

        for item in payload[1]:
            if item.get("value") is not None:
                rows.append({
                    "Date": pd.to_datetime(
                        f"{item['date']}-01-01"
                    ),
                    "Value": float(item["value"]),
                    "Year": int(item["date"])
                })

        df = pd.DataFrame(rows)

        if not df.empty:
            df = df.sort_values("Date")

        return df

    except Exception:
        return pd.DataFrame()


# ----------------------------------------------------------
# FRED CSV SERIES
# ----------------------------------------------------------

@st.cache_data(ttl=3600)
def get_fred_series(series_id):
    """
    Retrieve FRED data from its public graph CSV endpoint.

    This endpoint is used instead of requiring a FRED API key.
    """

    params = {
        "id": series_id
    }

    response = safe_get(FRED_CSV_URL, params)

    if response is None:
        return pd.DataFrame()

    try:
        df = pd.read_csv(io.StringIO(response.text))

        if df.empty or len(df.columns) < 2:
            return pd.DataFrame()

        date_col = df.columns[0]
        value_col = df.columns[1]

        df = df.rename(
            columns={
                date_col: "Date",
                value_col: "Value"
            }
        )

        df["Date"] = pd.to_datetime(
            df["Date"],
            errors="coerce"
        )

        df["Value"] = pd.to_numeric(
            df["Value"],
            errors="coerce"
        )

        df = df.dropna(subset=["Date", "Value"])

        return df.sort_values("Date")

    except Exception:
        return pd.DataFrame()


# ----------------------------------------------------------
# WORLD BANK INDICATOR CHART
# ----------------------------------------------------------

def wb_indicator(
    indicator,
    title,
    unit,
    source="World Bank",
    frequency="Annual"
):
    df = get_world_bank_series(indicator)

    df = filter_period(
        df,
        start_year,
        end_year
    )

    show_chart(
        df,
        title,
        unit,
        source,
        frequency
    )

    return df


# ----------------------------------------------------------
# FRED INDICATOR CHART
# ----------------------------------------------------------

def fred_indicator(
    series_id,
    title,
    unit,
    frequency="Monthly",
    source="FRED"
):
    df = get_fred_series(series_id)

    df = filter_period(
        df,
        start_year,
        end_year
    )

    show_chart(
        df,
        title,
        unit,
        source,
        frequency
    )

    return df


# ==========================================================
# 1. GROWTH AND INFLATION
# ==========================================================

st.header("1 · Growth and Inflation")
st.divider()

col1, col2 = st.columns(2)

with col1:
    gdp_growth_df = wb_indicator(
        "NY.GDP.MKTP.KD.ZG",
        "Real GDP Growth",
        "% YoY"
    )

with col2:
    inflation_df = wb_indicator(
        "FP.CPI.TOTL.ZG",
        "Consumer Price Inflation",
        "% YoY"
    )

col1, col2 = st.columns(2)

with col1:
    manufacturing_df = wb_indicator(
        "NV.IND.MANF.KD.ZG",
        "Manufacturing Value-Added Growth",
        "% YoY"
    )

with col2:
    industry_df = wb_indicator(
        "NV.IND.TOTL.KD.ZG",
        "Industry Value-Added Growth",
        "% YoY"
    )


# ==========================================================
# 2. INTEREST RATES AND PUBLIC FINANCES
# ==========================================================

st.header("2 · Interest Rates and Public Finances")
st.divider()

col1, col2 = st.columns(2)

with col1:
    real_rate_df = wb_indicator(
        "FR.INR.RINR",
        "Real Interest Rate",
        "%"
    )

with col2:
    lending_rate_df = wb_indicator(
        "FR.INR.LEND",
        "Lending Interest Rate",
        "%"
    )

st.subheader("India 10-Year Government Bond Yield")

# OECD/FRED monthly India 10-year yield series
# Series: IRLTLT01INM156N

yield_df = fred_indicator(
    "IRLTLT01INM156N",
    "India 10-Year Government Bond Yield",
    "%",
    frequency="Monthly",
    source="OECD data via FRED"
)

st.subheader("Government Debt and Fiscal Balance")

col1, col2 = st.columns(2)

with col1:
    debt_df = wb_indicator(
        "GC.DOD.TOTL.GD.ZS",
        "Government Debt",
        "% of GDP"
    )

with col2:
    fiscal_df = wb_indicator(
        "GC.NLD.TOTL.GD.ZS",
        "Government Net Lending / Borrowing",
        "% of GDP"
    )


# ==========================================================
# 3. EXTERNAL SECTOR
# ==========================================================

st.header("3 · External Sector")
st.divider()

col1, col2 = st.columns(2)

with col1:
    exports_df = wb_indicator(
        "NE.EXP.GNFS.CD",
        "Exports of Goods and Services",
        "US$"
    )

with col2:
    imports_df = wb_indicator(
        "NE.IMP.GNFS.CD",
        "Imports of Goods and Services",
        "US$"
    )

col1, col2 = st.columns(2)

with col1:
    reserves_df = wb_indicator(
        "FI.RES.TOTL.CD",
        "Foreign Exchange Reserves",
        "US$"
    )

with col2:
    st.subheader("Trade Balance")

    if (
        not exports_df.empty
        and not imports_df.empty
    ):
        trade = pd.merge(
            exports_df[["Date", "Value"]],
            imports_df[["Date", "Value"]],
            on="Date",
            suffixes=("_Exports", "_Imports")
        )

        trade["Value"] = (
            trade["Value_Exports"]
            - trade["Value_Imports"]
        )

        trade["Date"] = pd.to_datetime(trade["Date"])

        show_chart(
            trade,
            "Exports Minus Imports",
            "US$",
            "Calculated using World Bank exports and imports",
            "Annual"
        )

    else:
        st.warning(
            "Exports and imports series were not both available "
            "for the selected period."
        )


# ==========================================================
# 4. EXCHANGE RATES
# ==========================================================

st.header("4 · Exchange Rates and Currency Monitor")
st.divider()

st.info(
    "Quotation convention: INR per 1 unit of foreign currency. "
    "INR per USD means the rupees required to purchase one US dollar."
)

st.caption(
    "The USD/INR reference rate is obtained from FRED. "
    "EUR, AED and KWD rates are calculated using transparent "
    "cross-rate methodology."
)

# FRED daily INR per USD
@st.cache_data(ttl=3600)
def get_usd_inr_history():
    df = get_fred_series("DEXINUS")

    if df.empty:
        return df

    df = df.rename(
        columns={"Value": "INR per USD"}
    )

    return df


# EUR/USD reference rate
@st.cache_data(ttl=3600)
def get_eur_usd_history(start, end):
    url = f"{FRANKFURTER_API}{start}..{end}"

    params = {
        "from": "EUR",
        "to": "USD"
    }

    response = safe_get(url, params)

    if response is None:
        return pd.DataFrame()

    try:
        payload = response.json()

        rows = []

        for dt, rates in payload.get("rates", {}).items():
            if rates.get("USD") is not None:
                rows.append({
                    "Date": pd.to_datetime(dt),
                    "EUR per USD": float(rates["USD"])
                })

        return pd.DataFrame(rows).sort_values("Date")

    except Exception:
        return pd.DataFrame()


usd_inr_df = get_usd_inr_history()

usd_inr_df = filter_period(
    usd_inr_df,
    start_year,
    end_year
)

if not usd_inr_df.empty:

    # USD-INR
    usd_inr_df = usd_inr_df.rename(
        columns={"Value": "INR per USD"}
    )

    # Obtain EUR/USD for selected period
    eur_usd_df = get_eur_usd_history(
        start_date,
        end_date
    )

    if not eur_usd_df.empty:

        # Merge daily INR/USD with EUR/USD
        fx = pd.merge(
            usd_inr_df[["Date", "INR per USD"]],
            eur_usd_df,
            on="Date",
            how="inner"
        )

        # EUR rate
        fx["INR per EUR"] = (
            fx["INR per USD"]
            * fx["EUR per USD"]
        )

        # AED cross rate
        fx["INR per AED"] = (
            fx["INR per USD"]
            / AED_PER_USD
        )

        # KWD cross rate
        fx["INR per KWD"] = (
            fx["INR per USD"]
            / KWD_PER_USD
        )

    else:
        # Keep USD and peg-derived rates if EUR series unavailable
        fx = usd_inr_df.copy()

        fx["INR per AED"] = (
            fx["INR per USD"]
            / AED_PER_USD
        )

        fx["INR per KWD"] = (
            fx["INR per USD"]
            / KWD_PER_USD
        )

        fx["INR per EUR"] = pd.NA

    if not fx.empty:

        latest_fx = fx.sort_values("Date").iloc[-1]

        c1, c2, c3, c4 = st.columns(4)

        c1.metric(
            "INR per USD",
            f"₹{latest_fx['INR per USD']:,.4f}"
        )

        c2.metric(
            "INR per EUR",
            (
                f"₹{latest_fx['INR per EUR']:,.4f}"
                if pd.notna(latest_fx.get("INR per EUR"))
                else "Unavailable"
            )
        )

        c3.metric(
            "INR per AED",
            f"₹{latest_fx['INR per AED']:,.4f}"
        )

        c4.metric(
            "INR per KWD",
            f"₹{latest_fx['INR per KWD']:,.4f}"
        )

        st.caption(
            "Latest FX observation: "
            f"{latest_fx['Date'].strftime('%d %b %Y')}"
        )

        col1, col2 = st.columns(2)

        with col1:
            show_chart(
                fx,
                "INR per USD",
                "Indian Rupees per US Dollar",
                "FRED",
                "Daily"
            )

        with col2:
            if "INR per EUR" in fx.columns:
                eur_data = fx.dropna(
                    subset=["INR per EUR"]
                ).copy()

                show_chart(
                    eur_data,
                    "INR per EUR",
                    "Indian Rupees per Euro",
                    "FRED USD/INR + Frankfurter EUR/USD",
                    "Daily"
                )

        col1, col2 = st.columns(2)

        with col1:
            show_chart(
                fx,
                "INR per AED",
                "Indian Rupees per UAE Dirham",
                "Calculated using AED/USD peg",
                "Daily"
            )

        with col2:
            show_chart(
                fx,
                "INR per KWD",
                "Indian Rupees per Kuwaiti Dinar",
                "Calculated using approximate KWD/USD reference",
                "Daily"
            )

        with st.expander("Exchange-rate methodology"):
            st.write(
                """
                **INR per USD:** FRED USD/INR series.

                **INR per EUR:** USD/INR × EUR/USD.

                **INR per AED:** USD/INR ÷ 3.6725.

                **INR per KWD:** USD/INR ÷ approximately 0.3066.

                AED and KWD are calculated cross rates, not direct RBI quotes.
                KWD/USD is an approximate reference and can introduce
                small differences from actual market rates.
                """
            )

else:
    st.warning(
        "FRED USD/INR data could not be retrieved for the selected period."
    )


# ==========================================================
# 5. WEATHER
# ==========================================================

st.header("5 · Weather Monitor")
st.divider()

st.caption(
    "Location: New Delhi, India. Weather is independent of the "
    "economic indicators and has its own observation availability."
)

# Use a separate weather period to prevent very long macro ranges
# from causing unnecessary weather API failures.

weather_start_year = max(start_year, 1947)
weather_end_year = min(end_year, CURRENT_YEAR)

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

    response = safe_get(
        WEATHER_ARCHIVE_API,
        params
    )

    if response is None:
        return pd.DataFrame()

    try:
        data = response.json()
        daily = data.get("daily", {})

        df = pd.DataFrame({
            "Date": pd.to_datetime(daily.get("time", [])),
            "Temperature": daily.get("temperature_2m_mean", []),
            "Humidity": daily.get("relative_humidity_2m_mean", []),
            "Wind": daily.get("wind_speed_10m_mean", []),
            "Precipitation": daily.get("precipitation_sum", [])
        })

        if df.empty:
            return df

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
    end_date
)

if not weather_df.empty:

    col1, col2 = st.columns(2)

    with col1:
        show_chart(
            weather_df,
            "Monthly Average Temperature",
            "°C",
            "Historical Weather Archive",
            "Monthly",
            date_col="Month",
            value_col="Temperature"
        )

    with col2:
        show_chart(
            weather_df,
            "Monthly Average Relative Humidity",
            "%",
            "Historical Weather Archive",
            "Monthly",
            date_col="Month",
            value_col="Humidity"
        )

    col1, col2 = st.columns(2)

    with col1:
        show_chart(
            weather_df,
            "Monthly Average Wind Speed",
            "km/h",
            "Historical Weather Archive",
            "Monthly",
            date_col="Month",
            value_col="Wind"
        )

    with col2:
        show_chart(
            weather_df,
            "Monthly Precipitation",
            "mm",
            "Historical Weather Archive",
            "Monthly",
            date_col="Month",
            value_col="Precipitation"
        )

else:
    st.warning(
        "Historical weather data is not available for this selected period. "
        "Try a shorter or more recent period."
    )

# ----------------------------------------------------------
# CURRENT / FORECAST WEATHER
# ----------------------------------------------------------

st.subheader("Current Weather and Forecast")

@st.cache_data(ttl=1800)
def get_current_forecast():

    params = {
        "latitude": 28.6139,
        "longitude": 77.2090,
        "current": (
            "temperature_2m,"
            "relative_humidity_2m,"
            "precipitation,"
            "wind_speed_10m"
        ),
        "daily": (
            "temperature_2m_max,"
            "temperature_2m_min,"
            "precipitation_sum"
        ),
        "forecast_days": 7,
        "timezone": "Asia/Kolkata"
    }

    response = safe_get(
        WEATHER_FORECAST_API,
        params
    )

    if response is None:
        return None

    try:
        return response.json()
    except Exception:
        return None


forecast = get_current_forecast()

if forecast:

    current = forecast.get("current", {})

    if current:

        c1, c2, c3, c4 = st.columns(4)

        c1.metric(
            "Temperature",
            f"{current.get('temperature_2m', 'N/A')} °C"
        )

        c2.metric(
            "Humidity",
            f"{current.get('relative_humidity_2m', 'N/A')}%"
        )

        c3.metric(
            "Wind",
            f"{current.get('wind_speed_10m', 'N/A')} km/h"
        )

        c4.metric(
            "Precipitation",
            f"{current.get('precipitation', 'N/A')} mm"
        )

    daily = forecast.get("daily", {})

    if daily and daily.get("time"):

        forecast_df = pd.DataFrame({
            "Date": pd.to_datetime(daily["time"]),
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

        st.dataframe(
            forecast_df,
            use_container_width=True,
            hide_index=True
        )

    st.caption(
        "Forecast source: Open-Meteo. "
        "Historical climate observations are sourced separately."
    )

else:
    st.warning("Current forecast could not be retrieved.")


# ==========================================================
# 6. LATEST OBSERVATIONS
# ==========================================================

st.header("6 · Latest Observations")
st.divider()

latest_rows = []

for name, df in [
    ("GDP Growth", gdp_growth_df),
    ("Inflation", inflation_df),
    ("Manufacturing Growth", manufacturing_df),
    ("Industry Growth", industry_df),
    ("10-Year Government Yield", yield_df),
    ("Government Debt", debt_df),
    ("Fiscal Balance", fiscal_df),
    ("Exports", exports_df),
    ("Imports", imports_df),
    ("Foreign Exchange Reserves", reserves_df)
]:

    if df is not None and not df.empty:

        latest = latest_row(df)

        latest_rows.append({
            "Indicator": name,
            "Latest Value": round(
                float(latest["Value"]), 4
            ),
            "Observation Date": latest["Date"].strftime(
                "%b %Y"
            )
        })


if latest_rows:

    latest_table = pd.DataFrame(latest_rows)

    st.dataframe(
        latest_table,
        use_container_width=True,
        hide_index=True
    )

else:
    st.info("No latest observations could be assembled.")


# ==========================================================
# 7. SOURCES
# ==========================================================

st.header("7 · Sources and Methodology")
st.divider()

sources = pd.DataFrame([
    {
        "Indicator": "GDP growth, inflation, manufacturing",
        "Source": "World Bank",
        "Frequency": "Annual",
        "Link": "https://api.worldbank.org/"
    },
    {
        "Indicator": "USD/INR",
        "Source": "FRED",
        "Frequency": "Daily",
        "Link": "https://fred.stlouisfed.org/"
    },
    {
        "Indicator": "10-Year Government Bond Yield",
        "Source": "OECD via FRED",
        "Frequency": "Monthly",
        "Link": "https://fred.stlouisfed.org/series/IRLTLT01INM156N"
    },
    {
        "Indicator": "EUR/USD reference rate",
        "Source": "Frankfurter",
        "Frequency": "Daily",
        "Link": "https://frankfurter.dev/"
    },
    {
        "Indicator": "AED cross-rate",
        "Source": "USD/INR + AED/USD peg",
        "Frequency": "Daily calculated",
        "Link": "https://www.centralbank.ae/"
    },
    {
        "Indicator": "KWD cross-rate",
        "Source": "USD/INR + approximate USD/KWD reference",
        "Frequency": "Daily calculated",
        "Link": "https://www.cbk.gov.kw/"
    },
    {
        "Indicator": "Historical Weather",
        "Source": "Historical Weather Archive",
        "Frequency": "Daily, aggregated monthly",
        "Link": "https://open-meteo.com/"
    },
    {
        "Indicator": "Current Weather / Forecast",
        "Source": "Forecast API",
        "Frequency": "Current and 7-day",
        "Link": "https://open-meteo.com/"
    },
    {
        "Indicator": "Official India macroeconomic statistics",
        "Source": "RBI DBIE / MoSPI",
        "Frequency": "Various",
        "Link": "https://data.rbi.org.in/"
    },
    {
        "Indicator": "Official India weather",
        "Source": "India Meteorological Department",
        "Frequency": "Current / Forecast",
        "Link": "https://mausam.imd.gov.in/"
    }
])

st.dataframe(
    sources,
    use_container_width=True,
    hide_index=True
)

# ----------------------------------------------------------
# METHODOLOGY NOTES
# ----------------------------------------------------------

with st.expander("Methodology and data limitations"):

    st.markdown(
        """
        ### Data frequency

        The dashboard contains annual, monthly and daily data.
        The frequency is stated below each chart.

        ### Latest observation

        The latest observation is calculated from the actual data returned
        by the source. It may differ by indicator because sources update
        at different frequencies.

        ### Exchange rates

        All exchange rates are shown as **INR per 1 foreign currency unit**.

        USD/INR is sourced from FRED.

        EUR, AED and KWD are cross-rate calculations.

        AED/USD uses the UAE dirham's USD peg.

        KWD/USD uses an approximate reference rate; it is not a direct
        RBI quotation.

        ### Missing data

        No data is fabricated, interpolated or extrapolated.

        If a source does not have observations for a selected range,
        the dashboard will display a warning.

        ### Data sources

        World Bank historical macroeconomic series are used for annual
        macroeconomic indicators.

        FRED is used for historical financial and exchange-rate series.

        OECD data distributed through FRED is used for the India
        10-year government yield series.

        RBI and MoSPI official portals are listed as official India
        reference sources. Indicators are not labeled as RBI/MoSPI data
        unless the underlying series has actually been retrieved from
        those sources.
        """
    )

# ----------------------------------------------------------
# FOOTER
# ----------------------------------------------------------

st.divider()

st.caption(
    f"Dashboard run time: {datetime.now().strftime('%d %b %Y %H:%M:%S')}"
)

st.caption(
    "For educational and economic-monitoring purposes. "
    "Latest observation dates vary by source and indicator."
)
