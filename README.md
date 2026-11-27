# Software & Personal Projects — 7 Complete Builds

## Quick Start

Each project is fully self-contained in its own folder.
All projects run with standard Python (3.8+) and optional `openpyxl` for Excel output.

```bash
pip install openpyxl      # required for projects 2, 3, 5
```

## Project Index

| # | Folder                  | Project Name                              | Stack          | Output                        |
|---|-------------------------|-------------------------------------------|----------------|-------------------------------|
| 1 | 1_incident_tracker/     | Incident Tracker & Report Generator      | Python / CSV   | incidents.csv, weekly_report.txt |
| 2 | 2_med_tech_tracker/     | Medical Technology Usability Tracker     | Python / Excel | usability_report.xlsx         |
| 3 | 3_equity_aggregator/    | Equity Research Data Aggregator          | Python / Excel | equity_dashboard.xlsx         |
| 4 | 4_access_mgmt/          | Access Management & Compliance Audit     | Python / CSV   | compliance_report.txt         |
| 5 | 5_change_request/       | Change Request & Release Management      | Python / Excel | sdlc_dashboard.xlsx           |
| 6 | 6_lab_formatter/        | Engineering Lab Report Auto-Formatter    | Python / CSV   | 3 × report .txt files         |
| 7 | 7_budget_tracker/       | Student Budget & Expense Tracker         | Python / CSV   | budget_report.txt             |

## Run All Projects at Once

```bash
cd 1_incident_tracker && python incident_tracker.py && cd ..
cd 2_med_tech_tracker && python med_tech_tracker.py && cd ..
cd 3_equity_aggregator && python equity_aggregator.py && cd ..
cd 4_access_mgmt && python access_mgmt.py && cd ..
cd 5_change_request && python change_request.py && cd ..
cd 6_lab_formatter && python lab_formatter.py && cd ..
cd 7_budget_tracker && python budget_tracker.py && cd ..
```

Or use the provided `run_all.py`:

```bash
python run_all.py
```

## Requirements

- Python 3.8+
- `openpyxl` (for projects 2, 3, 5): `pip install openpyxl`
- No other third-party dependencies

## Architecture Notes

All projects follow the same pattern:
1. **Data layer** — CSV read/write (or openpyxl for Excel)
2. **Domain layer** — dataclasses + business logic
3. **Report layer** — text and/or Excel output
4. **Sample data** — auto-generated on first run; re-runnable

See `PROJECT_READMES.md` for detailed documentation on each project.
