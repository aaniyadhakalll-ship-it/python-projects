"""
Change Request & Release Management Simulation
================================================
CR templates with risk ratings and rollback plans modelled on ITIL principles.
Excel SDLC dashboard tracking approval rates, release velocity, and deployment
outcomes with pivot tables.
"""

import csv
import os
import random
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from typing import List, Dict, Optional
from collections import defaultdict

try:
    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.utils import get_column_letter
    EXCEL_AVAILABLE = True
except ImportError:
    EXCEL_AVAILABLE = False
    print("[!] openpyxl not installed. Run: pip install openpyxl")

# ── ITIL Constants ────────────────────────────────────────────────────────────

CR_TYPES       = ["Standard", "Normal", "Emergency", "Minor"]
RISK_LEVELS    = ["Low", "Medium", "High", "Critical"]
CR_STATUSES    = ["Draft","Submitted","Under Review","Approved","Rejected","Implemented","Failed","Rolled Back"]
ENVIRONMENTS   = ["Development","Testing","Staging","Production"]
APPROVAL_ROLES = ["Change Advisory Board", "Senior Manager", "Tech Lead", "Auto-Approved"]

RISK_THRESHOLDS = {
    "Low":      {"approval": "Auto-Approved",           "review_days": 1},
    "Medium":   {"approval": "Tech Lead",               "review_days": 3},
    "High":     {"approval": "Senior Manager",          "review_days": 5},
    "Critical": {"approval": "Change Advisory Board",   "review_days": 7},
}

RELEASE_OUTCOMES = ["Success", "Success", "Success", "Partial Success", "Failed", "Rolled Back"]

DATA_FILE   = "change_requests.csv"
EXCEL_FILE  = "sdlc_dashboard.xlsx"
REPORT_FILE = "cr_report.txt"

FIELDNAMES = [
    "cr_id","title","cr_type","risk_level","status","environment",
    "requestor","approver","approval_role","created_at","approved_at",
    "scheduled_date","implemented_at","outcome","rollback_plan",
    "business_justification","technical_description","post_impl_review"
]

# ── Data Class ────────────────────────────────────────────────────────────────

@dataclass
class ChangeRequest:
    cr_id:                  str
    title:                  str
    cr_type:                str
    risk_level:             str
    status:                 str
    environment:            str
    requestor:              str
    approver:               str
    approval_role:          str
    created_at:             str
    approved_at:            str = ""
    scheduled_date:         str = ""
    implemented_at:         str = ""
    outcome:                str = ""
    rollback_plan:          str = ""
    business_justification: str = ""
    technical_description:  str = ""
    post_impl_review:       str = ""

    @property
    def lead_time_days(self) -> Optional[float]:
        if not self.approved_at or not self.created_at:
            return None
        try:
            created  = datetime.strptime(self.created_at,  "%Y-%m-%d")
            approved = datetime.strptime(self.approved_at, "%Y-%m-%d")
            return (approved - created).days
        except ValueError:
            return None

    def as_dict(self) -> Dict:
        return {
            "cr_id":                  self.cr_id,
            "title":                  self.title,
            "cr_type":                self.cr_type,
            "risk_level":             self.risk_level,
            "status":                 self.status,
            "environment":            self.environment,
            "requestor":              self.requestor,
            "approver":               self.approver,
            "approval_role":          self.approval_role,
            "created_at":             self.created_at,
            "approved_at":            self.approved_at,
            "scheduled_date":         self.scheduled_date,
            "implemented_at":         self.implemented_at,
            "outcome":                self.outcome,
            "rollback_plan":          self.rollback_plan,
            "business_justification": self.business_justification,
            "technical_description":  self.technical_description,
            "post_impl_review":       self.post_impl_review,
        }


# ── Template Generator ────────────────────────────────────────────────────────

