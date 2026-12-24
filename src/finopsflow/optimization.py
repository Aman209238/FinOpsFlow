
import duckdb
import pandas as pd
from pathlib import Path

DB_PATH = Path(__file__).resolve().parents[3] / "finopsflow.duckdb"


def generate_optimization_report():
    con = duckdb.connect(str(DB_PATH), read_only=True)

    try:
        query = """
        SELECT
            COALESCE(NULLIF(TRIM(provider), ''), 'Unknown') AS provider,
            COALESCE(NULLIF(TRIM(service), ''), 'Unknown') AS service,
            currency,
            COALESCE(SUM(cost), 0) AS total_cost
        FROM cloud_costs
        GROUP BY provider, service, currency
        ORDER BY total_cost DESC;
        """

        df = con.execute(query).fetchdf()

        print("\nCOST OPTIMIZATION REPORT")

        if df.empty:
            print("No cloud cost data available.")
            return

        print(df.to_string(index=False))

        print("\nOPTIMIZATION SUGGESTIONS")

        average_cost = df.groupby("currency")["total_cost"].transform("mean")

        suggestions = df[df["total_cost"] > average_cost]

        if suggestions.empty:
            print("No unusually high-cost services found.")
        else:
            for _, row in suggestions.iterrows():
                print(
                    f"Review {row['provider']} "
                    f"{row['service']} costs: "
                    f"{row['total_cost']} {row['currency']}"
                )

    finally:
        con.close()


if __name__ == "__main__":
    generate_optimization_report()
