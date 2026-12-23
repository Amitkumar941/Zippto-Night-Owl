import requests
import streamlit as st
import duckdb
import pandas as pd
import plotly.express as px

st.set_page_config(
    page_title="Zippto Night Owl",
    page_icon="🌙",
    layout="wide"
)

# Dashboard styling
st.markdown("""
<style>
[data-testid="stMetric"] {
    background: #172338;
    border: 1px solid #334155;
    padding: 18px;
    border-radius: 12px;
    color: white;
}
.block-container {
    padding-top: 2rem;
}
</style>
""", unsafe_allow_html=True)


# Load data
@st.cache_data
def load_data(sql):
    with duckdb.connect("zippto.duckdb", read_only=True) as con:
        return con.execute(sql).df()


orders = load_data("SELECT * FROM order_economics")
stores = load_data("SELECT * FROM store_night_economics")

orders["date"] = pd.to_datetime(orders["date"])
stores["night_date"] = pd.to_datetime(stores["night_date"])


# Sidebar filters
st.sidebar.title("🌙 Zippto Analytics")

city = st.sidebar.selectbox(
    "Select City",
    ["All Cities"] + sorted(orders["city"].unique())
)

dates = st.sidebar.date_input(
    "Date Range",
    (orders["date"].min().date(), orders["date"].max().date())
)

if len(dates) != 2:
    st.stop()

start, end = pd.to_datetime(list(dates))

df = orders[orders["date"].between(start, end)]
s = stores[stores["night_date"].between(start, end)]

if city != "All Cities":
    df = df[df["city"] == city]
    s = s[s["city"] == city]

night = df[df["hour_band"] == "Night"]
day = df[df["hour_band"] == "Day"]

margin = s["contribution_margin"].sum()

st.sidebar.caption("Developed by Amit Kumar")

st.title("🌙 Zippto Night Owl")
st.caption("Business Intelligence & Profitability Dashboard")

overview, operations, economics, experiment, quality, forecasting, ai = st.tabs([
    "Overview",
    "Operations",
    "Unit Economics",
    "A/B Experiment",
    "Data Quality",
    "Forecast",
    "Ask AI"
])


# 1. Executive Overview
with overview:

    a, b, c, d = st.columns(4)

    a.metric("Delivered Orders", f"{len(df):,}")
    b.metric("Net GMV", f"₹{df['net_gmv'].sum()/1e7:.2f} Cr")
    c.metric("Night Share", f"{len(night)/max(len(df), 1)*100:.2f}%")
    d.metric("Night Contribution", f"₹{margin/1e5:.2f} L")

    weekly = df.groupby(["week", "hour_band"]).size().reset_index(name="Orders")

    left, right = st.columns(2)

    left.plotly_chart(px.line(
        weekly, x="week", y="Orders",
        color="hour_band", markers=True,
        title="Weekly Order Trend"
    ))

    revenue = df.groupby("city", as_index=False)["net_gmv"].sum()

    right.plotly_chart(px.bar(
        revenue, x="city", y="net_gmv",
        color="city", title="City Net GMV"
    ))


# 2. Operations
with operations:

    heatmap = pd.crosstab(df["city"], df["hour"])

    st.plotly_chart(px.imshow(
        heatmap, aspect="auto",
        color_continuous_scale="Viridis",
        title="Hourly Order Demand"
    ))

    performance = df.groupby("hour_band").agg(
        Orders=("order_id", "count"),
        AOV=("gmv", "mean"),
        On_Time=("on_time", "mean")
    ).reset_index()

    performance["On_Time"] *= 100

    left, right = st.columns(2)

    left.plotly_chart(px.bar(
        performance, x="hour_band", y="AOV",
        color="hour_band", title="Average Order Value"
    ))

    right.plotly_chart(px.bar(
        performance, x="hour_band", y="On_Time",
        color="hour_band", title="On-Time Delivery (%)"
    ))


