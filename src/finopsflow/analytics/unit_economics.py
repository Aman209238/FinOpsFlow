import duckdb
from pathlib import Path

DB_PATH = Path(__file__).resolve().parents[3] / "finopsflow.duckdb"


def calculate_unit_economics():
    con = duckdb.connect(str(DB_PATH), read_only=True)

    try:
        result = con.execute("""
            SELECT
                Provider AS provider,
                SUM(BilledCost) AS total_cost,
                SUM(api_calls) AS total_api_calls,
                COUNT(DISTINCT user_id) AS total_users
            FROM cloud_costs
            GROUP BY Provider
        """).df()

        result["cost_per_user"] = (
            result["total_cost"] /
            result["total_users"].replace(0, float("nan"))
        )

        result["cost_per_api_call"] = (
            result["total_cost"] /
            result["total_api_calls"].replace(0, float("nan"))
        )

        return result

    finally:
        con.close()


if __name__ == "__main__":
    print(calculate_unit_economics())