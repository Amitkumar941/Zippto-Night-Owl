import streamlit as st
import pandas as pd
import plotly.express as px
import requests
from pathlib import Path

st.set_page_config(page_title="Zippto Night Owl", page_icon="🌙", layout="wide")
st.markdown("""<style>
.block-container {padding-top: 2rem}
[data-testid="stMetric"] {border: 1px solid #64748b; border-radius: 12px; padding: 16px}
</style>""", unsafe_allow_html=True)

@st.cache_data
def load(name):
    return pd.read_csv(Path("reports") / name)

if not Path("reports/dashboard_kpis.csv").exists():
    st.error("Run python build_dashboard_data.py locally and upload the resulting aggregate reports.")
    st.stop()

kpis = load("dashboard_kpis.csv")
st.sidebar.title("🌙 Night Owl")
city = st.sidebar.selectbox("City", kpis.city_filter.unique())
band = st.sidebar.selectbox("Hour band", ["All", "Day", "Night"])
week = st.sidebar.selectbox("Week", kpis.week_filter.unique())
group = st.sidebar.selectbox("Experiment group", kpis.group_filter.unique())
key = f"{city}|{band}|{week}|{group}"
k = kpis[kpis.filter_key == key].iloc[0]

def filtered(name):
    data = load(f"dashboard_{name}.csv")
    return data[data.filter_key == key].drop(columns="filter_key")

def rupees(x):
    return "N/A" if pd.isna(x) else f"₹{x:,.2f}"

def pct(x):
    return "N/A" if pd.isna(x) else f"{x:.2f}%"

def show(fig):
    st.plotly_chart(fig, use_container_width=True)

st.title("Zippto Night Owl")
st.caption("28 Sep – 22 Nov 2026 • Business intelligence & profitability • Amit Kumar")
overview, operations, economics, experiment, quality, forecast, ai = st.tabs([
    "Overview", "Operations", "Unit Economics", "A/B Experiment",
    "Data Quality", "Forecast", "Ask AI"
])

with overview:
    a, b, c, d = st.columns(4)
    a.metric("Orders", f"{int(k.orders):,}")
    b.metric("Gross GMV", f"₹{k.gmv/1e7:.2f} Cr")
    c.metric("Net GMV", f"₹{k.net_gmv/1e7:.2f} Cr")
    d.metric("Contribution", f"₹{k.contribution/1e5:.2f} L")
    a, b, c, d = st.columns(4)
    a.metric("AOV", rupees(k.aov))
    b.metric("On-time delivery", pct(k.on_time_pct))
    c.metric("Margin / order", rupees(k.margin_per_order))
    d.metric("Repeat rate", pct(k.repeat_pct))
    st.caption("Repeat rate: customers with 2+ orders in the selected scope. Select Night for the night repeat rate.")
    left, right = st.columns(2)
    with left:
        show(px.line(filtered("weekly"), x="week", y="orders", color="hour_band",
                     markers=True, title="Weekly order trend"))
    with right:
        show(px.bar(filtered("city"), x="city", y="net_gmv", title="Net GMV by city", color="city"))
    if k.contribution < 0:
        st.warning("The selected operations are loss-making under the supplied cost model.")

with operations:
    hourly = filtered("hourly")
    heat = hourly.pivot_table(index="city", columns="hour", values="orders", aggfunc="sum", fill_value=0)
    if not heat.empty:
        show(px.imshow(heat.reindex(columns=range(24), fill_value=0), aspect="auto",
                       color_continuous_scale="Viridis", title="Hourly demand by city (IST)"))
    st.subheader("Orders by hour band")
    st.dataframe(filtered("band").round(2), hide_index=True)

