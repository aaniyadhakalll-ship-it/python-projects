"""
Access Management & Compliance Audit System
=============================================
RBAC auditing logic for 40 mock users simulating enterprise IAM governance.
Generates monthly compliance reports flagging access violations, orphaned
accounts, and policy mismatches.
"""

import csv
import os
import random
from datetime import datetime, timedelta
from collections import defaultdict
from dataclasses import dataclass, field
from typing import List, Dict, Set, Optional

# ── Role Definitions ──────────────────────────────────────────────────────────

ROLES: Dict[str, Dict] = {
    "admin": {
        "description": "Full system access",
        "permissions": {"read", "write", "delete", "admin", "audit", "user_mgmt"},
        "max_users":   3,
    },
    "manager": {
        "description": "Department-level access",
        "permissions": {"read", "write", "approve", "report"},
        "max_users":   8,
    },
    "analyst": {
        "description": "Read and report access",
        "permissions": {"read", "report", "export"},
        "max_users":   15,
    },
    "developer": {
        "description": "Dev environment access",
        "permissions": {"read", "write", "deploy_dev", "git_access"},
        "max_users":   10,
    },
    "auditor": {
        "description": "Audit-only access",
        "permissions": {"read", "audit"},
        "max_users":   4,
    },
    "readonly": {
        "description": "View-only access",
        "permissions": {"read"},
        "max_users":   20,
    },
}

DEPARTMENTS     = ["IT", "Finance", "HR", "Legal", "Engineering", "Marketing", "Operations"]
POLICY_RULES    = {
    "no_admin_in_finance":  "Finance users must not have admin role",
    "mfa_required_admin":   "Admin accounts must have MFA enabled",
    "max_inactive_days":    "Accounts inactive >90 days must be reviewed",
    "no_dual_sensitive":    "Users may not hold both admin and auditor roles",
    "password_age_max":     "Password must be changed within 180 days",
    "no_orphaned_accounts": "All accounts must have an active manager",
}

OUTPUT_FILES = {
    "users":  "users.csv",
    "report": "compliance_report.txt",
    "log":    "audit_log.csv",
}

# ── Data Classes ──────────────────────────────────────────────────────────────

@dataclass
class User:
    user_id:       str
    username:      str
    full_name:     str
    email:         str
    department:    str
    roles:         List[str] = field(default_factory=list)
    is_active:     bool      = True
    mfa_enabled:   bool      = False
    manager_id:    Optional[str] = None
    created_at:    str       = ""
    last_login:    str       = ""
    password_age:  int       = 0    # days
    notes:         str       = ""

    def permissions(self) -> Set[str]:
        perms = set()
        for role in self.roles:
            if role in ROLES:
                perms |= ROLES[role]["permissions"]
        return perms

    def days_inactive(self) -> int:
        if not self.last_login:
            return 9999
        try:
            last = datetime.strptime(self.last_login, "%Y-%m-%d")
            return (datetime.now() - last).days
        except ValueError:
            return 9999


# ── Audit Engine ──────────────────────────────────────────────────────────────

