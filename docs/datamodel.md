# FinOpsFlow – Initial Data Model

## 1. Cloud Costs Table

| Column | Data Type | Description |
|---|---|---|
| billing_id | VARCHAR | Unique billing record ID |
| provider | VARCHAR | AWS or Azure |
| service | VARCHAR | Cloud service name |
| resource_id | VARCHAR | Cloud resource identifier |
| billing_date | DATE | Date of billing |
| region | VARCHAR | Cloud region |
| cost | DOUBLE | Effective cloud cost |
| currency | VARCHAR | Billing currency |

## 2. Usage Metrics Table

| Column | Data Type | Description |
|---|---|---|
| date | DATE | Usage date |
| active_users | INTEGER | Number of active users |
| api_calls | BIGINT | Total API calls |

## 3. Unit Economics

- Cost per user = Total cloud cost / Active users
- Cost per API call = Total cloud cost / Total API calls