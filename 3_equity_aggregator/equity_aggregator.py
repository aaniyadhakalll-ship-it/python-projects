"""
Equity Research Data Aggregator
================================
Automates consolidation of public financial data (EPS, P/E, income statements)
into a multi-company Excel dashboard; flags valuation outliers via threshold
logic — supports ZenLotus Capital deliverables.
"""

import csv
import os
from dataclasses import dataclass, field
from typing import List, Dict, Optional
from datetime import datetime

try:
    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side, numbers
    from openpyxl.utils import get_column_letter
    from openpyxl.chart import BarChart, Reference
    EXCEL_AVAILABLE = True
except ImportError:
    EXCEL_AVAILABLE = False
    print("[!] openpyxl not installed. Run: pip install openpyxl")

# ── Thresholds ────────────────────────────────────────────────────────────────

THRESHOLDS = {
    "pe_ratio":       {"low": 10, "high": 35},   # outlier if outside range
    "ps_ratio":       {"low":  0.5, "high": 15},
    "pb_ratio":       {"low":  0.5, "high": 10},
    "debt_to_equity": {"max": 2.5},
    "gross_margin":   {"min": 0.20},
    "eps_growth_yoy": {"min": -0.10},
}

# ── Data Classes ──────────────────────────────────────────────────────────────

@dataclass
class IncomeStatement:
    year:               int
    revenue:            float    # millions USD
    gross_profit:       float
    operating_income:   float
    net_income:         float
    eps:                float
    shares_outstanding: float    # millions

    @property
    def gross_margin(self) -> float:
        return self.gross_profit / self.revenue if self.revenue else 0

    @property
    def operating_margin(self) -> float:
        return self.operating_income / self.revenue if self.revenue else 0

    @property
    def net_margin(self) -> float:
        return self.net_income / self.revenue if self.revenue else 0


@dataclass
class ValuationMetrics:
    pe_ratio:       Optional[float] = None
    ps_ratio:       Optional[float] = None
    pb_ratio:       Optional[float] = None
    ev_ebitda:      Optional[float] = None
    debt_to_equity: Optional[float] = None
    current_ratio:  Optional[float] = None


@dataclass
class Company:
    ticker:      str
    name:        str
    sector:      str
    industry:    str
    market_cap:  float   # millions USD
    price:       float
    financials:  List[IncomeStatement] = field(default_factory=list)
    valuation:   ValuationMetrics = field(default_factory=ValuationMetrics)
    analyst_rating: str = "Hold"
    notes:       str = ""

    def latest_financials(self) -> Optional[IncomeStatement]:
        return max(self.financials, key=lambda f: f.year) if self.financials else None

    def eps_growth_yoy(self) -> Optional[float]:
        if len(self.financials) < 2:
            return None
        sorted_f = sorted(self.financials, key=lambda f: f.year)
        prev, curr = sorted_f[-2], sorted_f[-1]
        if prev.eps == 0:
            return None
        return (curr.eps - prev.eps) / abs(prev.eps)

    def revenue_cagr(self) -> Optional[float]:
        if len(self.financials) < 2:
            return None
        sorted_f = sorted(self.financials, key=lambda f: f.year)
        first, last = sorted_f[0], sorted_f[-1]
        years = last.year - first.year
        if years == 0 or first.revenue <= 0:
            return None
        return (last.revenue / first.revenue) ** (1 / years) - 1

    def flags(self) -> List[str]:
        issues = []
        v = self.valuation
        t = THRESHOLDS
        if v.pe_ratio is not None:
            if v.pe_ratio < t["pe_ratio"]["low"]:
                issues.append(f"Low P/E ({v.pe_ratio:.1f}) — possibly undervalued or distressed")
            if v.pe_ratio > t["pe_ratio"]["high"]:
                issues.append(f"High P/E ({v.pe_ratio:.1f}) — growth priced in, monitor")
        if v.debt_to_equity is not None and v.debt_to_equity > t["debt_to_equity"]["max"]:
            issues.append(f"High D/E ratio ({v.debt_to_equity:.2f}) — leverage risk")
        lf = self.latest_financials()
        if lf and lf.gross_margin < t["gross_margin"]["min"]:
            issues.append(f"Low gross margin ({lf.gross_margin:.1%}) — pricing pressure?")
        eg = self.eps_growth_yoy()
        if eg is not None and eg < t["eps_growth_yoy"]["min"]:
            issues.append(f"EPS declined YoY ({eg:.1%})")
        return issues


# ── Repository ────────────────────────────────────────────────────────────────