class AuditEngine:
    def __init__(self, users: List[User]):
        self.users      = users
        self.violations: List[Dict] = []
        self.log:        List[Dict] = []

    def _flag(self, user: User, rule: str, severity: str, detail: str):
        self.violations.append({
            "user_id":   user.user_id,
            "username":  user.username,
            "rule":      rule,
            "severity":  severity,
            "detail":    detail,
            "flagged_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        })

    def run_all_checks(self):
        self.violations.clear()
        active_ids = {u.user_id for u in self.users if u.is_active}

        for user in self.users:
            # 1. No admin in Finance
            if user.department == "Finance" and "admin" in user.roles:
                self._flag(user, "no_admin_in_finance", "HIGH",
                           "Finance user holds admin role — policy violation")

            # 2. MFA required for admin
            if "admin" in user.roles and not user.mfa_enabled and user.is_active:
                self._flag(user, "mfa_required_admin", "CRITICAL",
                           "Admin account without MFA enabled")

            # 3. Inactive > 90 days
            if user.is_active and user.days_inactive() > 90:
                self._flag(user, "max_inactive_days", "MEDIUM",
                           f"Account inactive for {user.days_inactive()} days")

            # 4. Dual sensitive roles
            if "admin" in user.roles and "auditor" in user.roles:
                self._flag(user, "no_dual_sensitive", "HIGH",
                           "User holds both admin and auditor — segregation of duties violation")

            # 5. Password age
            if user.is_active and user.password_age > 180:
                self._flag(user, "password_age_max", "MEDIUM",
                           f"Password is {user.password_age} days old — exceeds 180-day policy")

            # 6. Orphaned accounts
            if user.is_active and user.manager_id and user.manager_id not in active_ids:
                self._flag(user, "no_orphaned_accounts", "MEDIUM",
                           f"Manager {user.manager_id} is inactive or missing")

        self._log_event("AUDIT_RUN", "System", f"Full audit completed. {len(self.violations)} violations found.")
        return self.violations

    def _log_event(self, action: str, actor: str, detail: str):
        self.log.append({
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "action":    action,
            "actor":     actor,
            "detail":    detail,
        })

    def remediate(self, user_id: str, action: str):
        user = next((u for u in self.users if u.user_id == user_id), None)
        if not user:
            print(f"[!] User {user_id} not found.")
            return
        if action == "disable":
            user.is_active = False
            self._log_event("DISABLE_ACCOUNT", "Auditor", f"Disabled {user.username}")
            print(f"[✓] Disabled {user.username}")
        elif action == "enable_mfa":
            user.mfa_enabled = True
            self._log_event("ENABLE_MFA", "Auditor", f"MFA enabled for {user.username}")
            print(f"[✓] MFA enabled for {user.username}")
        elif action == "reset_password":
            user.password_age = 0
            self._log_event("RESET_PASSWORD", "Auditor", f"Password reset for {user.username}")
            print(f"[✓] Password reset for {user.username}")

    def export_log(self, filepath=OUTPUT_FILES["log"]):
        if not self.log:
            return
        with open(filepath, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=["timestamp","action","actor","detail"])
            writer.writeheader()
            writer.writerows(self.log)
        print(f"[✓] Audit log saved → {filepath}")


# ── Report Generator ─────────────────────────────────────────────────────────

def generate_compliance_report(users: List[User], violations: List[Dict],
                                filepath=OUTPUT_FILES["report"]) -> str:
    total         = len(users)
    active        = sum(1 for u in users if u.is_active)
    mfa_enabled   = sum(1 for u in users if u.mfa_enabled and u.is_active)
    role_counts   = defaultdict(int)
    dept_counts   = defaultdict(int)
    sev_counts    = defaultdict(int)

    for u in users:
        for r in u.roles:
            role_counts[r] += 1
        dept_counts[u.department] += 1
    for v in violations:
        sev_counts[v["severity"]] += 1

    critical = [v for v in violations if v["severity"] == "CRITICAL"]
    high     = [v for v in violations if v["severity"] == "HIGH"]
    medium   = [v for v in violations if v["severity"] == "MEDIUM"]

    sep   = "=" * 68
    now   = datetime.now().strftime("%Y-%m-%d %H:%M")
    score = max(0, 100 - len(critical)*15 - len(high)*8 - len(medium)*3)

    lines = [
        sep,
        "  IAM COMPLIANCE AUDIT REPORT",
        f"  Generated: {now}",
        f"  Compliance Score: {score}/100",
        sep, "",
        "USER ACCOUNT SUMMARY",
        "-" * 40,
        f"  Total users:          {total}",
        f"  Active accounts:      {active}",
        f"  Inactive accounts:    {total - active}",
        f"  MFA adoption (active):{mfa_enabled}/{active}  ({mfa_enabled/active*100:.0f}% )" if active else "",
        "",
        "VIOLATIONS BY SEVERITY",
        "-" * 40,
        f"  CRITICAL : {len(critical):>3}  {'█' * len(critical)}",
        f"  HIGH     : {len(high):>3}  {'█' * len(high)}",
        f"  MEDIUM   : {len(medium):>3}  {'█' * len(medium)}",
        f"  TOTAL    : {len(violations):>3}",
        "",
        "ROLE DISTRIBUTION",
        "-" * 40,
    ]
    for role, cnt in sorted(role_counts.items(), key=lambda x: x[1], reverse=True):
        max_u = ROLES.get(role, {}).get("max_users", "?")
        over  = " ⚠ OVER LIMIT" if cnt > max_u else ""
        lines.append(f"  {role:<12} {cnt:>3} users  (max: {max_u}){over}")

    lines += ["", "VIOLATIONS DETAIL", "-" * 40]
    if critical:
        lines.append("\n  [CRITICAL]")
        for v in critical:
            lines.append(f"  ⚠ {v['username']:<20} — {v['detail']}")
    if high:
        lines.append("\n  [HIGH]")
        for v in high:
            lines.append(f"  ▲ {v['username']:<20} — {v['detail']}")
    if medium:
        lines.append("\n  [MEDIUM]")
        for v in medium[:10]:  # cap at 10 for readability
            lines.append(f"  • {v['username']:<20} — {v['detail']}")
        if len(medium) > 10:
            lines.append(f"  ... and {len(medium)-10} more medium violations")

    lines += [
        "",
        "REMEDIATION PRIORITIES",
        "-" * 40,
    ]
    if critical:
        lines.append("  1. IMMEDIATE: Enable MFA on all admin accounts.")
    if any(v["rule"] == "no_admin_in_finance" for v in violations):
        lines.append("  2. URGENT: Remove admin roles from Finance department users.")
    if any(v["rule"] == "no_dual_sensitive" for v in violations):
        lines.append("  3. HIGH: Resolve segregation-of-duties violations.")
    if any(v["rule"] == "max_inactive_days" for v in violations):
        lines.append("  4. MEDIUM: Review and disable/extend inactive accounts.")
    if any(v["rule"] == "password_age_max" for v in violations):
        lines.append("  5. MEDIUM: Force password reset for stale credentials.")

    lines += [
        "",
        f"  Next audit recommended: {(datetime.now() + timedelta(days=30)).strftime('%Y-%m-%d')}",
        "", sep, "  END OF REPORT", sep,
    ]
    report = "\n".join(lines)
    with open(filepath, "w") as f:
        f.write(report)
    print(f"[✓] Compliance report saved → {filepath}")
    return report


# ── CSV I/O ───────────────────────────────────────────────────────────────────

def save_users(users: List[User], filepath=OUTPUT_FILES["users"]):
    rows = []
    for u in users:
        rows.append({
            "user_id":      u.user_id,
            "username":     u.username,
            "full_name":    u.full_name,
            "email":        u.email,
            "department":   u.department,
            "roles":        "|".join(u.roles),
            "is_active":    u.is_active,
            "mfa_enabled":  u.mfa_enabled,
            "manager_id":   u.manager_id or "",
            "created_at":   u.created_at,
            "last_login":   u.last_login,
            "password_age": u.password_age,
            "notes":        u.notes,
        })
    with open(filepath, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    print(f"[✓] Users saved → {filepath}")


# ── Sample Data ────────────────────────────────────────────────────────────────

def generate_users(n=40) -> List[User]:
    first_names = ["Alice","Bob","Carlos","Diana","Ethan","Fiona","George","Hannah",
                   "Ivan","Julia","Kevin","Laura","Mike","Nina","Oscar","Paula",
                   "Quinn","Rachel","Steve","Tina","Uma","Victor","Wendy","Xander",
                   "Yara","Zoe","Aaron","Beth","Craig","Donna","Eric","Faith",
                   "Glen","Holly","Ian","Jade","Kyle","Lisa","Mark","Nancy"]
    last_names  = ["Smith","Patel","Wong","Johnson","Kim","Singh","Brown","Garcia",
                   "Davis","Wilson","Taylor","Anderson","Thomas","Jackson","White"]
    users = []
    now   = datetime.now()
    for i in range(1, n+1):
        fn  = first_names[(i-1) % len(first_names)]
        ln  = random.choice(last_names)
        uid = f"U{i:03d}"
        dept = random.choice(DEPARTMENTS)
        # Assign roles — mostly sane, a few violations seeded
        if i <= 3:
            roles = ["admin"]
        elif i in (4,5,6,7,8):
            roles = ["manager"]
        elif i in (9,10,11):
            roles = ["auditor"]
        elif i in (12,13):
            roles = ["admin", "auditor"]   # intentional SOD violation
        elif dept == "Finance" and i in (14,15):
            roles = ["admin"]              # intentional Finance+admin violation
        elif i <= 20:
            roles = ["analyst"]
        elif i <= 30:
            roles = ["developer"]
        else:
            roles = ["readonly"]

        last_login  = (now - timedelta(days=random.randint(0, 200))).strftime("%Y-%m-%d")
        password_age = random.randint(10, 250)
        mfa         = random.choice([True, True, False])
        manager_id  = f"U{random.randint(4,8):03d}" if i > 8 else None

        users.append(User(
            user_id      = uid,
            username     = f"{fn.lower()}.{ln.lower()}",
            full_name    = f"{fn} {ln}",
            email        = f"{fn.lower()}.{ln.lower()}@company.com",
            department   = dept,
            roles        = roles,
            is_active    = random.choice([True]*9 + [False]),
            mfa_enabled  = mfa,
            manager_id   = manager_id,
            created_at   = (now - timedelta(days=random.randint(100, 1000))).strftime("%Y-%m-%d"),
            last_login   = last_login,
            password_age = password_age,
        ))
    return users


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    print("=" * 60)
    print("  Access Management & Compliance Audit System")
    print("=" * 60)

    users = generate_users(40)
    save_users(users)

    engine = AuditEngine(users)
    violations = engine.run_all_checks()

    print(f"\n[✓] Audit complete — {len(violations)} violations found.")

    # Demo remediation
    engine.remediate("U012", "enable_mfa")
    engine.remediate("U014", "disable")
    engine.export_log()

    report = generate_compliance_report(users, violations)
    print("\n--- REPORT PREVIEW ---")
    for line in report.split("\n")[:35]:
        print(line)
    print("...\n[Full report saved to compliance_report.txt]")


if __name__ == "__main__":
    main()
