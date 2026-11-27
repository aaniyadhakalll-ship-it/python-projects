"""
Engineering Lab Report Auto-Formatter
=======================================
Parses raw CSV experiment data and auto-generates structured report sections
with unit conversions, calculations, and formatted tables — configurable
across physics, chemistry, and engineering labs.
"""

import csv
import os
import math
from typing import List, Dict, Optional, Callable
from dataclasses import dataclass, field
from datetime import datetime

# ── Unit Conversion Registry ─────────────────────────────────────────────────

CONVERSIONS: Dict[str, Dict[str, Callable]] = {
    # Temperature
    "C_to_K":   lambda x: x + 273.15,
    "K_to_C":   lambda x: x - 273.15,
    "C_to_F":   lambda x: x * 9/5 + 32,
    "F_to_C":   lambda x: (x - 32) * 5/9,
    # Length
    "m_to_cm":  lambda x: x * 100,
    "cm_to_m":  lambda x: x / 100,
    "m_to_ft":  lambda x: x * 3.28084,
    "ft_to_m":  lambda x: x / 3.28084,
    "m_to_in":  lambda x: x * 39.3701,
    # Mass
    "kg_to_g":  lambda x: x * 1000,
    "g_to_kg":  lambda x: x / 1000,
    "kg_to_lb": lambda x: x * 2.20462,
    "lb_to_kg": lambda x: x / 2.20462,
    # Pressure
    "Pa_to_kPa":  lambda x: x / 1000,
    "kPa_to_Pa":  lambda x: x * 1000,
    "atm_to_Pa":  lambda x: x * 101325,
    "Pa_to_atm":  lambda x: x / 101325,
    # Energy
    "J_to_kJ":    lambda x: x / 1000,
    "kJ_to_J":    lambda x: x * 1000,
    "cal_to_J":   lambda x: x * 4.184,
    "J_to_cal":   lambda x: x / 4.184,
    # Velocity
    "ms_to_kmh":  lambda x: x * 3.6,
    "kmh_to_ms":  lambda x: x / 3.6,
}

def convert(value: float, conversion_key: str) -> float:
    fn = CONVERSIONS.get(conversion_key)
    if fn is None:
        raise ValueError(f"Unknown conversion: {conversion_key}")
    return fn(value)


# ── Statistical Utilities ─────────────────────────────────────────────────────

def mean(data: List[float]) -> float:
    return sum(data) / len(data) if data else 0.0

def std_dev(data: List[float]) -> float:
    if len(data) < 2:
        return 0.0
    m = mean(data)
    return math.sqrt(sum((x - m)**2 for x in data) / (len(data) - 1))

def percent_error(experimental: float, theoretical: float) -> float:
    if theoretical == 0:
        return float("inf")
    return abs((experimental - theoretical) / theoretical) * 100

def linear_regression(x: List[float], y: List[float]):
    """Return (slope, intercept, r_squared)."""
    n = len(x)
    if n < 2:
        return 0, 0, 0
    sum_x  = sum(x)
    sum_y  = sum(y)
    sum_xy = sum(xi * yi for xi, yi in zip(x, y))
    sum_x2 = sum(xi**2 for xi in x)
    denom  = n * sum_x2 - sum_x**2
    if denom == 0:
        return 0, 0, 0
    slope     = (n * sum_xy - sum_x * sum_y) / denom
    intercept = (sum_y - slope * sum_x) / n
    y_mean    = mean(y)
    ss_tot    = sum((yi - y_mean)**2 for yi in y)
    y_pred    = [slope * xi + intercept for xi in x]
    ss_res    = sum((yi - yp)**2 for yi, yp in zip(y, y_pred))
    r_sq      = 1 - ss_res / ss_tot if ss_tot != 0 else 1.0
    return slope, intercept, r_sq


# ── Data Structures ───────────────────────────────────────────────────────────

@dataclass
class Measurement:
    trial:   int
    raw:     Dict[str, float]
    derived: Dict[str, float] = field(default_factory=dict)
    notes:   str = ""


@dataclass
class ExperimentConfig:
    lab_type:    str          # "physics" | "chemistry" | "engineering"
    title:       str
    student:     str
    partner:     str
    course:      str
    date:        str
    objective:   str
    theory:      str
    columns:     List[str]    # raw CSV column names
    units:       Dict[str, str]  # column → unit string
    conversions: Dict[str, str]  # column → conversion key (optional)
    derived_formulas: Dict[str, Callable] = field(default_factory=dict)


