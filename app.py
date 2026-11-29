import streamlit as st
import requests
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import date, datetime
from dateutil.relativedelta import relativedelta

# ============================================================
# INDIA ECONOMIC & FINANCIAL DASHBOARD
# ============================================================

st.set_page_config(
    page_title="India Economic & Financial Dashboard",
    page_icon="🇮🇳",
    layout="wide"
)

st.title("🇮🇳 India · Economic & Financial Dashboard")
st.caption(
    "Historical monitoring of India's growth, inflation, monetary policy, "
    "financial markets, exchange rates, external sector and weather."
)

# ----------------------- CONFIG -------------------------------

CURRENT_YEAR = date.today().year
MIN_YEAR = 2000
MAX_YEAR = CURRENT_YEAR

WB_API = "https://api.worldbank.org/v2/country/IND/indicator/"
FX_API = "https://api.frankfurter.dev/v1/"
WEATHER_API = "https://archive-api.open-meteo.com/v1/archive"

# AED peg: AED per USD
AED_PER_USD = 3.6725

# Approximate USD/KWD peg reference.
# This is used transparently for cross-rate calculations only.
KWD_PER_USD_APPROX = 0.3066

# ----------------------- SIDEBAR -----------------------------

st.sidebar.title("Dashboard Controls")

start_year = st.sidebar.selectbox(
    "Start year",
    list(range(MIN_YEAR, MAX_YEAR + 1)),
    index=list(range(MIN_YEAR, MAX_YEAR + 1)).index(2022)
    if 2022 <= MAX_YEAR else 0
)

end_year = st.sidebar.selectbox(
    "End year",
    list(range(MIN_YEAR, MAX_YEAR + 1)),
    index=list(range(MIN_YEAR, MAX_YEAR + 1)).index(MAX_YEAR)
)

if start_year > end_year:
    st.sidebar.error("Start year cannot be later than end year.")
    st.stop()

start_date = f"{start_year}-01-01"
end_date = f"{end_year}-12-31"

st.sidebar.markdown("---")
st.sidebar.write(f"**Selected period:** {start_year}–{end_year}")

if st.sidebar.button("🔄 Refresh data"):
    st.cache_data.clear()
    st.rerun()

# ----------------------- HELPERS -----------------------------

def safe_request(url, params=None, timeout=30):
    try:
        r = requests.get(
            url,
            params=params,
            timeout=timeout,
            headers={"User-Agent": "IndiaEconomicDashboard/1.0"}
        )
        r.raise_for_status()
        return r
    except Exception:
        return None


@st.cache_data(ttl=3600)
def get_world_bank_series(indicator, indicator_name):
    """Retrieve World Bank annual series for India."""

    url = f"{WB_API}{indicator}"
    params = {
        "format": "json",
        "per_page": 1000,
        "date": "1960:2030"
    }

    r = safe_request(url, params)

    if r is None:
        return pd.DataFrame()

    try:
        payload = r.json()

        if len(payload) < 2 or payload[1] is None:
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
            df = df.sort_values("Year")

        return df

    except Exception:
        return pd.DataFrame()


def filter_years(df, start, end):
    if df.empty:
        return df

    return df[
        (df["Year"] >= start) &
        (df["Year"] <= end)
    ].copy()


def show_line_chart(
    df,
    title,
    y_title,
    x_column="Year",
    y_column="Value"
):
    if df.empty:
        st.warning(f"No observations are available for {title} in this period.")
        return

    chart = px.line(
        df,
        x=x_column,
        y=y_column,
        title=title,
        markers=False
    )

    chart.update_layout(
        height=400,
        margin=dict(l=10, r=10, t=45, b=30),
        xaxis_title="Year",
        yaxis_title=y_title,
        hovermode="x unified",
        template="plotly_white"
    )

    chart.update_traces(
        line=dict(width=2.5),
        connectgaps=False
    )

    st.plotly_chart(chart, use_container_width=True)


def latest_observation(df):
    if df.empty:
        return None

    return df.sort_values("Year").iloc[-1]


