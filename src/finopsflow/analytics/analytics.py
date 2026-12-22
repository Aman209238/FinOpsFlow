import duckdb
import pandas as pd

# Connect to existing database
con = duckdb.connect("finopsflow.duckdb")

# Display cloud cost analysis
query = """
SELECT
    provider,
    service,
    SUM(cost) AS total_cost,
    SUM(api_calls) AS total_api_calls,
    ROUND(SUM(cost) / SUM(api_calls), 4)
        AS cost_per_api_call
FROM cloud_costs
GROUP BY provider, service
ORDER BY provider;
"""

result = con.execute(query).fetchdf()

print("\nCLOUD COST ANALYSIS")
print(result)

# Provider-wise summary
summary = con.execute("""
SELECT
    provider,
    SUM(cost) AS total_cost,
    SUM(api_calls) AS total_api_calls
FROM cloud_costs
GROUP BY provider
""").fetchdf()

print("\nPROVIDER SUMMARY")
print(summary)

con.close()