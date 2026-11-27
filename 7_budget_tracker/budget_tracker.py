"""
Student Budget & Expense Tracker
==================================
Category spending classifier with monthly rollup reports and
budget-vs-actual variance alerts. Modular Python with CSV persistence
and trend analysis — built for active personal use.
"""

import csv
import os
from datetime import datetime, timedelta
from collections import defaultdict
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Tuple
import random

# ── Categories & Budget Config ────────────────────────────────────────────────

DEFAULT_BUDGET: Dict[str, float] = {
    "Rent":           900.00,
    "Groceries":      300.00,
    "Dining Out":     150.00,
    "Transportation":  80.00,
    "Utilities":       60.00,
    "Subscriptions":   40.00,
    "Books & Supplies":50.00,
    "Entertainment":   60.00,
    "Health":          50.00,
    "Clothing":        40.00,
    "Savings":        150.00,
    "Miscellaneous":   50.00,
}

ALERT_THRESHOLD = 0.85   # warn if spending >= 85% of budget
CATEGORIES      = list(DEFAULT_BUDGET.keys())

DATA_FILE        = "expenses.csv"
BUDGET_FILE      = "budget.csv"
REPORT_FILE      = "budget_report.txt"

EXPENSE_FIELDS   = ["exp_id","date","amount","category","description","payment_method","recurring"]
BUDGET_FIELDS    = ["category","monthly_budget"]

PAYMENT_METHODS  = ["Cash","Debit","Credit","E-Transfer","Interac"]

# ── Data Classes ──────────────────────────────────────────────────────────────

@dataclass
class Expense:
    exp_id:         str
    date:           str
    amount:         float
    category:       str
    description:    str
    payment_method: str
    recurring:      bool = False

    @property
    def month_key(self) -> str:
        return self.date[:7]  # "YYYY-MM"

    def as_dict(self) -> Dict:
        return {
            "exp_id":         self.exp_id,
            "date":           self.date,
            "amount":         self.amount,
            "category":       self.category,
            "description":    self.description,
            "payment_method": self.payment_method,
            "recurring":      self.recurring,
        }


@dataclass
class BudgetConfig:
    allocations: Dict[str, float] = field(default_factory=lambda: dict(DEFAULT_BUDGET))

    def total(self) -> float:
        return sum(self.allocations.values())

    def for_category(self, cat: str) -> float:
        return self.allocations.get(cat, 0.0)


# ── Expense Manager ───────────────────────────────────────────────────────────

class ExpenseManager:
    def __init__(self, budget: BudgetConfig):
        self.budget:   BudgetConfig   = budget
        self.expenses: List[Expense]  = []
        self._next_id: int            = 1

    def add(self, amount: float, category: str, description: str,
            payment_method: str = "Debit", date: str = "",
            recurring: bool = False) -> Expense:
        if category not in CATEGORIES:
            category = "Miscellaneous"
        if not date:
            date = datetime.now().strftime("%Y-%m-%d")
        exp = Expense(
            exp_id         = f"EXP-{self._next_id:04d}",
            date           = date,
            amount         = round(amount, 2),
            category       = category,
            description    = description,
            payment_method = payment_method,
            recurring      = recurring,
        )
        self.expenses.append(exp)
        self._next_id += 1
        return exp

    def load_csv(self, filepath=DATA_FILE):
        if not os.path.exists(filepath):
            return
        with open(filepath, newline="") as f:
            for row in csv.DictReader(f):
                exp = Expense(
                    exp_id         = row["exp_id"],
                    date           = row["date"],
                    amount         = float(row["amount"]),
                    category       = row["category"],
                    description    = row["description"],
                    payment_method = row["payment_method"],
                    recurring      = row["recurring"].lower() == "true",
                )
                self.expenses.append(exp)
                num = int(row["exp_id"].split("-")[1])
                self._next_id = max(self._next_id, num + 1)
        print(f"[✓] Loaded {len(self.expenses)} expenses from {filepath}")

    def save_csv(self, filepath=DATA_FILE):
        with open(filepath, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=EXPENSE_FIELDS)
            writer.writeheader()
            writer.writerows([e.as_dict() for e in self.expenses])
        print(f"[✓] {len(self.expenses)} expenses saved → {filepath}")

    def save_budget(self, filepath=BUDGET_FILE):
        with open(filepath, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=BUDGET_FIELDS)
            writer.writeheader()
            for cat, amt in self.budget.allocations.items():
                writer.writerow({"category": cat, "monthly_budget": amt})
        print(f"[✓] Budget saved → {filepath}")


