"""
run_all.py — Execute all 7 projects in sequence.
Run from the root directory: python run_all.py
"""

import subprocess
import sys
import os

PROJECTS = [
    ("1_incident_tracker",  "incident_tracker.py"),
    ("2_med_tech_tracker",  "med_tech_tracker.py"),
    ("3_equity_aggregator", "equity_aggregator.py"),
    ("4_access_mgmt",       "access_mgmt.py"),
    ("5_change_request",    "change_request.py"),
    ("6_lab_formatter",     "lab_formatter.py"),
    ("7_budget_tracker",    "budget_tracker.py"),
]

def main():
    root = os.path.dirname(os.path.abspath(__file__))
    results = []

    for folder, script in PROJECTS:
        path = os.path.join(root, folder, script)
        print(f"\n{'='*60}")
        print(f"  Running: {folder}/{script}")
        print(f"{'='*60}")
        try:
            result = subprocess.run(
                [sys.executable, path],
                cwd=os.path.join(root, folder),
                capture_output=False,
                timeout=60,
            )
            status = "✓ PASS" if result.returncode == 0 else "✗ FAIL"
        except Exception as e:
            status = f"✗ ERROR: {e}"
        results.append((folder, status))

    print(f"\n{'='*60}")
    print("  SUMMARY")
    print(f"{'='*60}")
    for folder, status in results:
        print(f"  {status}  {folder}")
    print()

if __name__ == "__main__":
    main()