@dataclass
class LabReport:
    config:       ExperimentConfig
    measurements: List[Measurement] = field(default_factory=list)

    def column_values(self, col: str) -> List[float]:
        return [m.raw.get(col, 0.0) for m in self.measurements]

    def derived_values(self, col: str) -> List[float]:
        return [m.derived.get(col, 0.0) for m in self.measurements]

    def compute_derived(self):
        for m in self.measurements:
            for name, fn in self.config.derived_formulas.items():
                try:
                    m.derived[name] = round(fn(m.raw), 4)
                except Exception:
                    m.derived[name] = float("nan")

    def apply_conversions(self):
        for m in self.measurements:
            for col, conv_key in self.config.conversions.items():
                if col in m.raw:
                    m.raw[f"{col}_converted"] = round(convert(m.raw[col], conv_key), 4)

    def statistics(self) -> Dict[str, Dict[str, float]]:
        stats = {}
        all_cols = self.config.columns + list(
            (self.measurements[0].derived.keys() if self.measurements else [])
        )
        for col in all_cols:
            vals = self.column_values(col)
            if not vals or all(v == 0 for v in vals):
                continue
            stats[col] = {
                "mean":    round(mean(vals), 4),
                "std_dev": round(std_dev(vals), 4),
                "min":     round(min(vals), 4),
                "max":     round(max(vals), 4),
                "range":   round(max(vals) - min(vals), 4),
            }
        return stats


# ── CSV Parser ────────────────────────────────────────────────────────────────

def parse_csv(filepath: str, config: ExperimentConfig) -> LabReport:
    report = LabReport(config=config)
    with open(filepath, newline="") as f:
        reader = csv.DictReader(f)
        for i, row in enumerate(reader, 1):
            raw = {}
            for col in config.columns:
                try:
                    raw[col] = float(row.get(col, 0))
                except (ValueError, TypeError):
                    raw[col] = 0.0
            notes = row.get("notes", "")
            report.measurements.append(Measurement(trial=i, raw=raw, notes=notes))
    report.apply_conversions()
    report.compute_derived()
    return report


# ── Report Writer ─────────────────────────────────────────────────────────────

