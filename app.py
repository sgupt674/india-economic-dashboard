import streamlit as st
import requests
import pandas as pd
import re
from datetime import datetime
from zoneinfo import ZoneInfo

# =========================================================
# PAGE CONFIG
# =========================================================

st.set_page_config(
    page_title="India Economic Dashboard",
    page_icon="🇮🇳",
    layout="wide"
)

st.title("🇮🇳 India Economic & Financial Dashboard")
st.markdown(
    "### Monitoring India's economy, financial markets, currencies and weather"
)

st.caption(
    "Primary-source dashboard using official Indian government, "
    "RBI, MoSPI and IMD sources."
)

IST = ZoneInfo("Asia/Kolkata")

# =========================================================
# OFFICIAL SOURCES
# =========================================================

RBI_HOME = "https://www.rbi.org.in/"
RBI_DBIE = "https://data.rbi.org.in/"
MOSPI_HOME = "https://www.mospi.gov.in/"
MOSPI_API = "https://api.mospi.gov.in/"
IMD_HOME = "https://mausam.imd.gov.in/"
IMD_API = "https://api.imd.gov.in/api/v1/"

# =========================================================
# DATA RETRIEVAL
# =========================================================

@st.cache_data(ttl=3600)
def get_rbi_homepage():

    response = requests.get(
        RBI_HOME,
        timeout=30,
        headers={
            "User-Agent": "Mozilla/5.0"
        }
    )

    response.raise_for_status()

    return response.text


@st.cache_data(ttl=1800)
def get_imd_city_forecast():

    # Official IMD 7-day city forecast API
    url = IMD_API + "cityforecast?id=42182"

    response = requests.get(
        url,
        timeout=30,
        headers={
            "User-Agent": "Mozilla/5.0"
        }
    )

    response.raise_for_status()

    return response.json()


@st.cache_data(ttl=1800)
def get_imd_current_weather():

    # Official IMD current weather endpoint
    url = IMD_API + "current_wx"

    response = requests.get(
        url,
        timeout=30,
        headers={
            "User-Agent": "Mozilla/5.0"
        }
    )

    response.raise_for_status()

    return response.json()


# =========================================================
# EXTRACT CURRENT RBI RATES
# =========================================================

def extract_rbi_value(text, pattern):

    match = re.search(
        pattern,
        text,
        flags=re.IGNORECASE
    )

    if match:
        return match.group(1).strip()

    return None


def get_rbi_current_rates():

    html = get_rbi_homepage()

    # Remove tags and normalize whitespace
    text = re.sub(
        r"<[^>]+>",
        " ",
        html
    )

    text = re.sub(
        r"\s+",
        " ",
        text
    )

    # RBI homepage labels are parsed from the official page.
    rate_patterns = {
        "Policy Repo Rate": (
            r"Policy Repo Rate\s*[:|]?\s*([\d.]+)\s*%"
        ),
        "Standing Deposit Facility": (
            r"Standing Deposit Facility Rate\s*[:|]?\s*([\d.]+)\s*%"
        ),
        "Marginal Standing Facility": (
            r"Marginal Standing Facility Rate\s*[:|]?\s*([\d.]+)\s*%"
        ),
        "Bank Rate": (
            r"Bank Rate\s*[:|]?\s*([\d.]+)\s*%"
        ),
        "Cash Reserve Ratio": (
            r"CRR\s*[:|]?\s*([\d.]+)\s*%"
        ),
        "Statutory Liquidity Ratio": (
            r"SLR\s*[:|]?\s*([\d.]+)\s*%"
        ),
        "INR per USD": (
            r"INR\s*/\s*1\s*USD\s*[:|]?\s*([\d.]+)"
        ),
        "INR per EUR": (
            r"INR\s*/\s*1\s*EUR\s*[:|]?\s*([\d.]+)"
        ),
        "INR per AED": (
            r"INR\s*/\s*1\s*AED\s*[:|]?\s*([\d.]+)"
        ),
    }

    results = {}

    for name, pattern in rate_patterns.items():

        results[name] = extract_rbi_value(
            text,
            pattern
        )

    # Try to identify the date associated with current rates
    date_match = re.search(
        r"As at\s+[^)]{0,100}",
        text,
        flags=re.IGNORECASE
    )

    if date_match:
        results["RBI observation date"] = date_match.group(0)
    else:
        results["RBI observation date"] = "Date not detected"

    return results


# =========================================================
# SIDEBAR
# =========================================================

st.sidebar.title("Dashboard Controls")

