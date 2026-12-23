
import duckdb
import pandas as pd
from pathlib import Path

DB_PATH = Path(__file__).resolve().parents[4] / "finopsflow.duckdb"


def get_analytics():

    con = duckdb.connect(str(DB_PATH), read_only=True)

    try:
        columns = {
            row[1].lower()
            for row in con.execute(
                "PRAGMA table_info('cloud_costs')"
            ).fetchall()
        }

        provider_col = (
            "Provider" if "provider" in columns else None
        )

        service_col = (
            "ServiceName" if "servicename" in columns
            else "service" if "service" in columns
            else None
        )

        cost_col = (
            "BilledCost" if "billedcost" in columns
            else "cost" if "cost" in columns
            else None
        )

        if not provider_col or not service_col or not cost_col:
            raise ValueError("Required cloud cost columns are missing")

        api_col = (
            "api_calls" if "api_calls" in columns else None
        )

        if api_col:
            cost_query = f"""
                SELECT
                    {provider_col} AS provider,
                    {service_col} AS service,
                    SUM({cost_col}) AS total_cost,
                    SUM({api_col}) AS total_api_calls,
                    ROUND(
                        SUM({cost_col}) /
                        NULLIF(SUM({api_col}), 0), 4
                    ) AS cost_per_api_call
                FROM cloud_costs
                GROUP BY 1, 2
                ORDER BY 1, 2
            """
        else:
            cost_query = f"""
                SELECT
                    {provider_col} AS provider,
                    {service_col} AS service,
                    SUM({cost_col}) AS total_cost
                FROM cloud_costs
                GROUP BY 1, 2
                ORDER BY 1, 2
            """

        result = con.execute(cost_query).fetchdf()

        summary = con.execute(f"""
            SELECT
                {provider_col} AS provider,
                SUM({cost_col}) AS total_cost
            FROM cloud_costs
            GROUP BY 1
            ORDER BY 1
        """).fetchdf()

        return result, summary

    finally:
        con.close()


if __name__ == "__main__":
    result, summary = get_analytics()

    print("\nCLOUD COST ANALYSIS")
    print(result)

    print("\nPROVIDER SUMMARY")
    print(summary)
