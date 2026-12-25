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
        con.execute("""
            CREATE TABLE IF NOT EXISTS upload_batches (
                signature VARCHAR PRIMARY KEY,
                inserted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                row_count INTEGER,
                source_files VARCHAR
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
# ---------------------------------------------------------
# Dashboard database integration
# ---------------------------------------------------------

def get_connection():
    """Create the database if needed and return a DuckDB connection."""
    create_database()
    return duckdb.connect(str(DB_PATH))


def insert_cost_data(df, batch_signature=None, source_files=None):
    """Safely insert normalized FOCUS billing data into DuckDB."""
    import json
    import pandas as pd
    from finopsflow.normalization.normalizer import parse_tag_string

    if df is None or df.empty:
        return 0

    data = df.copy()

    def get_column(*names, default=None):
        for name in names:
            if name in data.columns:
                return data[name].copy()
        return pd.Series(default, index=data.index)

    tags = get_column("Tags", default="{}").map(
        lambda value: json.dumps(parse_tag_string(value), sort_keys=True)
    )

    parsed_tags = tags.map(parse_tag_string)

    api_calls = pd.to_numeric(
        get_column("api_calls").where(
            get_column("api_calls").notna(),
            parsed_tags.map(lambda item: item.get("api_calls", 0))
        ),
        errors="coerce"
    ).fillna(0).astype("int64")

    user_ids = get_column("user_id").where(
        get_column("user_id").notna(),
        parsed_tags.map(lambda item: item.get("user_id", "unallocated"))
    ).fillna("unallocated")

    mapping = {
        "BillingPeriodStart": "BillingPeriodStart",
        "BillingPeriodEnd": "BillingPeriodEnd",
        "ChargePeriodStart": "ChargePeriodStart",
        "ChargePeriodEnd": "ChargePeriodEnd",
        "BillingAccountId": "BillingAccountId",
        "BillingAccountName": "BillingAccountName",
        "SubAccountId": "SubAccountId",
        "SubAccountName": "SubAccountName",
        "Provider": "ProviderName",
        "Publisher": "PublisherName",
        "ServiceName": "ServiceName",
        "ServiceCategory": "ServiceCategory",
        "ResourceId": "ResourceId",
        "ResourceName": "ResourceName",
        "ChargeCategory": "ChargeCategory",
        "ChargeClass": "ChargeClass",
        "PricingCategory": "PricingCategory",
        "ConsumedQuantity": "ConsumedQuantity",
        "ConsumedUnit": "ConsumedUnit",
        "BilledCost": "BilledCost",
        "EffectiveCost": "EffectiveCost",
        "ListCost": "ListCost",
        "BillingCurrency": "BillingCurrency",
        "CommitmentDiscountId": "CommitmentDiscountId",
    }

    insert_df = pd.DataFrame(index=data.index)

    for target, source in mapping.items():
        if target == "Provider":
            series = get_column(
                "ProviderName", "DetectedProvider", "Provider"
            )
        elif target == "Publisher":
            series = get_column("PublisherName", "Publisher")
        else:
            series = get_column(source)

        insert_df[target] = series

    insert_df["Tags"] = tags
    insert_df["api_calls"] = api_calls
    insert_df["user_id"] = user_ids

    date_columns = ["BillingPeriodStart", "BillingPeriodEnd"]
    timestamp_columns = ["ChargePeriodStart", "ChargePeriodEnd"]

    for column in date_columns:
        insert_df[column] = pd.to_datetime(
            insert_df[column], errors="coerce"
        ).dt.date

    for column in timestamp_columns:
        insert_df[column] = pd.to_datetime(
            insert_df[column], errors="coerce"
        )

    numeric_columns = [
        "ConsumedQuantity", "BilledCost", "EffectiveCost", "ListCost"
    ]

    for column in numeric_columns:
        insert_df[column] = pd.to_numeric(
            insert_df[column], errors="coerce"
        )

    insert_df = insert_df.astype(object).where(
        pd.notna(insert_df), None
    )

    columns = list(FOCUS_COLUMNS.keys())
    insert_df = insert_df[columns]

    con = get_connection()
    try:
        con.register("_incoming_costs", insert_df)

        column_sql = ", ".join(f'"{column}"' for column in columns)

        con.execute("BEGIN TRANSACTION")

        # Prevent the same upload batch from being inserted twice.
        if batch_signature:
            existing_batch = con.execute(
                "SELECT 1 FROM upload_batches WHERE signature = ?",
                [batch_signature]
            ).fetchone()

            if existing_batch:
                con.execute("ROLLBACK")
                return 0

        con.execute(
            f"""
            INSERT INTO cloud_costs ({column_sql})
            SELECT {column_sql}
            FROM _incoming_costs
            """
        )

        if batch_signature:
            con.execute(
                """
                INSERT INTO upload_batches
                    (signature, row_count, source_files)
                VALUES (?, ?, ?)
                """,
                [
                    batch_signature,
                    len(insert_df),
                    ", ".join(source_files or [])
                ]
            )

        con.execute("COMMIT")

        return len(insert_df)

    except Exception:
        con.execute("ROLLBACK")
        raise

    finally:
        con.unregister("_incoming_costs")
        con.close()


def fetch_all_costs():
    """Retrieve all stored cloud billing records."""
    con = get_connection()

    try:
        return con.execute(
            "SELECT * FROM cloud_costs"
        ).fetchdf()
    finally:
        con.close()
    if __name__ == "__main__":
        create_database()