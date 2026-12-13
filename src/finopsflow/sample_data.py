"""Sample AWS CUR and Azure Cost Management billing dataset generators."""

from __future__ import annotations

from pathlib import Path

import pandas as pd


def build_sample_aws_cur_dataframe() -> pd.DataFrame:
    """Create a realistic sample AWS Cost and Usage Report (CUR) DataFrame."""
    rows = [
        {
            "bill/PayerAccountId": "111122223333",
            "bill/BillingEntity": "AWS",
            "bill/BillingPeriodStartDate": "2026-12-01T00:00:00Z",
            "bill/BillingPeriodEndDate": "2027-01-01T00:00:00Z",
            "lineItem/UsageAccountId": "111122223333",
            "lineItem/UsageStartDate": "2026-12-01T00:00:00Z",
            "lineItem/UsageEndDate": "2026-12-02T00:00:00Z",
            "lineItem/LineItemType": "Usage",
            "lineItem/LineItemDescription": "m6i.large Linux/UNIX On Demand",
            "lineItem/UsageType": "USE1-BoxUsage:m6i.large",
            "lineItem/ResourceId": "arn:aws:ec2:us-east-1:111122223333:instance/i-0abc12345",
            "product/ProductName": "Amazon EC2",
            "product/region": "us-east-1",
            "pricing/unit": "Hrs",
            "pricing/publicOnDemandCost": 54.0,
            "lineItem/UsageAmount": 24.0,
            "lineItem/UnblendedCost": 50.0,
            "lineItem/BlendedCost": 48.5,
            "lineItem/CurrencyCode": "USD",
            "resourceTags/user_id": "User1",
            "resourceTags/api_calls": 1000,
            "resourceTags/env": "prod",
        },
        {
            "bill/PayerAccountId": "111122223333",
            "bill/BillingEntity": "AWS",
            "bill/BillingPeriodStartDate": "2026-12-01T00:00:00Z",
            "bill/BillingPeriodEndDate": "2027-01-01T00:00:00Z",
            "lineItem/UsageAccountId": "111122223333",
            "lineItem/UsageStartDate": "2026-12-02T00:00:00Z",
            "lineItem/UsageEndDate": "2026-12-03T00:00:00Z",
            "lineItem/LineItemType": "Usage",
            "lineItem/LineItemDescription": "S3 Standard TimedStorage-ByteHrs",
            "lineItem/UsageType": "USE1-TimedStorage-ByteHrs",
            "lineItem/ResourceId": "arn:aws:s3:::finopsflow-data-lake",
            "product/ProductName": "Amazon S3",
            "product/region": "us-east-1",
            "pricing/unit": "GB-Mo",
            "pricing/publicOnDemandCost": 30.0,
            "lineItem/UsageAmount": 1200.0,
            "lineItem/UnblendedCost": 30.0,
            "lineItem/BlendedCost": 30.0,
            "lineItem/CurrencyCode": "USD",
            "resourceTags/user_id": "User2",
            "resourceTags/api_calls": 2000,
            "resourceTags/env": "prod",
        },
        {
            "bill/PayerAccountId": "111122223333",
            "bill/BillingEntity": "AWS",
            "bill/BillingPeriodStartDate": "2026-12-01T00:00:00Z",
            "bill/BillingPeriodEndDate": "2027-01-01T00:00:00Z",
            "lineItem/UsageAccountId": "444455556666",
            "lineItem/UsageStartDate": "2026-12-03T00:00:00Z",
            "lineItem/UsageEndDate": "2026-12-04T00:00:00Z",
            "lineItem/LineItemType": "Usage",
            "lineItem/LineItemDescription": "AWS Lambda Requests & Duration",
            "lineItem/UsageType": "APS1-Lambda-GB-Second",
            "lineItem/ResourceId": "arn:aws:lambda:ap-south-1:444455556666:function:billing-etl",
            "product/ProductName": "AWS Lambda",
            "product/region": "ap-south-1",
            "pricing/unit": "Lambda-GB-Second",
            "pricing/publicOnDemandCost": 18.0,
            "lineItem/UsageAmount": 9000.0,
            "lineItem/UnblendedCost": 16.5,
            "lineItem/BlendedCost": 16.5,
            "lineItem/CurrencyCode": "USD",
            "resourceTags/user_id": "User3",
            "resourceTags/api_calls": 4500,
            "resourceTags/env": "staging",
        },
        {
            "bill/PayerAccountId": "111122223333",
            "bill/BillingEntity": "AWS",
            "bill/BillingPeriodStartDate": "2026-12-01T00:00:00Z",
            "bill/BillingPeriodEndDate": "2027-01-01T00:00:00Z",
            "lineItem/UsageAccountId": "111122223333",
            "lineItem/UsageStartDate": "2026-12-04T00:00:00Z",
            "lineItem/UsageEndDate": "2026-12-05T00:00:00Z",
            "lineItem/LineItemType": "Credit",
            "lineItem/LineItemDescription": "AWS Promotional Credit",
            "lineItem/UsageType": "Credit",
            "lineItem/ResourceId": "",
            "product/ProductName": "Amazon EC2",
            "product/region": "us-east-1",
            "pricing/unit": "Credit",
            "pricing/publicOnDemandCost": 0.0,
            "lineItem/UsageAmount": 1.0,
            "lineItem/UnblendedCost": -5.0,
            "lineItem/BlendedCost": -5.0,
            "lineItem/CurrencyCode": "USD",
            "resourceTags/user_id": "User1",
            "resourceTags/api_calls": 0,
            "resourceTags/env": "prod",
        },
    ]
    return pd.DataFrame(rows)


