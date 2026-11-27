"""
Medical Technology Usability Tracker
=====================================
Evaluation framework scoring device prototypes across ergonomics,
learnability, and failure recovery. Generates ranked comparison
and gap analysis reports using OOP architecture and weighted criteria.
"""

import csv
import os
from dataclasses import dataclass, field
from typing import List, Dict, Optional
from datetime import datetime

try:
    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.utils import get_column_letter
    EXCEL_AVAILABLE = True
except ImportError:
    EXCEL_AVAILABLE = False
    print("[!] openpyxl not installed. Excel output disabled. Run: pip install openpyxl")

# ── Evaluation Criteria ───────────────────────────────────────────────────────

CRITERIA_WEIGHTS: Dict[str, float] = {
    "ergonomics":          0.20,
    "learnability":        0.20,
    "failure_recovery":    0.20,
    "user_satisfaction":   0.15,
    "task_completion":     0.15,
    "error_rate":          0.10,  # lower is better — inverted
}

SCORE_SCALE = (1, 10)   # min, max

BENCHMARK_SCORES: Dict[str, float] = {
    "ergonomics":        7.5,
    "learnability":      7.0,
    "failure_recovery":  7.0,
    "user_satisfaction": 7.5,
    "task_completion":   8.0,
    "error_rate":        4.0,   # benchmark: low error rate
}

# ── Data Classes ──────────────────────────────────────────────────────────────

@dataclass
class EvaluationScore:
    ergonomics:        float = 0.0
    learnability:      float = 0.0
    failure_recovery:  float = 0.0
    user_satisfaction: float = 0.0
    task_completion:   float = 0.0
    error_rate:        float = 0.0  # raw score; inverted in weighting

    def as_dict(self) -> Dict[str, float]:
        return {
            "ergonomics":        self.ergonomics,
            "learnability":      self.learnability,
            "failure_recovery":  self.failure_recovery,
            "user_satisfaction": self.user_satisfaction,
            "task_completion":   self.task_completion,
            "error_rate":        self.error_rate,
        }

    def validate(self):
        for k, v in self.as_dict().items():
            if not (SCORE_SCALE[0] <= v <= SCORE_SCALE[1]):
                raise ValueError(f"Score '{k}' = {v} is out of range {SCORE_SCALE}.")


@dataclass
class DevicePrototype:
    device_id:    str
    name:         str
    manufacturer: str
    category:     str
    evaluator:    str
    eval_date:    str
    notes:        str
    scores:       EvaluationScore = field(default_factory=EvaluationScore)

    def weighted_score(self) -> float:
        """Compute composite weighted score. Error rate is inverted."""
        raw = self.scores.as_dict()
        total = 0.0
        for criterion, weight in CRITERIA_WEIGHTS.items():
            val = raw[criterion]
            if criterion == "error_rate":
                val = SCORE_SCALE[1] - val + SCORE_SCALE[0]  # invert
            total += val * weight
        return round(total, 2)

    def grade(self) -> str:
        ws = self.weighted_score()
        if ws >= 8.5: return "A"
        if ws >= 7.5: return "B"
        if ws >= 6.5: return "C"
        if ws >= 5.5: return "D"
        return "F"

    def gap_analysis(self) -> Dict[str, float]:
        """Return per-criterion gap vs benchmark (positive = above benchmark)."""
        gaps = {}
        for k, benchmark in BENCHMARK_SCORES.items():
            device_score = self.scores.as_dict()[k]
            gaps[k] = round(device_score - benchmark, 2)
        return gaps


# ── Repository ────────────────────────────────────────────────────────────────