class EquityRepository:
    def __init__(self):
        self.companies: List[Company] = []

    def add(self, c: Company):
        self.companies.append(c)

    def get(self, ticker: str) -> Optional[Company]:
        return next((c for c in self.companies if c.ticker == ticker), None)

    def by_sector(self) -> Dict[str, List[Company]]:
        out: Dict[str, List[Company]] = {}
        for c in self.companies:
            out.setdefault(c.sector, []).append(c)
        return out

    def flagged(self) -> List[Company]:
        return [c for c in self.companies if c.flags()]

    def export_csv(self, filepath="equity_data.csv"):
        rows = []
        for c in self.companies:
            lf = c.latest_financials()
            rows.append({
                "ticker":           c.ticker,
                "name":             c.name,
                "sector":           c.sector,
                "industry":         c.industry,
                "market_cap_M":     c.market_cap,
                "price":            c.price,
                "pe_ratio":         c.valuation.pe_ratio,
                "ps_ratio":         c.valuation.ps_ratio,
                "pb_ratio":         c.valuation.pb_ratio,
                "ev_ebitda":        c.valuation.ev_ebitda,
                "debt_to_equity":   c.valuation.debt_to_equity,
                "revenue_M":        lf.revenue        if lf else "",
                "gross_margin":     f"{lf.gross_margin:.2%}" if lf else "",
                "operating_margin": f"{lf.operating_margin:.2%}" if lf else "",
                "net_margin":       f"{lf.net_margin:.2%}"   if lf else "",
                "eps":              lf.eps             if lf else "",
                "eps_growth_yoy":   f"{c.eps_growth_yoy():.2%}" if c.eps_growth_yoy() is not None else "",
                "revenue_cagr":     f"{c.revenue_cagr():.2%}"   if c.revenue_cagr()   is not None else "",
                "analyst_rating":   c.analyst_rating,
                "flags":            " | ".join(c.flags()),
                "notes":            c.notes,
            })
        if rows:
            with open(filepath, "w", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=rows[0].keys())
                writer.writeheader()
                writer.writerows(rows)
            print(f"[✓] CSV exported → {filepath}")


# ── Excel Dashboard ──────────────────────────────────────────────────────────