def show_latest_value(df, value_format=".2f"):
    if df.empty:
        st.caption("Latest observation: unavailable")
        return

    latest = latest_observation(df)

    st.markdown(
        f"**Latest observation: "
        f"{latest['Value']:{value_format}} · {int(latest['Year'])}**"
    )


def wb_chart(indicator, title, units, source="World Bank · Annual"):
    df = get_world_bank_series(indicator, title)
    df = filter_years(df, start_year, end_year)

    show_line_chart(
        df,
        title,
        units
    )

    show_latest_value(df)

    st.caption(f"Source: {source}")
    return df


def metric_card(label, value, help_text=None):
    st.metric(label, value, help=help_text)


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

col3, col4 = st.columns(2)

with col3:
    manufacturing_df = wb_chart(
        "NV.IND.MANF.KD.ZG",
        "Manufacturing Value-Added Growth",
        "% YoY"
    )

with col4:
    industrial_df = wb_chart(
        "NV.IND.TOTL.KD.ZG",
        "Industry Value-Added Growth",
        "% YoY"
    )

# Latest observations table
st.subheader("Latest Growth & Inflation Observations")

latest_table = []

for name, df in [
    ("GDP Growth", gdp_df),
    ("Inflation", inflation_df),
    ("Manufacturing Growth", manufacturing_df),
    ("Industry Growth", industrial_df)
]:
    if not df.empty:
        last = df.sort_values("Year").iloc[-1]

        latest_table.append({
            "Indicator": name,
            "Latest Value": round(last["Value"], 2),
            "Observation Year": int(last["Year"])
        })

if latest_table:
    st.dataframe(
        pd.DataFrame(latest_table),
        use_container_width=True,
        hide_index=True
    )
else:
    st.info("No growth or inflation data returned for the selected period.")

# ============================================================
# 2 · INTEREST RATES AND PUBLIC FINANCES
# ============================================================

st.header("2 · Interest Rates and Public Finances")
st.divider()

st.subheader("Interest Rate Environment")

# World Bank real interest rate series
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

st.subheader("RBI Monetary Policy Rates")

st.info(
    "Historical Repo Rate, Bank Rate, Standing Deposit Facility (SDF), "
    "Marginal Standing Facility (MSF), CRR and SLR are not automatically "
    "populated here unless a verified downloadable historical RBI series "
    "is available. Current policy-rate values should be checked against "
    "the RBI's official publication before displaying them."
)

st.markdown(
    "[Reserve Bank of India – Official Website](https://www.rbi.org.in/)"
)

st.markdown(
    "[RBI Database on Indian Economy (DBIE)](https://data.rbi.org.in/)"
)

col1, col2 = st.columns(2)

