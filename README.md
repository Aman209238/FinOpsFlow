# FinOpsFlow

### Cloud Cost Intelligence & Unit Economics Engine

FinOpsFlow is a cloud cost analytics platform designed to help organizations monitor, analyze, and optimize cloud infrastructure spending. It processes AWS and Azure billing data, standardizes cost information, identifies unusual spending patterns, and presents financial insights through an interactive dashboard.

## Key Features

- **Cloud Billing Ingestion:** Process AWS and Azure billing CSV files.
- **FOCUS Normalization:** Standardize billing data into a consistent structure.
- **Interactive Dashboard:** Explore cloud spending through a Streamlit dashboard.
- **Cost Analytics:** Analyze spending by cloud provider, service, and time period.
- **Anomaly Detection:** Identify unusually high cloud spending and display anomaly severity.
- **Currency-Aware Calculations:** Handle single and mixed-currency billing data safely.
- **PDF Reports:** Generate downloadable billing and analytics reports.
- **Database Integration:** Use DuckDB for structured cloud billing data storage.

## Technology Stack

| Technology | Purpose                       |
| ---------- | ----------------------------- |
| Python     | Core application development  |
| Pandas     | Data processing and analysis  |
| PyArrow    | Columnar data handling        |
| Streamlit  | Interactive dashboard         |
| Plotly     | Data visualization            |
| DuckDB     | Database storage and querying |
| ReportLab  | PDF report generation         |
| Pytest     | Automated testing             |

## Project Structure

```text
FinOpsFlow/
│
├── app.py
├── requirements.txt
├── README.md
│
├── data/
│   └── sample/
│       ├── aws_cur_sample.csv
│       └── azure_billing_sample.csv
│
├── src/
│   └── finopsflow/
│       ├── analytics/
│       │   └── anomaly_detection.py
│       │
│       ├── dashboard/
│       │   ├── dashboard.py
│       │   └── __init__.py
│       │
│       ├── database/
│       │   └── db_manager.py
│       │
│       ├── ingestion/
│       │   ├── aws.py
│       │   ├── azure.py
│       │   ├── base.py
│       │   └── __init__.py
│       │
│       └── normalization/
│           ├── focus_schema.py
│           ├── normalizer.py
│           ├── writer.py
│           └── __init__.py
│
└── tests/
    ├── test_anomaly_detection.py
    └── test_dashboard.py
```

## Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/Aman209238/FinOpsFlow.git
cd FinOpsFlow
```

### 2. Create a virtual environment

```bash
python -m venv venv
```

### 3. Activate the environment

Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

### 4. Configure Python package path

Windows PowerShell:

```powershell
$env:PYTHONPATH = "src"
```

### 5. Install dependencies

```bash
pip install -r requirements.txt
```

### 6. Initialize the database

```bash
python -m finopsflow.database.db_manager
```

### 7. Run the dashboard

```bash
streamlit run app.py
```

## Running Tests

Execute the complete test suite:

```bash
python -m pytest -v
```

## Testing Results

Latest verified test results:

- Total tests: 30
- Passed: 30
- Failed: 0
- Anomaly detection module coverage: 100%

## Member 4 Responsibilities

**Dashboard Development and Anomaly Detection**

Implemented:

- Interactive Streamlit dashboard.
- Cloud billing data processing for AWS and Azure.
- Cost analytics and visualizations.
- Currency-aware cost calculations.
- Anomaly detection and severity analysis.
- PDF report generation.
- Automated dashboard and anomaly detection tests.

## Project Status

Core dashboard and anomaly detection functionality implemented and tested. Overall project development and integration are ongoing.

---

**FinOpsFlow — Understand Cloud Costs. Detect Anomalies. Optimize Spending.**