# ── Analytics ─────────────────────────────────────────────────────────────────

class BudgetAnalytics:
    def __init__(self, manager: ExpenseManager):
        self.manager = manager

    def monthly_totals(self, month: str) -> Dict[str, float]:
        totals: Dict[str, float] = defaultdict(float)
        for e in self.manager.expenses:
            if e.month_key == month:
                totals[e.category] += e.amount
        return dict(totals)

    def monthly_spend(self, month: str) -> float:
        return sum(e.amount for e in self.manager.expenses if e.month_key == month)

    def variance(self, month: str) -> Dict[str, Tuple[float, float, float]]:
        """Return {category: (budget, actual, variance)} for given month."""
        totals  = self.monthly_totals(month)
        result  = {}
        for cat, budget_amt in self.manager.budget.allocations.items():
            actual   = totals.get(cat, 0.0)
            variance = actual - budget_amt
            result[cat] = (budget_amt, round(actual, 2), round(variance, 2))
        return result

    def alerts(self, month: str) -> List[str]:
        msgs = []
        var  = self.variance(month)
        for cat, (budget_amt, actual, diff) in var.items():
            if budget_amt == 0:
                continue
            pct = actual / budget_amt
            if actual > budget_amt:
                msgs.append(f"OVER BUDGET:  {cat:<20} spent ${actual:.2f} vs ${budget_amt:.2f} (${abs(diff):.2f} over)")
            elif pct >= ALERT_THRESHOLD:
                msgs.append(f"WARNING:      {cat:<20} at {pct*100:.0f}% of budget (${actual:.2f} / ${budget_amt:.2f})")
        return msgs

    def all_months(self) -> List[str]:
        return sorted(set(e.month_key for e in self.manager.expenses))

    def trend(self) -> Dict[str, List[Tuple[str, float]]]:
        """Monthly spend per category across all months."""
        months  = self.all_months()
        result  = {}
        for cat in CATEGORIES:
            series = []
            for m in months:
                totals = self.monthly_totals(m)
                series.append((m, round(totals.get(cat, 0.0), 2)))
            if any(v > 0 for _, v in series):
                result[cat] = series
        return result

    def top_categories(self, month: str, n: int = 5) -> List[Tuple[str, float]]:
        totals = self.monthly_totals(month)
        return sorted(totals.items(), key=lambda x: x[1], reverse=True)[:n]

    def savings_rate(self, month: str) -> float:
        income_proxy = self.manager.budget.total()
        spend        = self.monthly_spend(month)
        return max(0.0, (income_proxy - spend) / income_proxy * 100)


# ── Report Generator ─────────────────────────────────────────────────────────