with col1:
    debt_df = wb_chart(
        "GC.DOD.TOTL.GD.ZS",
        "Central Government / General Government Debt",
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
    if not exports_df.empty and not imports_df.empty:
        trade = pd.merge(
            exports_df[["Year", "Value"]],
            imports_df[["Year", "Value"]],
            on="Year",
            suffixes=("_Exports", "_Imports")
        )

        trade["Value"] = (
            trade["Value_Exports"] -
            trade["Value_Imports"]
        )

        trade["Indicator"] = "Exports minus Imports"

        trade = filter_years(trade, start_year, end_year)

        show_line_chart(
            trade,
            "Exports Minus Imports",
            "US$"
        )

        show_latest_value(trade)

        st.caption(
            "Source: World Bank · Calculated as exports less imports"
        )
    else:
        st.warning("Trade balance data unavailable for the selected period.")

# ============================================================
# 4 · EXCHANGE RATES AND CURRENCY MONITOR
# ============================================================

st.header("4 · Exchange Rates and Currency Monitor")
st.divider()

st.info(
    "Quotation convention: INR per 1 unit of foreign currency. "
    "For example, INR per USD is the number of Indian rupees required "
    "to purchase one US dollar."
)

st.caption(
    "Historical reference exchange rates are retrieved from Frankfurter, "
    "which distributes central-bank reference-rate data. "
    "USD, EUR, AED and KWD are displayed using direct rates or "
    "transparent cross-rate calculations."
)

@st.cache_data(ttl=3600)
def get_fx_history(start, end):
    """
    Retrieve historical EUR-based FX data.

    INR/USD is calculated from EUR/INR and EUR/USD.
    AED and KWD are calculated using transparent USD cross-rate assumptions.
    """

    url = f"{FX_API}{start}..{end}"

    params = {
        "from": "EUR",
        "to": "INR,USD"
    }

    r = safe_request(url, params)

    if r is None:
        return pd.DataFrame()

    try:
        data = r.json()
        rates = data.get("rates", {})

        rows = []

        for dt, values in rates.items():

            eur_inr = values.get("INR")
            eur_usd = values.get("USD")

            if not eur_inr or not eur_usd:
                continue

            # INR per USD
            inr_usd = eur_inr / eur_usd

            # INR per EUR
            inr_eur = eur_inr

            # Cross-rate using AED/USD peg
            inr_aed = inr_usd / AED_PER_USD

            # Cross-rate using approximate KWD/USD peg
            inr_kwd = inr_usd / KWD_PER_USD_APPROX

            rows.append({
                "Date": pd.to_datetime(dt),
                "INR per USD": inr_usd,
                "INR per EUR": inr_eur,
                "INR per AED": inr_aed,
                "INR per KWD": inr_kwd
            })

        df = pd.DataFrame(rows)

        if not df.empty:
            df = df.sort_values("Date")

        return df

    except Exception:
        return pd.DataFrame()


fx_df = get_fx_history(start_date, end_date)

if not fx_df.empty:

    # Filter again by selected years
    fx_df = fx_df[
        (fx_df["Date"].dt.year >= start_year) &
        (fx_df["Date"].dt.year <= end_year)
    ].copy()

    # Latest FX metrics
    if not fx_df.empty:

        latest_fx = fx_df.iloc[-1]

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
            f"Latest FX observation available: "
            f"{latest_fx['Date'].strftime('%d %b %Y')}"
        )

        # FX charts
        col1, col2 = st.columns(2)

        with col1:
            show_line_chart(
                fx_df,
                "INR per USD",
                "Indian Rupees per US Dollar",
                x_column="Date",
                y_column="INR per USD"
            )

        with col2:
            show_line_chart(
                fx_df,
                "INR per EUR",
                "Indian Rupees per Euro",
                x_column="Date",
                y_column="INR per EUR"
            )

        col3, col4 = st.columns(2)

        with col3:
            show_line_chart(
                fx_df,
                "INR per AED",
                "Indian Rupees per UAE Dirham",
                x_column="Date",
                y_column="INR per AED"
            )

        with col4:
            show_line_chart(
                fx_df,
                "INR per KWD",
                "Indian Rupees per Kuwaiti Dinar",
                x_column="Date",
                y_column="INR per KWD"
            )

        st.caption(
            "AED cross-rate: INR/USD divided by 3.6725 AED per USD. "
            "KWD cross-rate: INR/USD divided by an approximate 0.3066 KWD per USD. "
            "The KWD value is a cross-rate estimate and is not presented as "
            "a direct RBI-published INR/KWD quote."
        )

    else:
        st.warning(
            "No FX observations were available within the selected period."
        )

else:
    st.warning(
        "Historical FX data could not be retrieved. "
        "Try refreshing the dashboard."
    )

# ============================================================
# 5 · WEATHER MONITOR
# ============================================================

st.header("5 · Weather Monitor")
st.divider()

st.caption(
    "Weather location: New Delhi, India. "
    "Historical daily observations are aggregated into monthly averages "
    "for the selected period."
)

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

    r = safe_request(WEATHER_API, params)

    if r is None:
        return pd.DataFrame()

    try:
        data = r.json()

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

        # Monthly aggregation for readable trends
        df["Month"] = df["Date"].dt.to_period("M").dt.to_timestamp()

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