# 3. Unit Economics
with economics:

    a, b, c = st.columns(3)

    a.metric("Night Revenue", f"₹{night['net_revenue'].sum():,.0f}")
    b.metric("Store Cost", f"₹{s['store_cost'].sum():,.0f}")
    c.metric("Contribution", f"₹{margin:,.0f}")

    city_margin = s.groupby("city", as_index=False).agg(
        Orders=("night_orders", "sum"),
        Margin=("contribution_margin", "sum")
    )

    city_margin["Margin per Order"] = (
        city_margin["Margin"]
        / city_margin["Orders"].replace(0, float("nan"))
    )

    st.plotly_chart(px.bar(
        city_margin, x="city", y="Margin per Order",
        color="Margin per Order",
        title="Night Profitability by City"
    ))

    st.subheader("Store-Level Performance")

    store_summary = s.groupby("store_id").agg(
        Orders=("night_orders", "sum"),
        Contribution=("contribution_margin", "sum")
    )

    st.dataframe(store_summary.round(2))

    if margin < 0:
        st.warning("Night operations are loss-making in the selected period.")


# 4. A/B Experiment
with experiment:

    st.caption("Full experiment results — unaffected by sidebar filters.")

    result = pd.read_csv("reports/experiment_results.csv").iloc[0]
    finance = pd.read_csv("reports/experiment_financials.csv")

    a, b, c = st.columns(3)

    a.metric("Order Lift", f"{result['relative_lift_pct']:.2f}%")
    b.metric("P-value", f"{result['p_value']:.2e}")
    c.metric("Incremental Orders",
             f"{result['estimated_incremental_orders']:,.0f}")

    st.plotly_chart(px.bar(
        finance,
        x="experiment_group",
        y="contribution_per_user",
        color="experiment_group",
        title="Contribution per Assigned User"
    ))

    st.dataframe(finance.round(2), hide_index=True)

    st.warning(
        "Free delivery increases demand but reduces contribution."
    )


# 5. Data Quality
with quality:

    st.caption("Full dataset cleaning audit.")

    audit = pd.read_csv("reports/data_quality_audit.csv")

    st.dataframe(audit, hide_index=True)

    st.download_button(
        "Download Audit Report",
        audit.to_csv(index=False),
        "data_quality_audit.csv",
        "text/csv"
    )
    # 6. Demand Forecast
with forecasting:

    st.subheader("Four-Week Night Demand Forecast")

    actual = pd.read_csv("reports/historical_demand.csv")
    future = pd.read_csv("reports/demand_forecast.csv")

    actual["Total"] = actual.drop(columns="week_start").sum(axis=1)

    selected = "Total" if city == "All Cities" else city

    col1, col2 = st.columns(2)

    col1.metric(
        "Weekly Forecast",
        f"{future[selected].mean():,.0f}"
    )

    col2.metric(
        "Four-Week Forecast",
        f"{future[selected].sum():,.0f}"
    )

    actual["Type"] = "Actual"
    future["Type"] = "Forecast"

    combined = pd.concat([actual, future])

    fig = px.line(
        combined,
        x="week_start",
        y=selected,
        color="Type",
        markers=True,
        title="Historical vs Forecast Demand"
    )

    st.plotly_chart(fig)

    st.dataframe(future, hide_index=True)

    st.caption(
        "Four-week moving average forecast from the dataset cutoff. "
        "City filter applies, but date filter does not."
    )
    # 7. AI Assistant
with ai:

    st.subheader("🤖 Ask Your Data")

    question = st.text_input("Ask a business question")

    if st.button("Ask AI") and question.strip():

        try:
            with open("sql/business_questions.sql") as file:
                queries = file.read().split(";")

            context = ""

            for i, sql in enumerate(queries, 1):
                if sql.strip():
                    context += f"\nQ{i}:\n"
                    context += load_data(sql).to_string(index=False)

            prompt = f"""
            Answer using only the verified results below.
            Explain in simple English. Do not invent numbers.

            Data: {context}
            Question: {question}
            """

            with st.spinner("Analyzing data..."):

                response = requests.post(
                    "https://openrouter.ai/api/v1/chat/completions",
                    headers={
                        "Authorization": f"Bearer {st.secrets['OPENROUTER_API_KEY']}"
                    },
                    json={
                        "model": "openrouter/free",
                        "messages": [
                            {"role": "user", "content": prompt}
                        ]
                    },
                    timeout=45
                )

                response.raise_for_status()

                st.write(
                    response.json()["choices"][0]["message"]["content"]
                )

                with st.expander("Verified SQL results"):
                    st.text(context)

        except Exception:
            st.error("Unable to generate answer. Check API key and connection.")