def create_cr_template(
    title: str,
    cr_type: str,
    risk_level: str,
    environment: str,
    requestor: str,
    business_justification: str,
    technical_description: str,
    existing_crs: List[ChangeRequest]
) -> ChangeRequest:
    """Create a new Change Request with ITIL-compliant template."""
    cr_id     = f"CR-{len(existing_crs) + 1:04d}"
    now       = datetime.now()
    risk_cfg  = RISK_THRESHOLDS[risk_level]
    scheduled = now + timedelta(days=risk_cfg["review_days"] + 2)

    rollback_plan = (
        f"1. Halt deployment of {title}.\n"
        f"2. Restore {environment} from last known-good snapshot.\n"
        f"3. Verify service health via monitoring dashboard.\n"
        f"4. Notify stakeholders and document incident.\n"
        f"5. Conduct post-mortem within 48 hours."
    )

    return ChangeRequest(
        cr_id                  = cr_id,
        title                  = title,
        cr_type                = cr_type,
        risk_level             = risk_level,
        status                 = "Submitted",
        environment            = environment,
        requestor              = requestor,
        approver               = "",
        approval_role          = risk_cfg["approval"],
        created_at             = now.strftime("%Y-%m-%d"),
        scheduled_date         = scheduled.strftime("%Y-%m-%d"),
        rollback_plan          = rollback_plan,
        business_justification = business_justification,
        technical_description  = technical_description,
    )


# ── CSV Layer ─────────────────────────────────────────────────────────────────

