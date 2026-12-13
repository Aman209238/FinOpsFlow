import streamlit as st
import duckdb
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

st.set_page_config(
    page_title="FinOpsFlow Dashboard",
    page_icon="💰",
    layout="wide"
)

st.title("💰 FinOpsFlow Cloud Cost Dashboard")
st.write("Cloud Cost Monitoring and Optimization")

DB_PATH = Path(__file__).resolve().parents[1] / "finopsflow.duckdb"

try:
    con = duckdb.connect(str(DB_PATH), read_only=True)

    df = con.execute("""
        SELECT
            Provider AS provider,
            ServiceName AS service,
            SUM(BilledCost) AS total_cost,
            SUM(api_calls) AS total_api_calls,
            COUNT(DISTINCT user_id) AS total_users
        FROM cloud_costs
        GROUP BY Provider, ServiceName
        ORDER BY total_cost DESC
    """).fetchdf()

    con.close()

except Exception as e:
    st.error(f"Unable to load database: {e}")
    st.stop()

if df.empty:
    st.warning("No cloud cost data available. Please insert billing data.")
    st.stop()

df["cost_per_api_call"] = (
    df["total_cost"] /
    df["total_api_calls"].replace(0, float("nan"))
)

total_cost = df["total_cost"].sum()
total_calls = df["total_api_calls"].sum()

col1, col2, col3 = st.columns(3)

col1.metric("Total Cloud Cost", f"${total_cost:.2f}")
col2.metric("Total API Calls", f"{total_calls:,.0f}")
col3.metric("Cloud Providers", df["provider"].nunique())

st.divider()

st.subheader("Provider-wise Cloud Cost")

provider_cost = df.groupby("provider")["total_cost"].sum()

fig, ax = plt.subplots()
provider_cost.plot(kind="bar", ax=ax)
ax.set_ylabel("Total Cost ($)")
ax.set_xlabel("Provider")
st.pyplot(fig)
plt.close(fig)

st.subheader("Service-wise Cost Analysis")

service_cost = df.groupby("service")["total_cost"].sum()

fig, ax = plt.subplots()
service_cost.plot(kind="bar", ax=ax)
ax.set_ylabel("Total Cost ($)")
st.pyplot(fig)
plt.close(fig)

st.subheader("Cloud Cost Report")
st.dataframe(df, use_container_width=True)

st.subheader("Optimization Suggestions")

for _, row in df.iterrows():
    if pd.notna(row["cost_per_api_call"]) and row["cost_per_api_call"] >= 0.05:
        st.warning(f"Review {row['provider']} - {row['service']} costs")
    else:
        st.success(f"{row['provider']} - {row['service']} cost is efficient")

# Baseline Estimate (not an ML forecast)
st.header("Cloud Cost Baseline Estimate")

st.caption(
    "This is a simple 10% baseline estimate, not an ML-based forecast."
)

baseline_data = (
    df.groupby("provider", as_index=False)["total_cost"]
    .sum()
)

baseline_data["baseline_estimate"] = (
    baseline_data["total_cost"] * 1.10
)

baseline_data = baseline_data.rename(
    columns={
        "total_cost": "Current Cost",
        "baseline_estimate": "Baseline Estimate"
    }
)

st.write("Current Cost vs Baseline Estimate")

fig, ax = plt.subplots(figsize=(8, 5))

baseline_data.plot(
    x="provider",
    y=["Current Cost", "Baseline Estimate"],
    kind="bar",
    ax=ax
)

ax.set_ylabel("Cost ($)")
ax.set_xlabel("Cloud Provider")
st.pyplot(fig)
plt.close(fig)