def build_sample_azure_billing_dataframe() -> pd.DataFrame:
    """Create a realistic sample Azure Cost Management export DataFrame."""
    rows = [
        {
            "BillingAccountId": "az-ba-001",
            "BillingAccountName": "FinOpsFlow Enterprise",
            "SubscriptionId": "sub-1001",
            "SubscriptionName": "Production Core",
            "BillingPeriodStartDate": "2026-12-01T00:00:00Z",
            "BillingPeriodEndDate": "2027-01-01T00:00:00Z",
            "UsageDateTime": "2026-12-03T00:00:00Z",
            "ChargeType": "Usage",
            "PublisherName": "Microsoft",
            "MeterCategory": "Virtual Machines",
            "MeterName": "D4s v5",
            "ResourceId": "/subscriptions/sub-1001/resourceGroups/rg-prod/providers/Microsoft.Compute/virtualMachines/vm-api-01",
            "ResourceName": "vm-api-01",
            "ResourceType": "Microsoft.Compute/virtualMachines",
            "ResourceLocation": "eastus",
            "Quantity": 24.0,
            "UnitOfMeasure": "Hours",
            "EffectivePrice": 3.125,
            "PayGPrice": 3.5,
            "CostInBillingCurrency": 75.0,
            "BillingCurrency": "USD",
            "Tags": '{"user_id": "User1", "api_calls": "1500", "env": "prod"}',
        },
        {
            "BillingAccountId": "az-ba-001",
            "BillingAccountName": "FinOpsFlow Enterprise",
            "SubscriptionId": "sub-1001",
            "SubscriptionName": "Production Core",
            "BillingPeriodStartDate": "2026-12-01T00:00:00Z",
            "BillingPeriodEndDate": "2027-01-01T00:00:00Z",
            "UsageDateTime": "2026-12-04T00:00:00Z",
            "ChargeType": "Usage",
            "PublisherName": "Microsoft",
            "MeterCategory": "Storage",
            "MeterName": "Hot LRS Data Stored",
            "ResourceId": "/subscriptions/sub-1001/resourceGroups/rg-prod/providers/Microsoft.Storage/storageAccounts/finopsstore",
            "ResourceName": "finopsstore",
            "ResourceType": "Microsoft.Storage/storageAccounts",
            "ResourceLocation": "centralindia",
            "Quantity": 1800.0,
            "UnitOfMeasure": "GB",
            "EffectivePrice": 0.025,
            "PayGPrice": 0.03,
            "CostInBillingCurrency": 45.0,
            "BillingCurrency": "USD",
            "Tags": "user_id=User3;api_calls=2500;env=prod",
        },
        {
            "BillingAccountId": "az-ba-001",
            "BillingAccountName": "FinOpsFlow Enterprise",
            "SubscriptionId": "sub-1002",
            "SubscriptionName": "Analytics Platform",
            "BillingPeriodStartDate": "2026-12-01T00:00:00Z",
            "BillingPeriodEndDate": "2027-01-01T00:00:00Z",
            "UsageDateTime": "2026-12-05T00:00:00Z",
            "ChargeType": "Usage",
            "PublisherName": "Microsoft",
            "MeterCategory": "Azure SQL Database",
            "MeterName": "vCore Compute",
            "ResourceId": "/subscriptions/sub-1002/resourceGroups/rg-data/providers/Microsoft.Sql/servers/sql-main",
            "ResourceName": "sql-main",
            "ResourceType": "Microsoft.Sql/servers",
            "ResourceLocation": "westeurope",
            "Quantity": 12.0,
            "UnitOfMeasure": "Hours",
            "EffectivePrice": 4.0,
            "PayGPrice": 4.25,
            "CostInBillingCurrency": 48.0,
            "BillingCurrency": "USD",
            "Tags": '{"user_id": "User2", "api_calls": "1800", "env": "analytics"}',
        },
    ]
    return pd.DataFrame(rows)


def generate_sample_billing_files(output_dir: str | Path = "data/sample") -> tuple[Path, Path]:
    """Write sample AWS CUR and Azure billing CSV files to output_dir."""
    target_dir = Path(output_dir)
    target_dir.mkdir(parents=True, exist_ok=True)

    aws_path = target_dir / "aws_cur_sample.csv"
    azure_path = target_dir / "azure_billing_sample.csv"

    build_sample_aws_cur_dataframe().to_csv(aws_path, index=False)
    build_sample_azure_billing_dataframe().to_csv(azure_path, index=False)
    return aws_path, azure_path