def save_crs(crs: List[ChangeRequest], filepath=DATA_FILE):
    with open(filepath, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
        writer.writeheader()
        writer.writerows([cr.as_dict() for cr in crs])
    print(f"[✓] {len(crs)} change requests saved → {filepath}")


def load_crs(filepath=DATA_FILE) -> List[ChangeRequest]:
    if not os.path.exists(filepath):
        return []
    crs = []
    with open(filepath, newline="") as f:
        for row in csv.DictReader(f):
            crs.append(ChangeRequest(**row))
    return crs


# ── Analytics ─────────────────────────────────────────────────────────────────

def compute_metrics(crs: List[ChangeRequest]) -> Dict:
    total       = len(crs)
    approved    = [cr for cr in crs if cr.status in ("Approved","Implemented","Failed","Rolled Back")]
    rejected    = [cr for cr in crs if cr.status == "Rejected"]
    implemented = [cr for cr in crs if cr.status == "Implemented"]
    failed      = [cr for cr in crs if cr.status in ("Failed","Rolled Back")]

    approval_rate  = len(approved)  / total * 100 if total else 0
    success_rate   = len(implemented) / (len(implemented) + len(failed)) * 100 \
                     if (implemented or failed) else 0
    lead_times     = [cr.lead_time_days for cr in crs if cr.lead_time_days is not None]
    avg_lead_time  = sum(lead_times) / len(lead_times) if lead_times else 0

    by_risk        = defaultdict(int)
    by_type        = defaultdict(int)
    by_env         = defaultdict(int)
    by_outcome     = defaultdict(int)
    by_month       = defaultdict(int)

    for cr in crs:
        by_risk[cr.risk_level]   += 1
        by_type[cr.cr_type]      += 1
        by_env[cr.environment]   += 1
        if cr.outcome:
            by_outcome[cr.outcome] += 1
        month = cr.created_at[:7] if cr.created_at else "Unknown"
        by_month[month]          += 1

    return {
        "total":          total,
        "approved":       len(approved),
        "rejected":       len(rejected),
        "implemented":    len(implemented),
        "failed":         len(failed),
        "approval_rate":  approval_rate,
        "success_rate":   success_rate,
        "avg_lead_time":  avg_lead_time,
        "by_risk":        dict(by_risk),
        "by_type":        dict(by_type),
        "by_env":         dict(by_env),
        "by_outcome":     dict(by_outcome),
        "by_month":       dict(sorted(by_month.items())),
    }


# ── Text Report ───────────────────────────────────────────────────────────────

def generate_text_report(crs: List[ChangeRequest], filepath=REPORT_FILE) -> str:
    m   = compute_metrics(crs)
    sep = "=" * 68
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    lines = [
        sep,
        "  CHANGE REQUEST & RELEASE MANAGEMENT — SDLC REPORT",
        f"  Generated: {now}",
        sep, "",
        "OVERVIEW",
        "-" * 40,
        f"  Total CRs:        {m['total']}",
        f"  Approved:         {m['approved']}",
        f"  Rejected:         {m['rejected']}",
        f"  Implemented:      {m['implemented']}",
        f"  Failed/RolledBack:{m['failed']}",
        f"  Approval Rate:    {m['approval_rate']:.1f}%",
        f"  Deployment Success Rate: {m['success_rate']:.1f}%",
        f"  Avg Lead Time:    {m['avg_lead_time']:.1f} days",
        "",
        "BY RISK LEVEL",
        "-" * 40,
    ]
    for level in RISK_LEVELS:
        count = m["by_risk"].get(level, 0)
        lines.append(f"  {level:<10} {count:>4}")
    lines += ["", "BY CR TYPE", "-" * 40]
    for t in CR_TYPES:
        count = m["by_type"].get(t, 0)
        lines.append(f"  {t:<12} {count:>4}")
    lines += ["", "DEPLOYMENT OUTCOMES", "-" * 40]
    for outcome, count in sorted(m["by_outcome"].items(), key=lambda x: x[1], reverse=True):
        lines.append(f"  {outcome:<20} {count:>4}")
    lines += ["", "MONTHLY CR VOLUME", "-" * 40]
    for month, count in m["by_month"].items():
        bar = "█" * count
        lines.append(f"  {month}  {count:>3}  {bar}")
    lines += ["", "RECENT FAILED/ROLLED BACK DEPLOYMENTS", "-" * 40]
    failed_crs = [cr for cr in crs if cr.status in ("Failed","Rolled Back")][-5:]
    for cr in failed_crs:
        lines.append(f"  {cr.cr_id}  [{cr.risk_level}]  {cr.title[:40]}")
        lines.append(f"           Outcome: {cr.outcome}  |  Env: {cr.environment}")
    if not failed_crs:
        lines.append("  No failures recorded.")
    lines += [
        "",
        "KEY METRICS vs ITIL TARGETS",
        "-" * 40,
        f"  Approval Rate Target: >85%   Actual: {m['approval_rate']:.1f}%"
        + (" ✓" if m['approval_rate'] >= 85 else " ✗"),
        f"  Success Rate Target:  >90%   Actual: {m['success_rate']:.1f}%"
        + (" ✓" if m['success_rate'] >= 90 else " ✗"),
        f"  Avg Lead Time Target: <7 days Actual: {m['avg_lead_time']:.1f} days"
        + (" ✓" if m['avg_lead_time'] <= 7 else " ✗"),
        "", sep, "  END OF REPORT", sep
    ]
    report = "\n".join(lines)
    with open(filepath, "w") as f:
        f.write(report)
    print(f"[✓] Report saved → {filepath}")
    return report


# ── Excel Dashboard ──────────────────────────────────────────────────────────

def build_excel_dashboard(crs: List[ChangeRequest], filepath=EXCEL_FILE):
    if not EXCEL_AVAILABLE:
        print("[!] openpyxl not available — skipping Excel export.")
        return
    wb   = openpyxl.Workbook()
    thin = Side(style="thin")
    brd  = Border(left=thin, right=thin, top=thin, bottom=thin)

    def hdr(ws, row, col, value, color="1F5C99"):
        c = ws.cell(row=row, column=col, value=value)
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor=color)
        c.border = brd
        c.alignment = Alignment(horizontal="center", wrap_text=True)

    risk_colors   = {"Low":"C6EFCE","Medium":"FFEB9C","High":"FFCC99","Critical":"FFC7CE"}
    status_colors = {"Implemented":"C6EFCE","Failed":"FFC7CE","Rolled Back":"FF0000",
                     "Approved":"FFEB9C","Rejected":"FFC7CE","Submitted":"E2EFDA"}

    # ── Sheet 1: All CRs ──
    ws1 = wb.active
    ws1.title = "Change Requests"
    headers   = ["CR ID","Title","Type","Risk","Status","Environment",
                 "Requestor","Approval Role","Created","Scheduled","Outcome","Lead Time (days)"]
    for col, h in enumerate(headers, 1):
        hdr(ws1, 1, col, h)
    for row_i, cr in enumerate(crs, 2):
        vals = [cr.cr_id, cr.title, cr.cr_type, cr.risk_level, cr.status,
                cr.environment, cr.requestor, cr.approval_role,
                cr.created_at, cr.scheduled_date, cr.outcome or "—",
                cr.lead_time_days or "—"]
        for col_i, val in enumerate(vals, 1):
            c = ws1.cell(row=row_i, column=col_i, value=val)
            c.border = brd
            c.alignment = Alignment(horizontal="center")
            if col_i == 4:
                c.fill = PatternFill("solid", fgColor=risk_colors.get(cr.risk_level, "FFFFFF"))
            if col_i == 5:
                c.fill = PatternFill("solid", fgColor=status_colors.get(cr.status, "FFFFFF"))
    for i, w in enumerate([12,35,12,10,14,14,15,22,12,12,16,14], 1):
        ws1.column_dimensions[get_column_letter(i)].width = w

    # ── Sheet 2: Pivot Summary ──
    ws2     = wb.create_sheet("Pivot Risk x Env")
    m       = compute_metrics(crs)
    pivot   = defaultdict(lambda: defaultdict(int))
    for cr in crs:
        pivot[cr.risk_level][cr.environment] += 1

    ws2.cell(row=1, column=1, value="Risk \\ Environment").font = Font(bold=True)
    envs = ENVIRONMENTS
    for col_i, env in enumerate(envs, 2):
        hdr(ws2, 1, col_i, env)
    for row_i, risk in enumerate(RISK_LEVELS, 2):
        ws2.cell(row=row_i, column=1, value=risk)
        ws2.cell(row=row_i, column=1).font  = Font(bold=True)
        ws2.cell(row=row_i, column=1).fill  = PatternFill("solid", fgColor=risk_colors[risk])
        ws2.cell(row=row_i, column=1).border = brd
        for col_i, env in enumerate(envs, 2):
            c = ws2.cell(row=row_i, column=col_i, value=pivot[risk][env])
            c.border = brd
            c.alignment = Alignment(horizontal="center")
    for i in range(1, len(envs)+2):
        ws2.column_dimensions[get_column_letter(i)].width = 16

    # ── Sheet 3: KPI Summary ──
    ws3 = wb.create_sheet("KPI Summary")
    ws3.cell(row=1, column=1, value="SDLC KPI Dashboard").font = Font(bold=True, size=14)
    kpis = [
        ("Total Change Requests",    m["total"],           None),
        ("Approved",                 m["approved"],        None),
        ("Rejected",                 m["rejected"],        None),
        ("Implemented",              m["implemented"],     None),
        ("Failed / Rolled Back",     m["failed"],          None),
        ("Approval Rate (%)",        f"{m['approval_rate']:.1f}%",
         "C6EFCE" if m["approval_rate"] >= 85 else "FFC7CE"),
        ("Deployment Success Rate",  f"{m['success_rate']:.1f}%",
         "C6EFCE" if m["success_rate"] >= 90 else "FFC7CE"),
        ("Avg Lead Time (days)",     f"{m['avg_lead_time']:.1f}",
         "C6EFCE" if m["avg_lead_time"] <= 7 else "FFC7CE"),
    ]
    for row_i, (label, value, color) in enumerate(kpis, 3):
        ws3.cell(row=row_i, column=1, value=label).font = Font(bold=True)
        c = ws3.cell(row=row_i, column=2, value=value)
        c.alignment = Alignment(horizontal="center")
        if color:
            c.fill = PatternFill("solid", fgColor=color)
        c.border = brd
    ws3.column_dimensions["A"].width = 30
    ws3.column_dimensions["B"].width = 16

    wb.save(filepath)
    print(f"[✓] Excel dashboard saved → {filepath}")


