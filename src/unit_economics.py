import duckdb

DB_PATH = "finopsflow.duckdb"


def calculate_unit_economics():
    con = duckdb.connect(DB_PATH)

    result = con.execute("""
        SELECT
            provider,
            SUM(cost) AS total_cost,
            SUM(api_calls) AS total_api_calls,
            COUNT(DISTINCT user_id) AS total_users
        FROM cloud_costs
        GROUP BY provider
    """).df()

    result["cost_per_user"] = (
        result["total_cost"] / result["total_users"]
    )

    result["cost_per_api_call"] = (
        result["total_cost"] / result["total_api_calls"]
    )

    con.close()
    return result


if __name__ == "__main__":
    print(calculate_unit_economics())