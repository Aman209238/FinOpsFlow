SELECT
    Provider AS provider,
    SUM(BilledCost) AS total_cost
FROM cloud_costs
GROUP BY Provider
ORDER BY total_cost DESC
