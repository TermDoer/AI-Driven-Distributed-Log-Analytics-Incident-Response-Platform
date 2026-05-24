import streamlit as st
import requests
import pandas as pd
import plotly.express as px
from datetime import datetime, timedelta

FASTAPI_URL = "http://localhost:8000"

st.set_page_config(
    page_title="Observability Dashboard",
    layout="wide"
)

st.title("🚀 Observability Dashboard")
api_fetch_placeholder = st.empty()

if "limit" not in st.session_state:
    st.session_state.limit = 5

st.subheader("Error Rate")

error_placeholder = st.empty()


@st.cache_data(ttl=2)
@st.fragment(run_every="2s")
def live_error_logs():
    with error_placeholder.spinner("Fetching logs..."):
        try:
            res = requests.get(
                f"{FASTAPI_URL}/logs?level=ERROR"
            )

            if res.status_code == 200:
                api_fetch_placeholder.empty()
                error_placeholder.empty()
                errors = res.json()

                with st.empty().container():
                    error_count = len(errors)

                    st.metric(
                        label="Errors",
                        value=error_count
                    )
        except Exception:
            api_fetch_placeholder.markdown(
                "<p style='color:red;'>An error occurred while fetching logs...</p>",
                unsafe_allow_html=True
            )
            error_placeholder.empty()


live_error_logs()

st.subheader("Search Logs")
search_logs = []
query = st.text_input(
    "Search"
)
search_res_placeholder = st.empty()


@st.cache_data(ttl=2)
def live_search_logs():
    if query:
        if st.session_state.limit > 5:
            search_res_placeholder.empty()
        search_placeholder = st.empty()
        with search_placeholder.spinner("Fetching logs..."):
            try:
                results = requests.get(
                    f"{FASTAPI_URL}/search?q={query}&limit={st.session_state.limit}"
                ).json()

                api_fetch_placeholder.empty()
                search_placeholder.empty()
                search_res_placeholder.json(results)
            except Exception:
                api_fetch_placeholder.markdown(
                    "<p style='color:red;'>An error occurred while fetching logs...</p>",
                    unsafe_allow_html=True
                )
                search_placeholder.empty()


live_search_logs()

if st.button("Load More"):
    st.session_state.limit += 5
    live_search_logs()

st.subheader("Time-based Logs")

default_end = datetime.utcnow()
default_start = default_end - timedelta(hours=1)

col1, col2 = st.columns(2)

with col1:
    start_date = st.date_input("Start Date", default_start.date())
    start_time = st.time_input("Start Time", default_start.time())

with col2:
    end_date = st.date_input("End Date", default_end.date())
    end_time = st.time_input("End Time", default_end.time())

start_dt = datetime.combine(start_date, start_time)
end_dt = datetime.combine(end_date, end_time)

query = st.text_input(
    "Full Text Search",
    placeholder="Search logs..."
)

params = {
    "start": start_dt.isoformat(),
    "end": end_dt.isoformat(),
}

if query:
    params["q"] = query

query_string = "&".join([f"{k}={v}" for k, v in params.items()])


@st.cache_data(ttl=2)
def fetch_time_range_logs():
    try:
        with st.spinner("Fetching logs..."):

            response = requests.get(
                f"{FASTAPI_URL}/logs/range?{query_string}",
                timeout=30
            )

            response.raise_for_status()

            logs = response.json()

        st.success(f"Found {len(logs)} logs")

        if logs:
            st.dataframe(logs, use_container_width=True)
        else:
            st.info("No logs found")

    except requests.exceptions.HTTPError as e:
        st.error(f"HTTP Error: {e}")

    except requests.exceptions.ConnectionError:
        st.error("Could not connect to FastAPI server")

    except requests.exceptions.Timeout:
        st.error("Request timed out")

    except Exception as e:
        st.error(str(e))


if st.button("Search"):
    fetch_time_range_logs()
