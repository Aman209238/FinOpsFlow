import duckdb
import pandas as pd
import matplotlib.pyplot as plt

con = duckdb.connect("finopsflow.duckdb")

query = """
SELECT
    provider,
    SUM(cost) AS total_cost
FROM cloud_costs
GROUP BY provider
"""

df = con.execute(query).fetchdf()

print("\nCLOUD COST FORECAST")

for _, row in df.iterrows():
    forecast = row["total_cost"] * 1.10

    print(
        f'{row["provider"]} '
        f'Current Cost: ${row["total_cost"]:.2f} '
        f'Predicted Cost: ${forecast:.2f}'
    )

con.close()