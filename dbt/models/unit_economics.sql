SELECT
    Provider AS provider,
    SUM(BilledCost) AS total_cost,
    SUM(api_calls) AS total_api_calls,
    COUNT(DISTINCT user_id) AS total_users,
    SUM(BilledCost) / NULLIF(COUNT(DISTINCT user_id), 0) AS cost_per_user,
    SUM(BilledCost) / NULLIF(SUM(api_calls), 0) AS cost_per_api_call
FROM cloud_costs
GROUP BY Provider