if st.sidebar.button(
    "🔄 Refresh official data",
    use_container_width=True
):

    get_rbi_homepage.clear()
    get_imd_city_forecast.clear()
    get_imd_current_weather.clear()

    st.rerun()

st.sidebar.markdown("---")

st.sidebar.markdown("### Dashboard Coverage")

st.sidebar.write("🇮🇳 India")
st.sidebar.write("🏦 RBI — monetary policy and FX")
st.sidebar.write("📊 MoSPI — statistics")
st.sidebar.write("🌦️ IMD — weather")
st.sidebar.write("💱 INR exchange rates")

st.sidebar.caption(
    "Only official-source data are intended for this dashboard."
)

# =========================================================
# LAST REFRESH
# =========================================================

last_refresh = datetime.now(
    IST
).strftime(
    "%d %B %Y | %I:%M:%S %p IST"
)

# =========================================================
# SECTION A — RBI POLICY AND FINANCIAL INDICATORS
# =========================================================

st.header("A. Monetary Policy & Financial Conditions")

st.caption(
    "Source: Reserve Bank of India | Current rates retrieved from RBI website"
)

try:

    rbi_data = get_rbi_current_rates()

    policy_columns = st.columns(3)

    policy_metrics = [
        "Policy Repo Rate",
        "Standing Deposit Facility",
        "Marginal Standing Facility",
        "Bank Rate",
        "Cash Reserve Ratio",
        "Statutory Liquidity Ratio",
    ]

    for i, metric in enumerate(policy_metrics):

        with policy_columns[i % 3]:

            value = rbi_data.get(metric)

            if value:

                st.metric(
                    metric,
                    f"{value}%"
                )

            else:

                st.metric(
                    metric,
                    "Not detected"
                )

    st.caption(
        "Source: Reserve Bank of India — official homepage"
    )

    st.markdown(
        "[Open RBI website](https://www.rbi.org.in/)"
    )

except Exception as e:

    st.error(
        "RBI data retrieval failed. "
        "Please use the official RBI link below to verify the data."
    )

    st.exception(e)

    rbi_data = {}


# =========================================================
# SECTION B — CURRENCY MONITOR
# =========================================================

st.header("B. Indian Rupee Currency Monitor")

st.info(
    "**Quotation convention:** INR per 1 unit of foreign currency. "
    "For example, INR per USD = the number of Indian rupees "
    "required to purchase one US dollar."
)

st.caption(
    "Rates below are retrieved from the RBI official website "
    "when its current-rate section is available."
)

fx_columns = st.columns(4)

fx_currencies = [
    "INR per USD",
    "INR per EUR",
    "INR per AED",
    "INR per KWD",
]

for i, currency in enumerate(fx_currencies):

    with fx_columns[i]:

        value = rbi_data.get(currency)

        if value:

            st.metric(
                currency,
                f"₹{float(value):,.4f}"
            )

        else:

            st.metric(
                currency,
                "Verify source"
            )

            if currency == "INR per KWD":

                st.caption(
                    "KWD may require an official cross-rate calculation "
                    "if RBI does not directly display it."
                )

st.markdown(
    "[Verify exchange rates directly on RBI](https://www.rbi.org.in/)"
)

st.caption(
    "Important: Kuwaiti Dinar (KWD) will only be populated after "
    "we implement and verify its official direct or cross-rate methodology."
)


# =========================================================
# SECTION C — MO SPI INDICATORS
# =========================================================

st.header("C. Inflation & Economic Statistics")

st.markdown(
    """
    This section will use the official **Ministry of Statistics and
    Programme Implementation (MoSPI)** data sources.
    """
)

mospi_cols = st.columns(3)

with mospi_cols[0]:

    st.metric(
        "Consumer Price Inflation",
        "Historical series pending API integration"
    )

    st.caption(
        "Source: MoSPI / National Statistical Office"
    )

with mospi_cols[1]:

    st.metric(
        "GDP Growth",
        "Historical series pending API integration"
    )

    st.caption(
        "Source: MoSPI / National Accounts Statistics"
    )

with mospi_cols[2]:

    st.metric(
        "Industrial Production",
        "Historical series pending API integration"
    )

    st.caption(
        "Source: MoSPI / Index of Industrial Production"
    )

st.markdown(
    f"[Open MoSPI official website]({MOSPI_HOME})"
)

st.markdown(
    f"[Open MoSPI API platform]({MOSPI_API})"
)

st.warning(
    "MoSPI API integration requires its documented authentication "
    "process. We will implement this in the next development step "
    "rather than using an unofficial substitute."
)


# =========================================================
# SECTION D — IMD WEATHER
# =========================================================

