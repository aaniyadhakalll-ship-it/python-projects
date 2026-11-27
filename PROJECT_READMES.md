# 1 — Incident Tracker & Automated Report Generator

## What it does
50-ticket IT incident management system with SLA tracking, priority tiers (P1–P4),
root-cause tagging, and auto-generated weekly summaries that mirror real IT ops workflows.

## Files
- `incident_tracker.py` — main script
- `incidents.csv` — generated on first run (50 sample tickets)
- `weekly_report.txt` — generated report

## How to run
```bash
pip install -r requirements.txt   # no extra deps needed
python incident_tracker.py
```

## Key features
- P1–P4 priority levels with SLA deadlines (1h, 4h, 24h, 72h)
- Auto-detects SLA breaches on open and resolved tickets
- CRUD: add tickets, update status, resolve with root cause + notes
- Dashboard view filtered to open/in-progress
- Weekly report: status breakdown, root-cause Pareto, assignee workload,
  SLA compliance %, MTTR, and automated recommendations

---

# 2 — Medical Technology Usability Tracker

## What it does
OOP evaluation framework scoring medical device prototypes across ergonomics,
learnability, failure recovery, user satisfaction, task completion, and error rate.
Outputs ranked comparison and gap-analysis reports in both text and Excel.

## Files
- `med_tech_tracker.py`
- `device_evaluations.csv` — generated sample data
- `usability_report.txt` — text report
- `usability_report.xlsx` — Excel report with gap-analysis sheet

## How to run
```bash
pip install openpyxl
python med_tech_tracker.py
```

## Key features
- Weighted composite scoring (configurable weights per criterion)
- Error rate is inverted (lower = better)
- Benchmark gap analysis per device per criterion
- A–F grading scale
- Excel: rankings sheet + color-coded gap analysis sheet

---

# 3 — Equity Research Data Aggregator

## What it does
Consolidates financial data (EPS, P/E, income statements, valuation multiples)
for multiple companies into a multi-sheet Excel dashboard. Flags valuation outliers
via configurable threshold logic.

## Files
- `equity_aggregator.py`
- `equity_data.csv` — flat export of all companies
- `equity_dashboard.xlsx` — full dashboard (3 sheets)

## How to run
```bash
pip install openpyxl
python equity_aggregator.py
```

## Key features
- 6 sample companies across Technology, Healthcare, Energy, Consumer sectors
- 3-year income statement history per company
- Computed: gross/operating/net margin, EPS growth YoY, revenue CAGR
- Outlier flags: high/low P/E, excessive D/E, weak margins, EPS decline
- Excel: Dashboard + Income Statements + Flags & Alerts sheets

---

# 4 — Access Management & Compliance Audit System

## What it does
Simulates enterprise IAM governance for 40 mock users with RBAC.
Runs 6 policy checks, generates compliance scores, and provides remediation actions.

## Files
- `access_mgmt.py`
- `users.csv` — 40 mock users
- `compliance_report.txt` — monthly compliance report
- `audit_log.csv` — remediation action log

## How to run
```bash
python access_mgmt.py
```

## Key features
- RBAC with 6 roles: admin, manager, analyst, developer, auditor, readonly
- 6 policy rules: MFA enforcement, Finance/admin separation, SOD violations,
  inactive account detection, password age, orphaned accounts
- Compliance scoring (100-point scale)
- Remediation API: disable_account, enable_mfa, reset_password
- Audit log with timestamps

---

# 5 — Change Request & Release Management Simulation

## What it does
ITIL-based CR lifecycle management. Generates templated change requests with
risk ratings, rollback plans, and approval routing. Excel SDLC dashboard tracks
approval rates, release velocity, and deployment outcomes.

## Files
- `change_request.py`
- `change_requests.csv` — 40 sample CRs
- `cr_report.txt` — text report
- `sdlc_dashboard.xlsx` — Excel dashboard (3 sheets)

## How to run
```bash
pip install openpyxl
python change_request.py
```

## Key features
- 4 CR types: Standard, Normal, Emergency, Minor
- Risk-based approval routing (Auto → Tech Lead → Senior Mgr → CAB)
- Auto-generated rollback plans per CR
- ITIL KPI targets: approval rate >85%, success rate >90%, lead time <7 days
- Excel: All CRs + Risk×Environment pivot + KPI Summary

---

# 6 — Engineering Lab Report Auto-Formatter

## What it does
Parses raw CSV experiment data and generates fully structured lab reports
with unit conversions, statistical analysis, linear regression, and formatted tables.
Supports physics, chemistry, and engineering lab configurations.

## Files
- `lab_formatter.py`
- `physics_data.csv`, `chemistry_data.csv`, `engineering_data.csv` — generated on run
- `report_physics.txt`, `report_chemistry.txt`, `report_engineering.txt`

## How to run
```bash
python lab_formatter.py
```

## Key features
- Unit conversion registry (temperature, length, mass, pressure, energy, velocity)
- Statistical analysis: mean, std dev, min/max, range per column
- Linear regression with R² and fit quality assessment
- Configurable `ExperimentConfig` dataclass for any lab type
- 3 pre-built configs: free-fall physics, Arrhenius chemistry, tensile engineering

---

# 7 — Student Budget & Expense Tracker

## What it does
Personal expense tracker with category classification, monthly rollup,
budget-vs-actual variance reports, and spending alerts. Persists data to CSV.

## Files
- `budget_tracker.py`
- `expenses.csv` — persistent expense log
- `budget.csv` — monthly budget allocations
- `budget_report.txt` — monthly report

## How to run
```bash
python budget_tracker.py
```

## Key features
- 12 spending categories with configurable monthly budgets
- Alert system: warns at 85% of budget, flags over-budget categories
- Month-over-month trend comparison
- Savings rate calculation
- Recurring expense flag
- Recommendations engine