weather_df = get_weather_history(start_date, end_date)

if not weather_df.empty:

    col1, col2 = st.columns(2)

    with col1:
        show_line_chart(
            weather_df,
            "Average Temperature",
            "°C",
            x_column="Month",
            y_column="Temperature"
        )

    with col2:
        show_line_chart(
            weather_df,
            "Average Relative Humidity",
            "%",
            x_column="Month",
            y_column="Humidity"
        )

    col3, col4 = st.columns(2)

    with col3:
        show_line_chart(
            weather_df,
            "Average Wind Speed",
            "km/h",
            x_column="Month",
            y_column="Wind"
        )

    with col4:
        show_line_chart(
            weather_df,
            "Monthly Precipitation",
            "mm",
            x_column="Month",
            y_column="Precipitation"
        )

    st.caption(
        "Source: Open-Meteo Historical Weather API. "
        "Monthly values are calculated from daily observations."
    )

else:
    st.warning(
        "Historical weather data could not be retrieved for the selected period."
    )

# ============================================================
# 6 · SOURCES AND METHODOLOGY
# ============================================================

st.header("6 · Sources and Methodology")
st.divider()

sources = pd.DataFrame([
    {
        "Indicator Group": "GDP, inflation, manufacturing, debt, trade, reserves",
        "Source": "World Bank API",
        "URL": "https://api.worldbank.org/"
    },
    {
        "Indicator Group": "Exchange rates",
        "Source": "Frankfurter · Central-bank reference-rate data",
        "URL": "https://frankfurter.dev/"
    },
    {
        "Indicator Group": "Weather",
        "Source": "Open-Meteo Historical Weather API",
        "URL": "https://open-meteo.com/"
    },
    {
        "Indicator Group": "Monetary policy rates",
        "Source": "Reserve Bank of India",
        "URL": "https://www.rbi.org.in/"
    },
    {
        "Indicator Group": "Indian financial and macroeconomic statistics",
        "Source": "RBI Database on Indian Economy",
        "URL": "https://data.rbi.org.in/"
    }
])

st.dataframe(
    sources,
    use_container_width=True,
    hide_index=True
)

st.markdown("### Methodology Notes")

with st.expander("Exchange-rate methodology"):
    st.write(
        """
        **Quotation convention:** INR per 1 unit of foreign currency.

        **INR per USD:** calculated using EUR/INR divided by EUR/USD.

        **INR per EUR:** EUR/INR reference rate.

        **INR per AED:** INR/USD divided by the AED/USD peg of 3.6725.

        **INR per KWD:** INR/USD divided by the approximate KWD/USD rate
        of 0.3066. This is a cross-rate estimate and should not be
        interpreted as a direct RBI-published INR/KWD rate.
        """
    )

with st.expander("Data availability and latest observation"):
    st.write(
        """
        The latest observation date is specific to each series.

        Annual World Bank data may end in 2025 or an earlier year even when
        the dashboard's selected range includes 2026. The dashboard does not
        create or extrapolate annual observations to fill missing years.

        Daily exchange-rate and historical weather data can extend into 2026,
        depending on source publication availability.
        """
    )

with st.expander("Interest-rate limitations"):
    st.write(
        """
        Historical RBI Repo Rate, Bank Rate, SDF, MSF, CRR and SLR series
        should be integrated from verified RBI historical publications or
        DBIE downloadable datasets.

        This version deliberately avoids inventing historical policy-rate
        observations. The World Bank Real Interest Rate and Lending Rate
        series are shown separately and are not labeled as the RBI Repo Rate.
        """
    )

# ============================================================
# FOOTER
# ============================================================

st.divider()

st.caption(
    f"Dashboard refreshed in this session: "
    f"{datetime.now().strftime('%d %b %Y, %H:%M:%S')}"
)

st.caption(
    "This dashboard is for economic and financial monitoring and "
    "educational purposes. Data availability and source publication "
    "timing vary by indicator."
)