# ── Sample Data ────────────────────────────────────────────────────────────────

def generate_sample_crs(n=40) -> List[ChangeRequest]:
    titles = [
        "Deploy microservices auth upgrade to production",
        "Database schema migration — orders table",
        "SSL certificate renewal — customer portal",
        "Emergency hotfix: payment API null pointer exception",
        "Firewall rule update — restrict port 22",
        "Kubernetes cluster version upgrade",
        "Monthly patching cycle — Windows servers",
        "Add read replica to PostgreSQL cluster",
        "Deploy new reporting feature — v2.4.1",
        "Archive inactive user accounts — GDPR",
        "Update API rate limiting thresholds",
        "Rollout feature flags for A/B testing",
        "Enable TLS 1.3 — deprecate TLS 1.0",
        "Migrate data warehouse to new storage tier",
        "Deploy chatbot widget to marketing site",
    ]
    requestors = ["Alice Wong","Bob Patel","Carlos Rivera","Diana Osei","Ethan Nguyen"]
    crs        = []
    now        = datetime.now()

    for i in range(1, n+1):
        risk_level  = random.choice(RISK_LEVELS)
        cr_type     = random.choice(CR_TYPES)
        status      = random.choice(CR_STATUSES)
        environment = random.choice(ENVIRONMENTS)
        created     = now - timedelta(days=random.randint(1,90))
        approved    = created + timedelta(days=RISK_THRESHOLDS[risk_level]["review_days"])
        implemented = approved + timedelta(days=random.randint(1,5))
        outcome     = random.choice(RELEASE_OUTCOMES) if status in ("Implemented","Failed","Rolled Back") else ""

        cr = ChangeRequest(
            cr_id                  = f"CR-{i:04d}",
            title                  = random.choice(titles),
            cr_type                = cr_type,
            risk_level             = risk_level,
            status                 = status,
            environment            = environment,
            requestor              = random.choice(requestors),
            approver               = random.choice(requestors),
            approval_role          = RISK_THRESHOLDS[risk_level]["approval"],
            created_at             = created.strftime("%Y-%m-%d"),
            approved_at            = approved.strftime("%Y-%m-%d") if status not in ("Draft","Submitted") else "",
            scheduled_date         = (created + timedelta(days=RISK_THRESHOLDS[risk_level]["review_days"]+2)).strftime("%Y-%m-%d"),
            implemented_at         = implemented.strftime("%Y-%m-%d") if status in ("Implemented","Failed","Rolled Back") else "",
            outcome                = outcome,
            rollback_plan          = f"Restore {environment} from last known-good snapshot and verify health.",
            business_justification = f"Required for operational continuity and compliance in {environment}.",
            technical_description  = f"Applies changes to {environment} environment. Risk assessed as {risk_level}.",
            post_impl_review       = "Completed — no residual issues." if status == "Implemented" else "",
        )
        crs.append(cr)
    return crs


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    print("=" * 60)
    print("  Change Request & Release Management Simulation")
    print("=" * 60)

    crs = generate_sample_crs(40)

    # Demo: create a new CR using template
    new_cr = create_cr_template(
        title                  = "Deploy OAuth2 SSO integration to production",
        cr_type                = "Normal",
        risk_level             = "High",
        environment            = "Production",
        requestor              = "Diana Osei",
        business_justification = "Enable single sign-on for 2,000 enterprise users.",
        technical_description  = "Update auth service, configure SAML metadata, test with 50 pilot users.",
        existing_crs           = crs,
    )
    crs.append(new_cr)
    print(f"[✓] Created {new_cr.cr_id} — approval required by: {new_cr.approval_role}")
    print(f"    Rollback plan preview: {new_cr.rollback_plan[:60]}...")

    save_crs(crs)
    report = generate_text_report(crs)
    print("\n--- REPORT PREVIEW ---")
    for line in report.split("\n")[:30]:
        print(line)
    build_excel_dashboard(crs)
    print("\n[✓] All outputs generated.")


if __name__ == "__main__":
    main()
