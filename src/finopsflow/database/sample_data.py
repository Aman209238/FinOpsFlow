import duckdb
from pathlib import Path

DB_PATH = Path(__file__).resolve().parents[3] / "finopsflow.duckdb"


def insert_sample_data():
    con = duckdb.connect(str(DB_PATH))

    try:
        con.execute("DELETE FROM cloud_costs")

        con.execute("""
            INSERT INTO cloud_costs (
                BillingPeriodStart,
                BillingPeriodEnd,
                ChargePeriodStart,
                ChargePeriodEnd,
                BillingAccountId,
                BillingAccountName,
                SubAccountId,
                SubAccountName,
                Provider,
                Publisher,
                ServiceName,
                ServiceCategory,
                ResourceId,
                ResourceName,
                ChargeCategory,
                ChargeClass,
                PricingCategory,
                ConsumedQuantity,
                ConsumedUnit,
                BilledCost,
                EffectiveCost,
                ListCost,
                BillingCurrency,
                CommitmentDiscountId,
                Tags,
                api_calls,
                user_id
            )
            VALUES
            (
                '2026-12-01', '2026-12-31',
                '2026-12-01', '2026-12-02',
                'AWS-001', 'AWS Account',
                'AWS-SUB-01', 'AWS Sub Account',
                'AWS', 'AWS', 'EC2', 'Compute',
                'EC2-001', 'EC2 Instance',
                'Usage', 'OnDemand', 'OnDemand',
                1000, 'Calls',
                100, 100, 110, 'USD',
                NULL, '{"environment":"production"}',
                4000, 'User1'
            ),
            (
                '2026-12-01', '2026-12-31',
                '2026-12-02', '2026-12-03',
                'AWS-001', 'AWS Account',
                'AWS-SUB-01', 'AWS Sub Account',
                'AWS', 'AWS', 'S3', 'Storage',
                'S3-001', 'S3 Bucket',
                'Usage', 'OnDemand', 'OnDemand',
                2000, 'GB',
                80, 80, 90, 'USD',
                NULL, '{"environment":"testing"}',
                3000, 'User2'
            ),
            (
                '2026-12-01', '2026-12-31',
                '2026-12-03', '2026-12-04',
                'AZ-001', 'Azure Account',
                'AZ-SUB-01', 'Azure Sub Account',
                'Azure', 'Microsoft', 'VM', 'Compute',
                'VM-001', 'Virtual Machine',
                'Usage', 'OnDemand', 'OnDemand',
                1500, 'Hours',
                120, 120, 130, 'USD',
                NULL, '{"environment":"production"}',
                4000, 'User1'
            ),
            (
                '2026-12-01', '2026-12-31',
                '2026-12-04', '2026-12-05',
                'AZ-001', 'Azure Account',
                'AZ-SUB-01', 'Azure Sub Account',
                'Azure', 'Microsoft', 'Storage', 'Storage',
                'ST-001', 'Storage Account',
                'Usage', 'OnDemand', 'OnDemand',
                2500, 'GB',
                40, 40, 45, 'USD',
                NULL, '{"environment":"testing"}',
                2000, 'User3'
            )
        """)

        print("FOCUS sample data inserted successfully!")

    finally:
        con.close()


if __name__ == "__main__":
    insert_sample_data()