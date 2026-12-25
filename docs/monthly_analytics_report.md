# FinOpsFlow Monthly Analytics Report



**Reporting Period:** 2026-11-16 to 2026-12-16  

**Prepared by:** Sumanth M N - Member 4, Dashboard & Anomaly Detection  

**Company:** FinOpsFlow



---



## Workflow Progress - Steps 1 through 5


| **Step** | **Stage** | **Status** |
|---|---|---|
| 1 | Raw Billing Data (AWS CUR + Azure Billing CSV/Parquet) | Complete |
| 2 | FOCUS Standardization (Python + Apache Arrow) | Complete |
| 3 | OLAP Database (DuckDB / ClickHouse) | Complete |
| 4 | Unit Economics Pipeline (dbt + SQL + Business Data) | Complete |
| 5 | Financial Dashboard (Python + Streamlit) | Complete |



---



## Executive Summary



Cloud spending over the reporting period is **stable**, with no critical anomalies detected. Total cloud spend was **$91,657.29**, averaging **$2,956.69 per day** across AWS and Azure services.



### Key Highlights



- Spending trend: Stable

- Multi-cloud spend is balanced: AWS 51.12% / Azure 48.88%

- No cost bursts or unexpected spikes detected

- Top service by cost: S3 ($10,356.17, 11.30%)



---



## Key Performance Indicators (KPIs)


| **Metric** | **Value** |
|---|---:|
| Total Spending | $91,657.29 |
| Average Daily Spend | $2,956.69 |
| Maximum Daily Spend | $4,933.68 |
| Minimum Daily Spend | $1,510.44 |
| Spending Std Deviation | $794.78 |
| Number of Services | 10 |
| Trend Direction | Stable |



---



## Provider Comparison


| **Provider** | **Cost** | **Percentage** |
|---|---:|---:|
| AWS | $46,851.75 | 51.12% |
| Azure | $44,805.54 | 48.88% |



The multi-cloud spend is evenly distributed between AWS and Azure, reducing reliance on a single cloud provider.



---



## Service Cost Breakdown


| **Service** | **Cost** | **Percentage** |
|---|---:|---:|
| S3 | $10,356.17 | 11.30% |
| EC2 | $9,796.76 | 10.69% |
| Virtual Machines | $9,572.77 | 10.44% |
| RDS | $9,456.28 | 10.32% |
| Functions | $9,319.32 | 10.17% |
| CDN | $9,198.90 | 10.04% |

| Lambda | $8,862.94 | 9.67% |
| Blob Storage | $8,588.49 | 9.37% |
| CloudFront | $8,379.60 | 9.14% |
| SQL Database | $8,126.06 | 8.87% |

---

## Unit Economics

### Cost Per User

| **User** | **Total Cost** | **Cost Per User** |
|---|---:|---:|
| user-1 | $12,840.24 | $12,840.24 |
| user-8 | $11,942.97 | $11,942.97 |
| user-4 | $11,867.78 | $11,867.78 |
| user-3 | $11,404.99 | $11,404.99 |
| user-5 | $11,034.37 | $11,034.37 |
| user-9 | $9,492.11 | $9,492.11 |
| user-6 | $8,113.89 | $8,113.89 |
| user-2 | $7,650.41 | $7,650.41 |
| user-7 | $7,310.53 | $7,310.53 |

### Cost Per API Call

| **Service** | **Total Cost** | **Total Calls** | **Cost Per Call** |
|---|---:|---:|---:|
| SQL Database | $8,126.06 | 1,621,404 | $0.0050 |
| CloudFront | $8,379.60 | 1,621,404 | $0.0052 |
| Blob Storage | $8,588.49 | 1,621,404 | $0.0053 |
| CDN | $9,198.90 | 1,621,404 | $0.0057 |
| Lambda | $8,862.94 | 1,621,404 | $0.0055 |
| RDS | $9,456.28 | 1,621,404 | $0.0058 |
| Virtual Machines | $9,572.77 | 1,621,404 | $0.0059 |
| EC2 | $9,796.76 | 1,621,404 | $0.0060 |
| Functions | $9,319.32 | 1,621,404 | $0.0057 |
| S3 | $10,356.17 | 1,621,404 | $0.0064 |

Average cost per API call ranges from **$0.0050 to $0.0064**.

---

## Anomaly Detection

| **Severity** | **Count** |
|---|---:|
| Critical | 0 |
| High | 0 |
| Medium/Low | 0 |

**Result:** No cost anomalies detected during the reporting period. Daily spending remained within the reported range of $1,510.44 to $4,933.68.

---

## Recommendations

1. **Reserved Instances / Savings Plans:** Review reserved instance purchases for steady workloads to reduce on-demand costs.
2. **Idle Resource Cleanup:** Identify and terminate unattached volumes and stopped instances.
3. **Auto-scaling:** Implement auto-scaling policies for variable workloads to avoid over-provisioning.
4. **Spot Instances:** Use Spot Instances for fault-tolerant batch workloads where applicable.
5. **S3 Intelligent-Tiering:** Enable Intelligent-Tiering for S3 buckets with unpredictable access patterns.
6. **Data Transfer Optimization:** Review data transfer costs and consider CloudFront/CDN optimization.
7. **Budget Alerts:** Set up budget alerts in AWS Budgets and Azure Cost Management.
8. **Tagging Strategy:** Implement a consistent tagging strategy for better cost allocation across teams and services.

---

*This report was generated from the FinOpsFlow dashboard and anomaly detection pipeline, covering Steps 1–5 of the analytics workflow.*