class DeviceRepository:
    def __init__(self):
        self.devices: List[DevicePrototype] = []

    def add(self, device: DevicePrototype):
        device.scores.validate()
        self.devices.append(device)

    def get(self, device_id: str) -> Optional[DevicePrototype]:
        return next((d for d in self.devices if d.device_id == device_id), None)

    def ranked(self) -> List[DevicePrototype]:
        return sorted(self.devices, key=lambda d: d.weighted_score(), reverse=True)

    def to_csv(self, filepath="device_evaluations.csv"):
        rows = []
        for d in self.devices:
            row = {
                "device_id":    d.device_id,
                "name":         d.name,
                "manufacturer": d.manufacturer,
                "category":     d.category,
                "evaluator":    d.evaluator,
                "eval_date":    d.eval_date,
                "notes":        d.notes,
                "weighted_score": d.weighted_score(),
                "grade":        d.grade(),
            }
            row.update(d.scores.as_dict())
            rows.append(row)
        if rows:
            with open(filepath, "w", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=rows[0].keys())
                writer.writeheader()
                writer.writerows(rows)
            print(f"[✓] CSV saved → {filepath}")

    def from_csv(self, filepath="device_evaluations.csv"):
        if not os.path.exists(filepath):
            return
        with open(filepath, newline="") as f:
            for row in csv.DictReader(f):
                scores = EvaluationScore(
                    ergonomics        = float(row["ergonomics"]),
                    learnability      = float(row["learnability"]),
                    failure_recovery  = float(row["failure_recovery"]),
                    user_satisfaction = float(row["user_satisfaction"]),
                    task_completion   = float(row["task_completion"]),
                    error_rate        = float(row["error_rate"]),
                )
                device = DevicePrototype(
                    device_id    = row["device_id"],
                    name         = row["name"],
                    manufacturer = row["manufacturer"],
                    category     = row["category"],
                    evaluator    = row["evaluator"],
                    eval_date    = row["eval_date"],
                    notes        = row["notes"],
                    scores       = scores,
                )
                self.devices.append(device)
        print(f"[✓] Loaded {len(self.devices)} devices from {filepath}")


# ── Report Generator ─────────────────────────────────────────────────────────

class ReportGenerator:
    def __init__(self, repo: DeviceRepository):
        self.repo = repo

    def text_report(self) -> str:
        ranked = self.repo.ranked()
        sep    = "=" * 70
        lines  = [
            sep,
            "  MEDICAL TECHNOLOGY USABILITY EVALUATION — RANKED REPORT",
            f"  Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}",
            sep, "",
            "DEVICE RANKINGS (composite weighted score)",
            "-" * 50,
            f"  {'Rank':<5} {'Device':<28} {'Manufacturer':<18} {'Score':>6} {'Grade'}",
            "-" * 50,
        ]
        for rank, device in enumerate(ranked, 1):
            lines.append(
                f"  {rank:<5} {device.name[:27]:<28} {device.manufacturer[:17]:<18} "
                f"{device.weighted_score():>6.2f}  {device.grade()}"
            )
        lines += ["", "GAP ANALYSIS vs BENCHMARK", "-" * 50]
        for device in ranked:
            lines.append(f"\n  {device.name} (Score: {device.weighted_score()})")
            for criterion, gap in device.gap_analysis().items():
                symbol = "▲" if gap >= 0 else "▼"
                lines.append(f"    {criterion:<22} {symbol} {abs(gap):.2f}")
        lines += ["", "CRITICAL GAPS (below benchmark by >1.5 pts)", "-" * 50]
        for device in ranked:
            for criterion, gap in device.gap_analysis().items():
                if gap < -1.5:
                    lines.append(f"  ⚠ {device.name[:25]:<25} — {criterion} is {abs(gap):.1f} pts below benchmark")
        lines += ["", sep, "  END OF REPORT", sep]
        return "\n".join(lines)

    def excel_report(self, filepath="usability_report.xlsx"):
        if not EXCEL_AVAILABLE:
            print("[!] openpyxl not available — skipping Excel export.")
            return
        wb   = openpyxl.Workbook()
        # ── Sheet 1: Rankings ──
        ws1  = wb.active
        ws1.title = "Device Rankings"
        header_fill = PatternFill("solid", fgColor="1F5C99")
        header_font = Font(bold=True, color="FFFFFF")
        thin         = Side(style="thin")
        border       = Border(left=thin, right=thin, top=thin, bottom=thin)

        headers = ["Rank", "Device", "Manufacturer", "Category", "Evaluator",
                   "Eval Date", "Weighted Score", "Grade"] + list(CRITERIA_WEIGHTS.keys())
        for col, h in enumerate(headers, 1):
            cell = ws1.cell(row=1, column=col, value=h)
            cell.font   = header_font
            cell.fill   = header_fill
            cell.border = border
            cell.alignment = Alignment(horizontal="center")

        grade_colors = {"A": "C6EFCE", "B": "FFEB9C", "C": "FFCC99", "D": "FFC7CE", "F": "FF0000"}
        for rank, device in enumerate(self.repo.ranked(), 1):
            row_data = [
                rank, device.name, device.manufacturer, device.category,
                device.evaluator, device.eval_date,
                device.weighted_score(), device.grade()
            ] + [device.scores.as_dict()[c] for c in CRITERIA_WEIGHTS]
            for col, val in enumerate(row_data, 1):
                cell = ws1.cell(row=rank+1, column=col, value=val)
                cell.border = border
                cell.alignment = Alignment(horizontal="center")
                if col == 8:  # grade column
                    cell.fill = PatternFill("solid", fgColor=grade_colors.get(device.grade(), "FFFFFF"))

        for col in range(1, len(headers)+1):
            ws1.column_dimensions[get_column_letter(col)].width = 18

        # ── Sheet 2: Gap Analysis ──
        ws2 = wb.create_sheet("Gap Analysis")
        gap_headers = ["Device", "Manufacturer"] + list(BENCHMARK_SCORES.keys()) + ["Overall Gap"]
        for col, h in enumerate(gap_headers, 1):
            cell = ws2.cell(row=1, column=col, value=h)
            cell.font   = header_font
            cell.fill   = header_fill
            cell.border = border
            cell.alignment = Alignment(horizontal="center")

        for row_idx, device in enumerate(self.repo.ranked(), 2):
            gaps     = device.gap_analysis()
            row_data = [device.name, device.manufacturer] + \
                       [gaps[c] for c in BENCHMARK_SCORES] + \
                       [round(sum(gaps.values()) / len(gaps), 2)]
            for col, val in enumerate(row_data, 1):
                cell = ws2.cell(row=row_idx, column=col, value=val)
                cell.border = border
                cell.alignment = Alignment(horizontal="center")
                if col > 2 and isinstance(val, float):
                    cell.fill = PatternFill(
                        "solid",
                        fgColor="C6EFCE" if val >= 0 else "FFC7CE"
                    )
        for col in range(1, len(gap_headers)+1):
            ws2.column_dimensions[get_column_letter(col)].width = 18

        wb.save(filepath)
        print(f"[✓] Excel report saved → {filepath}")


