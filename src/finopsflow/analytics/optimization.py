import duckdb

con = duckdb.connect("finopsflow.duckdb")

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
ORDER BY total_cost DESC;
"""

df = con.execute(query).fetchdf()

print("\nCOST OPTIMIZATION REPORT")
print(df)

print("\nOPTIMIZATION SUGGESTIONS")

for _, row in df.iterrows():
    if row["cost_per_api_call"] >= 0.05:
        print(
            f"Review {row['provider']} "
            f"{row['service']} costs"
        )

con.close()