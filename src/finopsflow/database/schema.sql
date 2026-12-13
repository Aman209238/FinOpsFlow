CREATE TABLE IF NOT EXISTS cloud_costs (
    billing_id VARCHAR PRIMARY KEY,
    provider VARCHAR,
    service VARCHAR,
    resource_id VARCHAR,
    billing_date DATE,
    region VARCHAR,
    cost DOUBLE,
    currency VARCHAR
);
CREATE TABLE IF NOT EXISTS usage_metrics (
    date DATE,
    active_users INTEGER,
    api_calls BIGINT
);