with economics:
    city_data = filtered("city")
    store = filtered("store")
    a, b, c = st.columns(3)
    a.metric("Store cost", rupees(k.store_cost))
    b.metric("Contribution", rupees(k.contribution))
    c.metric("Margin / order", rupees(k.margin_per_order))
    show(px.bar(city_data, x="city", y="margin_per_order", title="Contribution per order by city",
                color="margin_per_order", color_continuous_scale="RdYlGn", color_continuous_midpoint=0))
    st.subheader("City and store drill-down")
    store_city = st.selectbox("Drill down by city", ["All"] + sorted(store.city.unique().tolist()))
    if store_city != "All":
        store = store[store.city == store_city]
    show(px.bar(store, x="store_id", y="contribution", color="city", title="Store contribution"))
    st.dataframe(store.round(2), hide_index=True)
    st.caption("Fixed night costs include every enabled store-night. For experiment group filters, shared costs are allocated by store-night order share (assignment share for zero-order nights).")

with experiment:
    st.caption("Full experiment population; sidebar filters do not change this statistical study.")
    result = load("experiment_results.csv").iloc[0]
    finance = load("experiment_financials.csv")
    a, b, c = st.columns(3)
    a.metric("Night order lift", pct(result.relative_lift_pct))
    b.metric("p-value", f"{result.p_value:.2e}")
    c.metric("Incremental orders", f"{result.estimated_incremental_orders:,.0f}")
    st.write(f"95% confidence interval: {result.ci_lower:.4f} to {result.ci_upper:.4f} extra night orders per assigned user.")
    show(px.bar(finance, x="experiment_group", y="contribution_per_user",
                color="experiment_group", title="Night contribution per assigned user"))
    show(px.line(load("novelty_effect.csv"), x="week_start", y="lift_pct", markers=True,
                 title="Weekly experiment lift (%)"))
    st.warning("Demand increased, but contribution fell. Weekly lift diminished substantially, consistent with a possible novelty effect.")
    st.subheader("Daytime effects")
    st.dataframe(load("cannibalization_results.csv"), hide_index=True)
    st.dataframe(load("customer_behaviour.csv"), hide_index=True)

with quality:
    st.caption("Full source dataset audit, independent of sidebar filters.")
    audit = load("data_quality_audit.csv")
    st.dataframe(audit, hide_index=True)
    st.download_button("Download audit", audit.to_csv(index=False), "data_quality_audit.csv", "text/csv")
    answers = load("business_answers.csv")
    st.download_button("Download 12 answers and SQL", answers.to_csv(index=False), "business_answers.csv", "text/csv")

with forecast:
    st.caption("Forecast from the dataset cutoff; only the city filter applies.")
    actual = load("historical_demand.csv")
    future = load("demand_forecast.csv")
    actual["Total"] = actual.drop(columns="week_start").sum(axis=1)
    target = "Total" if city == "All" else city
    st.metric("Four-week forecast", f"{future[target].sum():,.0f}")
    show(px.line(pd.concat([actual.assign(Type="Actual"), future.assign(Type="Forecast")]),
                 x="week_start", y=target, color="Type", markers=True,
                 title="Historical and forecast night demand"))
    st.caption("Four-week moving average; holdout WAPE 2.81%. Limited history; no holiday or promotion adjustment.")
    st.dataframe(future, hide_index=True)

with ai:
    st.subheader("Ask the data")
    st.caption("The assistant receives only verified, aggregated SQL results. Check every answer against the evidence.")
    question = st.text_input("Business question", placeholder="Which city has the worst night margin?")
    if st.button("Ask AI") and question.strip():
        answers = load("business_answers.csv")
        context = "\n".join(f"Q{r.Question}: {r.Answer}" for r in answers.itertuples())
        try:
            with st.spinner("Analyzing..."):
                response = requests.post(
                    "https://openrouter.ai/api/v1/chat/completions",
                    headers={"Authorization": f"Bearer {st.secrets['OPENROUTER_API_KEY']}"},
                    json={"model": "openrouter/free", "messages": [
                        {"role": "system", "content": "Answer only from provided verified results. Use simple English, cite question numbers, and acknowledge missing information."},
                        {"role": "user", "content": context + "\nQuestion: " + question}
                    ]}, timeout=45
                )
                response.raise_for_status()
                st.write(response.json()["choices"][0]["message"]["content"])
        except Exception:
            st.error("AI service unavailable. Verified answers remain available below.")
        with st.expander("Verified SQL evidence"):
            st.text(context)