st.header("D. Weather Monitor — New Delhi")

st.caption(
    "Official India Meteorological Department weather information"
)

try:

    forecast_data = get_imd_city_forecast()

    st.subheader("Official IMD 7-Day City Forecast")

    if isinstance(forecast_data, list):

        forecast_df = pd.DataFrame(
            forecast_data
        )

    elif isinstance(forecast_data, dict):

        if "data" in forecast_data:

            forecast_df = pd.DataFrame(
                forecast_data["data"]
            )

        else:

            forecast_df = pd.DataFrame(
                forecast_data
            )

    else:

        forecast_df = pd.DataFrame()

    if not forecast_df.empty:

        st.dataframe(
            forecast_df,
            use_container_width=True
        )

    else:

        st.warning(
            "IMD returned a response, but the forecast structure "
            "requires further mapping."
        )

except Exception as e:

    st.warning(
        "IMD forecast could not currently be retrieved automatically."
    )

    st.caption(
        "The official source is linked below for manual verification."
    )

    st.text(str(e))

st.markdown(
    "[Open official IMD website](https://mausam.imd.gov.in/)"
)

st.markdown(
    "[Open IMD API reference](https://api.imd.gov.in/public/api_reference.html)"
)


# =========================================================
# SECTION E — OFFICIAL DATA SOURCES
# =========================================================

st.header("E. Official Data Sources")

sources = pd.DataFrame(
    [
        {
            "Indicator": "Monetary policy rates",
            "Official source": "Reserve Bank of India",
            "Link": "https://www.rbi.org.in/",
            "Frequency": "Policy changes"
        },
        {
            "Indicator": "Exchange rates",
            "Official source": "Reserve Bank of India",
            "Link": "https://www.rbi.org.in/",
            "Frequency": "Reference rates"
        },
        {
            "Indicator": "Forex reserves",
            "Official source": "RBI DBIE",
            "Link": "https://data.rbi.org.in/",
            "Frequency": "Weekly"
        },
        {
            "Indicator": "CPI / inflation",
            "Official source": "MoSPI / NSO",
            "Link": "https://www.mospi.gov.in/",
            "Frequency": "Monthly"
        },
        {
            "Indicator": "GDP",
            "Official source": "MoSPI",
            "Link": "https://www.mospi.gov.in/",
            "Frequency": "Quarterly / annual"
        },
        {
            "Indicator": "Weather",
            "Official source": "India Meteorological Department",
            "Link": "https://mausam.imd.gov.in/",
            "Frequency": "Current / forecast"
        },
        {
            "Indicator": "Trade",
            "Official source": "Ministry of Commerce and Industry",
            "Link": "https://www.commerce.gov.in/",
            "Frequency": "Monthly"
        }
    ]
)

st.dataframe(
    sources,
    use_container_width=True,
    hide_index=True
)


# =========================================================
# SECTION F — REFRESH AND VERIFICATION
# =========================================================

st.header("F. Refresh & Verification")

st.metric(
    "Dashboard retrieval timestamp",
    last_refresh
)

st.caption(
    "This records when the dashboard page was retrieved/refreshed. "
    "It is distinct from the observation date of individual indicators."
)

st.markdown(
    """
    ### Verification approach

    Before submission, we will verify at least one value from each
    dataset against its original official source:

    - RBI policy rate
    - RBI exchange rate
    - MoSPI CPI
    - MoSPI GDP
    - IMD weather observation or forecast

    We will capture screenshots showing the official source and
    corresponding dashboard value.
    """
)

with st.expander("Methodology and limitations"):

    st.markdown(
        """
        **Official-source policy**

        Primary data are intended to come from RBI, MoSPI, Ministry
        of Commerce and India Meteorological Department.

        **Currency quotation**

        Exchange rates are presented as INR per 1 foreign currency unit.

        **Kuwaiti Dinar**

        If RBI does not provide a direct KWD quote, the cross-rate
        will be calculated using official source rates. The formula
        and source dates will be disclosed.

        **Observation dates**

        Latest observation dates may differ by series because each
        official institution publishes data on its own schedule.

        **Refresh timestamp**

        The refresh timestamp shows when the application retrieved
        information. It is not necessarily the latest observation date.

        **Data limitations**

        Official portals may use authentication, downloads, different
        formats or anti-automation controls. A data series will not
        be replaced by unofficial data without explicit disclosure.
        """
    )


# =========================================================
# FOOTER
# =========================================================

st.markdown("---")

st.caption(
    "India Economic & Financial Dashboard | "
    "Official-source-first data architecture | Built with Streamlit"
)
