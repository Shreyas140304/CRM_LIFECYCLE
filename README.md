# CRM Lifecycle ETL Pipeline

## Overview

A Python-based CRM Lifecycle ETL pipeline that extracts, cleans, validates, transforms, and classifies CRM data into actionable lifecycle stages.

The pipeline combines lead information with activities, opportunities, orders, and support tickets to calculate lead scores, assign lifecycle stages, route leads to appropriate teams, and generate team-wise CSV queues.

## Tech Stack

- Python
- Pandas
- SQLite
- SQL
- Pytest
- Windows Task Scheduler

## Project Structure

```text
crm_lifecycle_etl/
├── data/
│   ├── raw/
│   ├── processed/
│   ├── rejects/
│   └── crm.db
├── src/
│   ├── load_data.py
│   ├── profile_data.py
│   ├── cleaned.py
│   ├── database.py
│   ├── load_database.py
│   ├── lead_scoring.py
│   └── run_pipeline.py
├── sql/
│   ├── schema.sql
│   └── analytics.sql
├── docs/
│   ├── lifecycle_design.md
│   └── decisions.md
├── tests/
│   ├── test_cleaning.py
│   └── test_routing.py
├── output/
│   └── queues/
├── logs/
├── README.md
└── requirements.txt
```

## Input Datasets

The pipeline processes five CRM datasets:

1. Leads
2. Activities
3. Opportunities
4. Orders
5. Tickets

Place the input CSV files inside `data/raw/`.

## ETL Workflow

1. **Extract:** Load the five raw CSV datasets.
2. **Profile:** Inspect data types, missing values, and duplicates.
3. **Clean:** Standardize emails, phone numbers, dates, amounts, and text fields.
4. **Deduplicate:** Identify canonical leads and reconnect child records using a lead ID mapping.
5. **Validate:** Quarantine invalid, duplicate, and orphan records with rejection reasons.
6. **Load:** Store cleaned records in a relational SQLite database.
7. **Score:** Calculate lead scores using weighted customer activities.
8. **Classify:** Assign each lead exactly one lifecycle stage.
9. **Route:** Assign leads to the appropriate business team and priority.
10. **Generate queues:** Export separate CSV files for each assigned team.

## Lifecycle Classification

| Lifecycle Stage | Entry Condition |
|---|---|
| Disqualified | Lead status is Disqualified |
| Win-back | Lead status Lost or opportunity Closed Lost |
| Service Attention | Unresolved support ticket |
| Renewal | Contract ends within 30 days |
| Onboarding | Order placed within the last 30 days |
| Existing Customer | At least one order |
| Opportunity | Open opportunity |
| SQL | Activity score >= 15 |
| MQL | Activity score between 5 and 14 |
| Nurture | Remaining leads |

Classification follows a defined precedence order to ensure every lead receives exactly one lifecycle stage.

## Lead Scoring

| Activity | Weight |
|---|---:|
| Web visit | 1 |
| Email open | 2 |
| Form submit | 5 |
| Call | 5 |
| Meeting | 8 |
| Demo request | 10 |

The reference date is November 16, 2026.

## Team Routing

Leads are routed to teams based on lifecycle stage and business rules.

Opportunity routing:
- Company size below 500: Inside Sales
- Company size 500 or above: Enterprise Sales
- Missing company size: Inside Sales

Separate CSV queues are generated for each team.

## SQL Analytics

The project includes SQL queries to analyze:

1. Lead distribution across lifecycle stages.
2. Team workload by priority.
3. Customer lifetime value within the renewal window.
4. Lead source performance based on SQL-or-better share.
5. High-severity unresolved support tickets ranked by customer value.

## Installation and Setup

Clone the repository:

```bash
git clone <your-private-repository-url>
cd crm_lifecycle_etl
```

Create a virtual environment:

```bash
python -m venv venv
```

Activate it on Windows:

```bash
venv\Scripts\activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Place the five input CSV files inside `data/raw/`.

## Run the Pipeline

Execute the complete ETL pipeline:

```bash
python -m src.run_pipeline
```

The pipeline runs cleaning, database loading, lead scoring, classification, and queue generation in sequence.

Execution logs are stored in:

```text
logs/pipeline.log
```

## Run Automated Tests

```bash
python -m pytest tests/ -v
```

Tests cover data cleaning and lifecycle routing logic.

## Outputs

- Cleaned CSV datasets
- Rejected records with reasons
- SQLite CRM database
- Classified leads dataset
- Nine team-wise CSV queues
- Pipeline execution logs
- SQL analytics queries

## Scheduling

Windows Task Scheduler is configured to execute the pipeline nightly.

## Future Improvements

- **Databricks Integration:** Migrate the existing Pandas-based ETL pipeline to Databricks using PySpark to support distributed data processing and larger CRM datasets.
- **Delta Lake:** Implement Delta tables for reliable storage, schema enforcement, and data versioning.
- **Medallion Architecture:** Organize data into Bronze (raw), Silver (cleaned), and Gold (classified leads and analytics) layers.
- **Databricks Workflows:** Automate and schedule ETL jobs using Databricks Workflows.
- **Incremental Processing:** Process only newly added or modified CRM records instead of reprocessing all datasets during every run.
- **Data Quality Monitoring:** Introduce data quality checks and pipeline monitoring to detect invalid records and failed executions.

