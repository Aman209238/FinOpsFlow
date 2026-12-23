
import duckdb
from pathlib import Path

DB_PATH = Path(__file__).resolve().parents[4] / "finopsflow.duckdb"


def calculate_baseline_estimate():
    con = duckdb.connect(str(DB_PATH), read_only=True)

    try:
        query = """
SELECT
    provider,
    COALESCE(SUM(cost), 0) AS total_cost
FROM cloud_costs
WHERE provider IS NOT NULL
  AND TRIM(provider) != ''
GROUP BY provider
ORDER BY total_cost DESC
"""

        df = con.execute(query).fetchdf()

        print("\nCLOUD COST BASELINE ESTIMATE")

        if df.empty:
            print("No cloud cost data available.")
            return df

        df["baseline_estimate"] = (
            df["total_cost"] * 1.10
        ).round(2)

        df["additional_cost"] = (
            df["baseline_estimate"] - df["total_cost"]
        ).round(2)

        for _, row in df.iterrows():
            print(
                f'{row["provider"]} | '
                f'Current Cost: ${row["total_cost"]:.2f} | '
                f'Additional Cost: ${row["additional_cost"]:.2f} | '
                f'Baseline: ${row["baseline_estimate"]:.2f}'
            )

        return df

    finally:
        con.close()


if __name__ == "__main__":
    calculate_baseline_estimate()