def generate_report(analytics: BudgetAnalytics, month: str,
                    filepath=REPORT_FILE) -> str:
    var       = analytics.variance(month)
    alerts    = analytics.alerts(month)
    top_cats  = analytics.top_categories(month)
    total_spend   = analytics.monthly_spend(month)
    total_budget  = analytics.manager.budget.total()
    savings_rate  = analytics.savings_rate(month)

    sep  = "=" * 68
    lines = [
        sep,
        f"  STUDENT BUDGET REPORT — {month}",
        f"  Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}",
        sep, "",
        "MONTHLY OVERVIEW",
        "-" * 40,
        f"  Total Budget:      ${total_budget:>8.2f}",
        f"  Total Spent:       ${total_spend:>8.2f}",
        f"  Net Remaining:     ${total_budget - total_spend:>8.2f}",
        f"  Savings Rate:      {savings_rate:.1f}%",
        "",
        "BUDGET vs ACTUAL BY CATEGORY",
        "-" * 68,
        f"  {'Category':<22} {'Budget':>8} {'Actual':>8} {'Variance':>10} {'%Used':>7}",
        "-" * 68,
    ]
    for cat in CATEGORIES:
        b, a, v = var.get(cat, (0, 0, 0))
        pct     = (a / b * 100) if b else 0
        flag    = " ⚠" if a > b else (" ↑" if pct >= 85 else "")
        lines.append(
            f"  {cat:<22} ${b:>7.2f} ${a:>7.2f} ${v:>+9.2f}  {pct:>5.1f}%{flag}"
        )

    lines += [
        "",
        "TOP SPENDING CATEGORIES",
        "-" * 40,
    ]
    for cat, amt in top_cats:
        budget_amt = analytics.manager.budget.allocations.get(cat, 0)
        lines.append(f"  {cat:<22} ${amt:.2f}  ({amt/budget_amt*100:.0f}% of budget)" if budget_amt else
                     f"  {cat:<22} ${amt:.2f}")

    lines += ["", "ALERTS & WARNINGS", "-" * 40]
    if alerts:
        for alert in alerts:
            lines.append(f"  ⚠ {alert}")
    else:
        lines.append("  ✓ No budget violations this month.")

    # Trend (2-month look-back if available)
    all_months = analytics.all_months()
    if len(all_months) >= 2:
        lines += ["", "MONTH-OVER-MONTH TREND (Top Categories)", "-" * 40]
        prev_month = all_months[-2] if len(all_months) >= 2 else month
        for cat, amt in top_cats[:5]:
            prev_totals = analytics.monthly_totals(prev_month)
            prev_amt    = prev_totals.get(cat, 0.0)
            diff        = amt - prev_amt
            arrow       = "↑" if diff > 0 else ("↓" if diff < 0 else "→")
            lines.append(f"  {cat:<22} {arrow} ${abs(diff):.2f} vs {prev_month}")

    lines += [
        "",
        "RECOMMENDATIONS",
        "-" * 40,
    ]
    over_cats = [(c, b, a) for c, (b, a, v) in var.items() if a > b and b > 0]
    if over_cats:
        for cat, b, a in over_cats[:3]:
            lines.append(f"  • Reduce {cat} spending by ${a-b:.2f} next month.")
    if savings_rate < 10:
        lines.append("  • Savings rate below 10% — consider reviewing subscriptions.")
    if savings_rate >= 20:
        lines.append("  ✓ Great savings rate! Consider investing surplus.")
    lines += ["", sep, "  END OF REPORT", sep]

    report = "\n".join(lines)
    with open(filepath, "w") as f:
        f.write(report)
    print(f"[✓] Report saved → {filepath}")
    return report


# ── Sample Data ────────────────────────────────────────────────────────────────

