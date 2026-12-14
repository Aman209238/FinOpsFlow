import duckdb
from pathlib import Path

DB_PATH = Path(__file__).resolve().parents[3] / "finopsflow.duckdb"

def calculate_baseline_estimate():
    con = duckdb.connect(str(DB_PATH), read_only=True)

    try:
        query = """
        SELECT
            Provider AS provider,
            SUM(BilledCost) AS total_cost
        FROM cloud_costs
        GROUP BY Provider
        """

        df = con.execute(query).fetchdf()

        print("\nCLOUD COST BASELINE ESTIMATE")

        if df.empty:
            print("No cloud cost data available.")
            return

        for _, row in df.iterrows():
            baseline = row["total_cost"] * 1.10

            print(
                f'{row["provider"]} '
                f'Current Cost: ${row["total_cost"]:.2f} '
                f'Baseline Estimate: ${baseline:.2f}'
            )

    finally:
        con.close()


if __name__ == "__main__":
    calculate_baseline_estimate()