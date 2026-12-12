import duckdb

DB_PATH = "finopsflow.duckdb"

def create_database():
    con = duckdb.connect(DB_PATH)

    con.execute("""
        CREATE TABLE IF NOT EXISTS cloud_costs (
            date DATE,
            provider VARCHAR,
            service VARCHAR,
            user_id VARCHAR,
            api_calls INTEGER,
            cost DOUBLE
        )
    """)

    con.close()
    print("Database created successfully!")

if __name__ == "__main__":
    create_database()