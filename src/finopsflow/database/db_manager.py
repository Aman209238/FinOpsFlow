import duckdb
from pathlib import Path

DB_PATH = Path(__file__).resolve().parents[3] / "finopsflow.duckdb"

FOCUS_COLUMNS = {
    "BillingPeriodStart": "DATE",
    "BillingPeriodEnd": "DATE",
    "ChargePeriodStart": "TIMESTAMP",
    "ChargePeriodEnd": "TIMESTAMP",
    "BillingAccountId": "VARCHAR",
    "BillingAccountName": "VARCHAR",
    "SubAccountId": "VARCHAR",
    "SubAccountName": "VARCHAR",
    "Provider": "VARCHAR",
    "Publisher": "VARCHAR",
    "ServiceName": "VARCHAR",
    "ServiceCategory": "VARCHAR",
    "ResourceId": "VARCHAR",
    "ResourceName": "VARCHAR",
    "ChargeCategory": "VARCHAR",
    "ChargeClass": "VARCHAR",
    "PricingCategory": "VARCHAR",
    "ConsumedQuantity": "DOUBLE",
    "ConsumedUnit": "VARCHAR",
    "BilledCost": "DOUBLE",
    "EffectiveCost": "DOUBLE",
    "ListCost": "DOUBLE",
    "BillingCurrency": "VARCHAR",
    "CommitmentDiscountId": "VARCHAR",
    "Tags": "JSON",
    "api_calls": "BIGINT",
    "user_id": "VARCHAR"
}


def create_database():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(DB_PATH))

    try:
        con.execute("""
            CREATE TABLE IF NOT EXISTS cloud_costs (
                BillingPeriodStart DATE,
                BillingPeriodEnd DATE,
                ChargePeriodStart TIMESTAMP,
                ChargePeriodEnd TIMESTAMP,
                BillingAccountId VARCHAR,
                BillingAccountName VARCHAR,
                SubAccountId VARCHAR,
                SubAccountName VARCHAR,
                Provider VARCHAR,
                Publisher VARCHAR,
                ServiceName VARCHAR,
                ServiceCategory VARCHAR,
                ResourceId VARCHAR,
                ResourceName VARCHAR,
                ChargeCategory VARCHAR,
                ChargeClass VARCHAR,
                PricingCategory VARCHAR,
                ConsumedQuantity DOUBLE,
                ConsumedUnit VARCHAR,
                BilledCost DOUBLE,
                EffectiveCost DOUBLE,
                ListCost DOUBLE,
                BillingCurrency VARCHAR,
                CommitmentDiscountId VARCHAR,
                Tags JSON,
                api_calls BIGINT,
                user_id VARCHAR
            )
        """)

        existing = {
            row[1].lower()
            for row in con.execute(
                "PRAGMA table_info('cloud_costs')"
            ).fetchall()
        }

        for column, data_type in FOCUS_COLUMNS.items():
            if column.lower() not in existing:
                con.execute(
                    f'ALTER TABLE cloud_costs ADD COLUMN "{column}" {data_type}'
                )

        # Preserve and map legacy data where possible.
        if "cost" in existing:
            con.execute("""
                UPDATE cloud_costs
                SET BilledCost = cost
                WHERE BilledCost IS NULL
            """)

        if "provider" in existing:
            con.execute("""
                UPDATE cloud_costs
                SET Provider = provider
                WHERE Provider IS NULL
            """)

        print("FOCUS database schema updated successfully!")

    finally:
        con.close()


if __name__ == "__main__":
    create_database()
def get_connection():
    return duckdb.connect(DB_PATH)

def insert_cost_data(df):
    con = get_connection()
    con.register("temp_df", df)
    con.execute("INSERT INTO cloud_costs SELECT * FROM temp_df")
    con.close()

def fetch_all_costs():
    con = get_connection()
    df = con.execute("SELECT * FROM cloud_costs").fetchdf()
    con.close()
    return df