def seed_sample_expenses(manager: ExpenseManager):
    now   = datetime.now()
    month = now.strftime("%Y-%m")
    prev  = (now - timedelta(days=30)).strftime("%Y-%m")

    expenses = [
        # Current month
        (850.00, "Rent",           "Monthly rent payment",       "E-Transfer", f"{month}-01", True),
        (145.30, "Groceries",      "Weekly grocery shop",        "Debit",       f"{month}-03", False),
        (52.80,  "Groceries",      "Midweek top-up",             "Debit",       f"{month}-10", False),
        (67.50,  "Groceries",      "Weekend groceries",          "Debit",       f"{month}-17", False),
        (45.20,  "Dining Out",     "Dinner with study group",    "Credit",      f"{month}-05", False),
        (12.50,  "Dining Out",     "Lunch near campus",          "Cash",        f"{month}-08", False),
        (78.40,  "Dining Out",     "Birthday dinner",            "Credit",      f"{month}-14", False),
        (35.20,  "Transportation", "Monthly bus pass",           "Debit",       f"{month}-01", True),
        (18.50,  "Transportation", "Rideshare — late class",     "Credit",      f"{month}-09", False),
        (55.00,  "Utilities",      "Electricity bill",           "E-Transfer",  f"{month}-05", True),
        (15.99,  "Subscriptions",  "Spotify",                    "Credit",      f"{month}-01", True),
        (14.99,  "Subscriptions",  "Netflix",                    "Credit",      f"{month}-01", True),
        (12.99,  "Subscriptions",  "ChatGPT Plus",               "Credit",      f"{month}-01", True),
        (120.00, "Books & Supplies","Textbooks — Semester 2",    "Debit",       f"{month}-02", False),
        (22.50,  "Books & Supplies","Lab notebook & pens",       "Cash",        f"{month}-06", False),
        (35.00,  "Entertainment",  "Concert tickets",            "Credit",      f"{month}-12", False),
        (18.00,  "Entertainment",  "Movie + snacks",             "Cash",        f"{month}-19", False),
        (45.00,  "Health",         "Pharmacy — cold medicine",   "Debit",       f"{month}-07", False),
        (25.00,  "Clothing",       "Socks and basics",           "Debit",       f"{month}-15", False),
        (150.00, "Savings",        "Monthly savings transfer",   "E-Transfer",  f"{month}-01", True),
        (8.50,   "Miscellaneous",  "Vending machine",            "Cash",        f"{month}-11", False),
        # Previous month
        (850.00, "Rent",           "Monthly rent payment",       "E-Transfer", f"{prev}-01", True),
        (280.00, "Groceries",      "Monthly groceries total",    "Debit",       f"{prev}-15", False),
        (90.00,  "Dining Out",     "Various dining",             "Credit",      f"{prev}-20", False),
        (35.20,  "Transportation", "Monthly bus pass",           "Debit",       f"{prev}-01", True),
        (50.00,  "Utilities",      "Electricity bill",           "E-Transfer",  f"{prev}-05", True),
        (43.97,  "Subscriptions",  "Streaming services",         "Credit",      f"{prev}-01", True),
        (75.00,  "Books & Supplies","Reference books",           "Debit",       f"{prev}-03", False),
        (60.00,  "Entertainment",  "Various entertainment",      "Credit",      f"{prev}-18", False),
        (150.00, "Savings",        "Monthly savings transfer",   "E-Transfer",  f"{prev}-01", True),
    ]
    for (amt, cat, desc, method, date, recur) in expenses:
        manager.add(amt, cat, desc, method, date, recur)
    print(f"[✓] Seeded {len(expenses)} sample expenses.")


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    print("=" * 60)
    print("  Student Budget & Expense Tracker")
    print("=" * 60)

    budget  = BudgetConfig()
    manager = ExpenseManager(budget)

    # Load existing or seed sample data
    if os.path.exists(DATA_FILE):
        manager.load_csv()
    else:
        seed_sample_expenses(manager)

    manager.save_csv()
    manager.save_budget()

    analytics   = BudgetAnalytics(manager)
    this_month  = datetime.now().strftime("%Y-%m")

    # Show dashboard
    print(f"\n  LIVE DASHBOARD — {this_month}")
    print("  " + "-" * 50)
    total_spent  = analytics.monthly_spend(this_month)
    total_budget = budget.total()
    print(f"  Spent: ${total_spent:.2f} / ${total_budget:.2f}  "
          f"({total_spent/total_budget*100:.1f}%)")
    alerts = analytics.alerts(this_month)
    if alerts:
        print(f"\n  ⚠ {len(alerts)} alert(s):")
        for a in alerts[:5]:
            print(f"    {a}")
    else:
        print("  ✓ All categories within budget.")

    # Generate report
    report = generate_report(analytics, this_month)
    print("\n--- REPORT PREVIEW ---")
    for line in report.split("\n")[:35]:
        print(line)
    print("...\n[Full report saved to budget_report.txt]")


if __name__ == "__main__":
    main()