# ── Sample Data ────────────────────────────────────────────────────────────────

def seed_sample_data() -> DeviceRepository:
    repo    = DeviceRepository()
    samples = [
        ("DEV-001", "InfuSmart Pro",    "MedTech Corp",    "Infusion Pump",
         "Dr. Chen",  8.5, 7.8, 8.2, 8.0, 9.0, 3.0),
        ("DEV-002", "VitalScan 3",      "BioSystems Ltd",  "Patient Monitor",
         "Dr. Osei",  7.0, 8.5, 6.5, 7.5, 8.0, 4.5),
        ("DEV-003", "NeedlePro 200",    "SurgiTech",       "Injection Device",
         "Dr. Patel", 6.5, 6.0, 5.5, 6.5, 7.0, 5.5),
        ("DEV-004", "RespiCare X",      "AereMed",         "Respiratory",
         "Dr. Wong",  8.0, 7.5, 7.8, 8.5, 8.2, 3.5),
        ("DEV-005", "DiaCheck Elite",   "GlucoSense",      "Diagnostic",
         "Dr. Nguyen",9.0, 9.2, 8.8, 9.0, 9.5, 2.0),
    ]
    for s in samples:
        device = DevicePrototype(
            device_id=s[0], name=s[1], manufacturer=s[2], category=s[3],
            evaluator=s[4], eval_date="2025-10-15", notes="Prototype evaluation v1",
            scores=EvaluationScore(
                ergonomics=s[5], learnability=s[6], failure_recovery=s[7],
                user_satisfaction=s[8], task_completion=s[9], error_rate=s[10]
            )
        )
        repo.add(device)
    return repo


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    print("=" * 60)
    print("  Medical Technology Usability Tracker")
    print("=" * 60)

    repo = seed_sample_data()
    repo.to_csv("device_evaluations.csv")

    reporter = ReportGenerator(repo)
    report   = reporter.text_report()

    with open("usability_report.txt", "w") as f:
        f.write(report)
    print(report)

    reporter.excel_report("usability_report.xlsx")
    print("\n[✓] All outputs generated.")


if __name__ == "__main__":
    main()