class ReportWriter:
    def __init__(self, report: LabReport):
        self.report = report
        self.lines  = []

    def _line(self, text=""):
        self.lines.append(text)

    def _sep(self, char="=", width=68):
        self.lines.append(char * width)

    def _table(self, headers: List[str], rows: List[List]):
        col_widths = [max(len(str(h)), max((len(str(r[i])) for r in rows), default=0))
                      for i, h in enumerate(headers)]
        fmt = "  " + "  ".join(f"{{:<{w}}}" for w in col_widths)
        self._line(fmt.format(*headers))
        self._line("  " + "  ".join("-" * w for w in col_widths))
        for row in rows:
            self._line(fmt.format(*[str(v) for v in row]))

    def build(self) -> str:
        cfg   = self.report.config
        stats = self.report.statistics()

        self._sep()
        self._line(f"  LAB REPORT — {cfg.title.upper()}")
        self._line(f"  {cfg.lab_type.upper()} LABORATORY")
        self._sep()
        self._line()

        # Header
        self._line("EXPERIMENT DETAILS")
        self._line("-" * 40)
        self._line(f"  Student:   {cfg.student}")
        self._line(f"  Partner:   {cfg.partner}")
        self._line(f"  Course:    {cfg.course}")
        self._line(f"  Date:      {cfg.date}")
        self._line()

        # Objective & Theory
        self._line("OBJECTIVE")
        self._line("-" * 40)
        for para in cfg.objective.split("\n"):
            self._line(f"  {para}")
        self._line()
        self._line("THEORETICAL BACKGROUND")
        self._line("-" * 40)
        for para in cfg.theory.split("\n"):
            self._line(f"  {para}")
        self._line()

        # Raw Data Table
        self._line("RAW DATA TABLE")
        self._line("-" * 40)
        headers = ["Trial"] + [f"{c} ({cfg.units.get(c,'?')})" for c in cfg.columns]
        rows    = [
            [m.trial] + [round(m.raw.get(c, 0), 3) for c in cfg.columns]
            for m in self.report.measurements
        ]
        self._table(headers, rows)
        self._line()

        # Derived / Calculated Quantities
        if self.report.measurements and self.report.measurements[0].derived:
            self._line("CALCULATED QUANTITIES")
            self._line("-" * 40)
            derived_cols = list(self.report.measurements[0].derived.keys())
            headers      = ["Trial"] + derived_cols
            rows         = [
                [m.trial] + [round(m.derived.get(c, 0), 4) for c in derived_cols]
                for m in self.report.measurements
            ]
            self._table(headers, rows)
            self._line()

        # Unit Conversions
        conv_cols = [f"{c}_converted" for c in cfg.conversions]
        if any(conv_cols):
            self._line("UNIT CONVERSIONS")
            self._line("-" * 40)
            conv_headers = ["Trial"] + [f"{c} (converted)" for c in cfg.conversions]
            conv_rows    = []
            for m in self.report.measurements:
                row = [m.trial]
                for col in cfg.conversions:
                    row.append(round(m.raw.get(f"{col}_converted", 0), 4))
                conv_rows.append(row)
            self._table(conv_headers, conv_rows)
            self._line()

        # Statistics
        self._line("STATISTICAL ANALYSIS")
        self._line("-" * 40)
        for col, s in stats.items():
            unit = cfg.units.get(col, "")
            self._line(f"  {col} ({unit})")
            self._line(f"    Mean:    {s['mean']}")
            self._line(f"    Std Dev: {s['std_dev']}")
            self._line(f"    Min:     {s['min']}   Max: {s['max']}")
        self._line()

        # Linear Regression (if ≥2 columns)
        cols = cfg.columns
        if len(cols) >= 2:
            x_vals = self.report.column_values(cols[0])
            y_vals = self.report.column_values(cols[1])
            slope, intercept, r_sq = linear_regression(x_vals, y_vals)
            self._line("LINEAR REGRESSION")
            self._line("-" * 40)
            self._line(f"  X-axis: {cols[0]} ({cfg.units.get(cols[0],'?')})")
            self._line(f"  Y-axis: {cols[1]} ({cfg.units.get(cols[1],'?')})")
            self._line(f"  Slope:     {slope:.4f}")
            self._line(f"  Intercept: {intercept:.4f}")
            self._line(f"  R²:        {r_sq:.4f}")
            quality = "Excellent" if r_sq > 0.99 else "Good" if r_sq > 0.95 else "Moderate" if r_sq > 0.80 else "Poor"
            self._line(f"  Fit Quality: {quality}")
            self._line()

        self._sep()
        self._line("  END OF REPORT")
        self._sep()

        return "\n".join(self.lines)


# ── Sample Data Generators ───────────────────────────────────────────────────

def generate_physics_csv(filepath="physics_data.csv"):
    """Free-fall experiment: time vs displacement."""
    import random
    rows = [{"time_s": round(i * 0.1, 1),
             "displacement_m": round(0.5 * 9.81 * (i*0.1)**2 + random.uniform(-0.02, 0.02), 4),
             "velocity_ms": round(9.81 * (i*0.1) + random.uniform(-0.1, 0.1), 4),
             "notes": ""} for i in range(1, 11)]
    with open(filepath, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["time_s","displacement_m","velocity_ms","notes"])
        writer.writeheader()
        writer.writerows(rows)

def generate_chemistry_csv(filepath="chemistry_data.csv"):
    """Reaction rate vs temperature experiment."""
    import random
    rows = []
    for i, temp in enumerate([20,25,30,35,40,45,50,55,60,65]):
        rate = 0.01 * math.exp(0.05 * temp) + random.uniform(-0.02, 0.02)
        rows.append({"temperature_C": temp,
                     "reaction_rate": round(max(rate, 0), 5),
                     "concentration_M": round(0.5 - i*0.02, 3),
                     "notes": ""})
    with open(filepath, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["temperature_C","reaction_rate","concentration_M","notes"])
        writer.writeheader()
        writer.writerows(rows)

def generate_engineering_csv(filepath="engineering_data.csv"):
    """Tensile test: stress vs strain."""
    import random
    rows = []
    for i in range(1, 11):
        strain = i * 0.002
        stress = 200000 * strain + random.uniform(-500, 500)   # MPa × strain
        rows.append({"strain": round(strain, 4),
                     "stress_Pa": round(stress, 2),
                     "load_N": round(stress * 0.0001, 4),
                     "notes": ""})
    with open(filepath, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["strain","stress_Pa","load_N","notes"])
        writer.writeheader()
        writer.writerows(rows)


# ── Lab Configs ───────────────────────────────────────────────────────────────

