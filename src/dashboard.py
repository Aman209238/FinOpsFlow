import streamlit as st
import duckdb
import pandas as pd
import matplotlib.pyplot as plt

# Page configuration
st.set_page_config(
    page_title="FinOpsFlow Dashboard",
    page_icon="💰",
    layout="wide"
)

# Database connection
con = duckdb.connect("finopsflow.duckdb", read_only=True)

# Fetch cloud cost data
df = con.execute("""
    SELECT
        provider,
        service,
        SUM(cost) AS total_cost,
        SUM(api_calls) AS total_api_calls,
        ROUND(SUM(cost) / SUM(api_calls), 4)
            AS cost_per_api_call
    FROM cloud_costs
    GROUP BY provider, service
    ORDER BY total_cost DESC
""").fetchdf()

con.close()

# Dashboard title
st.title("💰 FinOpsFlow Cloud Cost Dashboard")
st.write("Cloud Cost Monitoring and Optimization")

# Key metrics
total_cost = df["total_cost"].sum()
total_calls = df["total_api_calls"].sum()

col1, col2, col3 = st.columns(3)

col1.metric("Total Cloud Cost", f"${total_cost:.2f}")
col2.metric("Total API Calls", f"{total_calls:,.0f}")
col3.metric("Cloud Providers", df["provider"].nunique())

st.divider()

# Provider-wise cost
st.subheader("Provider-wise Cloud Cost")

provider_cost = df.groupby("provider")["total_cost"].sum()

fig, ax = plt.subplots()
provider_cost.plot(kind="bar", ax=ax)
ax.set_ylabel("Total Cost")
ax.set_xlabel("Provider")

st.pyplot(fig)
plt.close(fig)

# Service-wise cost
st.subheader("Service-wise Cost Analysis")

fig, ax = plt.subplots()
df.plot(
    x="service",
    y="total_cost",
    kind="bar",
    ax=ax,
    legend=False
)
ax.set_ylabel("Total Cost")

st.pyplot(fig)
plt.close(fig)

# Cost report
st.subheader("Cloud Cost Report")
st.dataframe(df, use_container_width=True)

# Optimization suggestions
st.subheader("Optimization Suggestions")

for _, row in df.iterrows():
    if row["cost_per_api_call"] >= 0.05:
        st.warning(
            f"Review {row['provider']} "
            f"{row['service']} costs"
        )
    else:
        st.success(
            f"{row['provider']} "
            f"{row['service']} cost is efficient"
        )
        # CLOUD COST FORECAST GRAPH

import pandas as pd
import matplotlib.pyplot as plt
import streamlit as st

st.header("Cloud Cost Forecast")

forecast_data = pd.DataFrame({
    "Provider": ["Azure", "AWS"],
    "Current Cost": [120, 80],
    "Predicted Cost": [132, 88]
})

st.write("Current vs Predicted Cloud Cost")

fig, ax = plt.subplots(figsize=(8, 5))

forecast_data.plot(
    x="Provider",
    y=["Current Cost", "Predicted Cost"],
    kind="bar",
    ax=ax
)

ax.set_ylabel("Cost ($)")
ax.set_title("Cloud Cost Forecast")
ax.set_xlabel("Cloud Provider")

st.pyplot(fig)

plt.close(fig)