def build_excel_dashboard(repo: EquityRepository, filepath="equity_dashboard.xlsx"):
    if not EXCEL_AVAILABLE:
        print("[!] openpyxl not available — skipping Excel export.")
        return

    wb  = openpyxl.Workbook()
    thin = Side(style="thin")
    brd  = Border(left=thin, right=thin, top=thin, bottom=thin)

    def hdr_cell(ws, row, col, value, color="1F5C99"):
        c = ws.cell(row=row, column=col, value=value)
        c.font      = Font(bold=True, color="FFFFFF")
        c.fill      = PatternFill("solid", fgColor=color)
        c.border    = brd
        c.alignment = Alignment(horizontal="center", wrap_text=True)
        return c

    def data_cell(ws, row, col, value, fmt=None, color=None):
        c = ws.cell(row=row, column=col, value=value)
        c.border    = brd
        c.alignment = Alignment(horizontal="center")
        if fmt:
            c.number_format = fmt
        if color:
            c.fill = PatternFill("solid", fgColor=color)
        return c

    # ── Sheet 1: Summary Dashboard ──
    ws1 = wb.active
    ws1.title = "Equity Dashboard"

    title_cell = ws1.cell(row=1, column=1, value="EQUITY RESEARCH DASHBOARD — ZenLotus Capital")
    title_cell.font = Font(bold=True, size=14, color="1F5C99")
    ws1.cell(row=2, column=1, value=f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    ws1.cell(row=2, column=1).font = Font(italic=True, size=10, color="666666")

    headers = ["Ticker", "Company", "Sector", "Price", "Mkt Cap ($M)",
               "P/E", "P/S", "P/B", "EV/EBITDA", "D/E",
               "Gross Margin", "Op. Margin", "Net Margin",
               "EPS", "EPS Growth YoY", "Revenue CAGR",
               "Rating", "Flags"]
    for col, h in enumerate(headers, 1):
        hdr_cell(ws1, 4, col, h)

    rating_colors = {"Buy": "C6EFCE", "Hold": "FFEB9C", "Sell": "FFC7CE", "Strong Buy": "92D050"}
    for row_i, c in enumerate(repo.companies, 5):
        lf = c.latest_financials()
        eg = c.eps_growth_yoy()
        rc = c.revenue_cagr()
        flagged = bool(c.flags())
        row_color = "FFF2CC" if flagged else None
        values = [
            c.ticker, c.name, c.sector,
            c.price, c.market_cap,
            c.valuation.pe_ratio, c.valuation.ps_ratio, c.valuation.pb_ratio,
            c.valuation.ev_ebitda, c.valuation.debt_to_equity,
            lf.gross_margin        if lf else None,
            lf.operating_margin    if lf else None,
            lf.net_margin          if lf else None,
            lf.eps                 if lf else None,
            eg, rc,
            c.analyst_rating,
            " | ".join(c.flags()) if c.flags() else "—",
        ]
        for col_i, val in enumerate(values, 1):
            fmt = None
            if col_i in (4,):  fmt = '"$"#,##0.00'
            if col_i in (5,):  fmt = '#,##0'
            if col_i in (6,7,8,9,10): fmt = "0.0"
            if col_i in (11,12,13,15,16): fmt = "0.0%"
            color = row_color
            if col_i == 17:  # rating
                color = rating_colors.get(val, "FFFFFF")
            cell = data_cell(ws1, row_i, col_i, val, fmt, color)

    for col_i in range(1, len(headers)+1):
        ws1.column_dimensions[get_column_letter(col_i)].width = 16
    ws1.column_dimensions["B"].width = 22
    ws1.column_dimensions["R"].width = 40

    # ── Sheet 2: Income Statements ──
    ws2 = wb.create_sheet("Income Statements")
    is_headers = ["Ticker", "Year", "Revenue ($M)", "Gross Profit ($M)",
                  "Operating Income ($M)", "Net Income ($M)", "EPS",
                  "Gross Margin", "Op. Margin", "Net Margin"]
    for col, h in enumerate(is_headers, 1):
        hdr_cell(ws2, 1, col, h)
    row_i = 2
    for c in repo.companies:
        for f in sorted(c.financials, key=lambda x: x.year):
            vals = [c.ticker, f.year, f.revenue, f.gross_profit,
                    f.operating_income, f.net_income, f.eps,
                    f.gross_margin, f.operating_margin, f.net_margin]
            for col_i, val in enumerate(vals, 1):
                fmt = None
                if col_i in (3,4,5,6): fmt = '#,##0.0'
                if col_i == 7: fmt = '"$"0.00'
                if col_i in (8,9,10): fmt = "0.0%"
                data_cell(ws2, row_i, col_i, val, fmt)
            row_i += 1
    for col_i in range(1, len(is_headers)+1):
        ws2.column_dimensions[get_column_letter(col_i)].width = 20

    # ── Sheet 3: Flags & Alerts ──
    ws3 = wb.create_sheet("Flags & Alerts")
    hdr_cell(ws3, 1, 1, "Ticker", "CC0000")
    hdr_cell(ws3, 1, 2, "Company", "CC0000")
    hdr_cell(ws3, 1, 3, "Flag", "CC0000")
    row_i = 2
    for c in repo.companies:
        for flag in c.flags():
            ws3.cell(row=row_i, column=1, value=c.ticker).border = brd
            ws3.cell(row=row_i, column=2, value=c.name).border   = brd
            ws3.cell(row=row_i, column=3, value=flag).border      = brd
            ws3.cell(row=row_i, column=3).fill = PatternFill("solid", fgColor="FFC7CE")
            row_i += 1
    for col_i in [1,2,3]:
        ws3.column_dimensions[get_column_letter(col_i)].width = 30

    wb.save(filepath)
    print(f"[✓] Excel dashboard saved → {filepath}")


# ── Sample Data ────────────────────────────────────────────────────────────────

def seed_sample_data() -> EquityRepository:
    repo = EquityRepository()

    companies_data = [
        {
            "ticker": "AAPL", "name": "Apple Inc.", "sector": "Technology",
            "industry": "Consumer Electronics", "market_cap": 3_100_000,
            "price": 195.50, "pe": 31.2, "ps": 8.1, "pb": 48.3,
            "ev_ebitda": 24.1, "de": 1.73, "rating": "Buy",
            "financials": [
                (2022, 394328, 170782, 119437, 99803, 6.11, 16300),
                (2023, 383285, 169148, 114301, 96995, 6.13, 15810),
                (2024, 391035, 173650, 117200, 100200, 6.42, 15600),
            ]
        },
        {
            "ticker": "MSFT", "name": "Microsoft Corp.", "sector": "Technology",
            "industry": "Software", "market_cap": 3_300_000,
            "price": 415.20, "pe": 37.5, "ps": 12.3, "pb": 13.8,
            "ev_ebitda": 28.4, "de": 0.31, "rating": "Buy",
            "financials": [
                (2022, 198270, 135620,  83383,  72738, 9.65, 7540),
                (2023, 211915, 146052,  88523,  72361, 9.72, 7440),
                (2024, 245122, 169238, 109433,  88136, 11.80, 7470),
            ]
        },
        {
            "ticker": "INTC", "name": "Intel Corp.", "sector": "Technology",
            "industry": "Semiconductors", "market_cap": 95_000,
            "price": 22.10, "pe": 8.1, "ps": 1.4, "pb": 0.95,
            "ev_ebitda": 7.2, "de": 0.84, "rating": "Sell",
            "financials": [
                (2022, 63054, 27117, 2334,  8014, 1.99, 4100),
                (2023, 54228, 22655,  -241, -1645, -0.40, 4180),
                (2024, 53101, 20100,  -900, -1900, -0.46, 4130),
            ]
        },
        {
            "ticker": "JNJ", "name": "Johnson & Johnson", "sector": "Healthcare",
            "industry": "Pharmaceuticals", "market_cap": 380_000,
            "price": 158.30, "pe": 15.2, "ps": 4.1, "pb": 4.9,
            "ev_ebitda": 12.3, "de": 0.45, "rating": "Hold",
            "financials": [
                (2022, 93775, 63791, 17941, 17941, 6.73, 2660),
                (2023, 85159, 57139, 14958,  5765, 2.20, 2630),
                (2024, 88780, 59800, 16200,  7200, 2.77, 2600),
            ]
        },
        {
            "ticker": "TSLA", "name": "Tesla Inc.", "sector": "Consumer Discretionary",
            "industry": "Electric Vehicles", "market_cap": 800_000,
            "price": 250.10, "pe": 72.4, "ps": 9.8, "pb": 18.1,
            "ev_ebitda": 52.1, "de": 0.08, "rating": "Hold",
            "financials": [
                (2022, 81462, 20853, 13656, 12556, 3.62, 3430),
                (2023, 96773, 17660,  8891,  14974, 4.30, 3470),
                (2024, 97690, 16780,  7200,  7100, 2.04, 3480),
            ]
        },
        {
            "ticker": "XOM", "name": "ExxonMobil Corp.", "sector": "Energy",
            "industry": "Oil & Gas", "market_cap": 510_000,
            "price": 121.40, "pe": 13.8, "ps": 1.2, "pb": 2.1,
            "ev_ebitda": 6.8, "de": 0.19, "rating": "Hold",
            "financials": [
                (2022, 398675, 81399, 62600, 55740, 13.26, 4200),
                (2023, 334697, 63750, 36600, 36010,  8.89, 4050),
                (2024, 320000, 58000, 32000, 30000,  7.50, 4000),
            ]
        },
    ]

    for d in companies_data:
        company = Company(
            ticker=d["ticker"], name=d["name"], sector=d["sector"],
            industry=d["industry"], market_cap=d["market_cap"],
            price=d["price"], analyst_rating=d["rating"],
            valuation=ValuationMetrics(
                pe_ratio=d["pe"], ps_ratio=d["ps"], pb_ratio=d["pb"],
                ev_ebitda=d["ev_ebitda"], debt_to_equity=d["de"],
                current_ratio=round(1.5 + (hash(d["ticker"]) % 10) / 10, 1)
            )
        )
        for (yr, rev, gp, oi, ni, eps_val, shares) in d["financials"]:
            company.financials.append(IncomeStatement(
                year=yr, revenue=rev, gross_profit=gp,
                operating_income=oi, net_income=ni,
                eps=eps_val, shares_outstanding=shares
            ))
        repo.add(company)
    return repo


# ── Text Report ───────────────────────────────────────────────────────────────

def print_text_summary(repo: EquityRepository):
    sep = "=" * 72
    print(sep)
    print("  EQUITY RESEARCH SUMMARY — ZenLotus Capital")
    print(f"  {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print(sep)
    print(f"\n  {'Ticker':<8} {'Company':<22} {'Price':>8} {'P/E':>6} {'Rating':<10} {'Flags'}")
    print("-" * 72)
    for c in repo.companies:
        flag_str = f"⚠ {len(c.flags())} flag(s)" if c.flags() else "  Clean"
        print(f"  {c.ticker:<8} {c.name[:21]:<22} ${c.price:>7.2f} "
              f"{(str(c.valuation.pe_ratio) if c.valuation.pe_ratio else 'N/A'):>6} "
              f"{c.analyst_rating:<10} {flag_str}")
    print(sep)
    flagged = repo.flagged()
    if flagged:
        print(f"\n  VALUATION OUTLIERS & ALERTS ({len(flagged)} companies)")
        print("-" * 50)
        for c in flagged:
            print(f"\n  {c.ticker} — {c.name}")
            for flag in c.flags():
                print(f"    ⚠ {flag}")
    print(f"\n{sep}\n")


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    print("=" * 60)
    print("  Equity Research Data Aggregator")
    print("=" * 60)

    repo = seed_sample_data()
    repo.export_csv("equity_data.csv")
    print_text_summary(repo)
    build_excel_dashboard(repo, "equity_dashboard.xlsx")
    print("[✓] All outputs generated.")


if __name__ == "__main__":
    main()