PHYSICS_CONFIG = ExperimentConfig(
    lab_type  = "physics",
    title     = "Free-Fall Motion Analysis",
    student   = "Jordan Blake",
    partner   = "Priya Sharma",
    course    = "PHYS 201 — Classical Mechanics",
    date      = datetime.now().strftime("%Y-%m-%d"),
    objective = "Measure the acceleration due to gravity by analysing free-fall displacement\n"
                "data. Compare experimental value to theoretical g = 9.81 m/s².",
    theory    = "Under free-fall, displacement s = ½gt². By plotting s vs t², slope = ½g.\n"
                "Velocity at any time t: v = gt.",
    columns   = ["time_s", "displacement_m", "velocity_ms"],
    units     = {"time_s":"s", "displacement_m":"m", "velocity_ms":"m/s"},
    conversions = {"displacement_m": "m_to_cm"},
    derived_formulas = {
        "accel_ms2":  lambda r: round(r["velocity_ms"] / r["time_s"], 4) if r["time_s"] else 0,
        "KE_J_per_kg": lambda r: round(0.5 * r["velocity_ms"]**2, 4),
    }
)

CHEMISTRY_CONFIG = ExperimentConfig(
    lab_type  = "chemistry",
    title     = "Arrhenius Equation — Reaction Rate vs Temperature",
    student   = "Morgan Li",
    partner   = "Amir Hassan",
    course    = "CHEM 301 — Physical Chemistry",
    date      = datetime.now().strftime("%Y-%m-%d"),
    objective = "Determine the relationship between temperature and reaction rate constant.\n"
                "Apply Arrhenius equation to estimate activation energy Ea.",
    theory    = "Arrhenius equation: k = A × exp(−Ea/RT). Plotting ln(k) vs 1/T yields\n"
                "slope = −Ea/R, allowing calculation of activation energy.",
    columns   = ["temperature_C", "reaction_rate", "concentration_M"],
    units     = {"temperature_C":"°C", "reaction_rate":"mol/L·s", "concentration_M":"M"},
    conversions = {"temperature_C": "C_to_K"},
    derived_formulas = {
        "ln_rate":     lambda r: round(math.log(r["reaction_rate"]) if r["reaction_rate"] > 0 else 0, 5),
        "inv_temp_K":  lambda r: round(1 / (r["temperature_C"] + 273.15), 6),
    }
)

ENGINEERING_CONFIG = ExperimentConfig(
    lab_type  = "engineering",
    title     = "Tensile Stress-Strain Analysis — Steel Sample",
    student   = "Samira Okonkwo",
    partner   = "Tom Fischer",
    course    = "ENGR 302 — Materials Science",
    date      = datetime.now().strftime("%Y-%m-%d"),
    objective = "Construct stress-strain curve for a steel specimen to determine\n"
                "Young's modulus (E) and identify elastic behaviour region.",
    theory    = "Hooke's Law: σ = E × ε in the elastic region, where σ = stress (Pa),\n"
                "ε = strain (dimensionless). Slope of linear region = E.",
    columns   = ["strain", "stress_Pa", "load_N"],
    units     = {"strain":"—", "stress_Pa":"Pa", "load_N":"N"},
    conversions = {"stress_Pa": "Pa_to_kPa"},
    derived_formulas = {
        "youngs_modulus_estimate": lambda r: round(r["stress_Pa"] / r["strain"], 0) if r["strain"] else 0,
    }
)


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    print("=" * 60)
    print("  Engineering Lab Report Auto-Formatter")
    print("=" * 60)

    labs = [
        ("physics_data.csv",     generate_physics_csv,     PHYSICS_CONFIG,     "report_physics.txt"),
        ("chemistry_data.csv",   generate_chemistry_csv,   CHEMISTRY_CONFIG,   "report_chemistry.txt"),
        ("engineering_data.csv", generate_engineering_csv, ENGINEERING_CONFIG, "report_engineering.txt"),
    ]

    for csv_file, gen_fn, config, out_file in labs:
        print(f"\n[→] Generating: {config.title}")
        gen_fn(csv_file)
        report_obj = parse_csv(csv_file, config)
        writer     = ReportWriter(report_obj)
        report_txt = writer.build()
        with open(out_file, "w") as f:
            f.write(report_txt)
        print(f"[✓] Report saved → {out_file}")
        # Preview first section
        for line in report_txt.split("\n")[:12]:
            print(line)
        print("...")

    print("\n[✓] All 3 lab reports generated.")


if __name__ == "__main__":
    main()
