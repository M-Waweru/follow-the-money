import json
from collections import Counter
from datetime import date
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

data = json.load(open("ftm_data.json"))
data = [e for e in data if e.get("ok")]

# ---- sanity scan ----
mx = 0; mxinfo = None
for e in data:
    for h in e["holders"]:
        if h.get("pct_owned") and h["pct_owned"] > mx:
            mx = h["pct_owned"]; mxinfo = (e["symbol"], h["holder"], h["pct_owned"])
print("Max single-holder %:", mxinfo)

# ---- styles ----
HEAD = PatternFill("solid", fgColor="0B3D2E")
HEADF = Font(bold=True, color="FFFFFF", size=11)
SUBFILL = PatternFill("solid", fgColor="13533F")
thin = Side(style="thin", color="D9D9D9")
BORD = Border(left=thin, right=thin, top=thin, bottom=thin)
MONEY = '#,##0'
PCT = '0.00"%"'
SHARES = '#,##0'

wb = openpyxl.Workbook()

# ============ Sheet 1: Holdings ============
ws = wb.active
ws.title = "Holdings"
cols = ["Company", "Ticker", "Sector", "Sub-Industry", "Holder Rank",
        "Shareholder", "Holder Type", "Shares Held", "% Owned",
        "Market Value (USD)", "Report Date", "Source"]
ws.append(cols)
for c in range(1, len(cols) + 1):
    cell = ws.cell(1, c); cell.fill = HEAD; cell.font = HEADF
    cell.alignment = Alignment(horizontal="center", vertical="center")
    cell.border = BORD

for e in data:
    for i, h in enumerate(e["holders"], 1):
        ws.append([
            e["company"], e["symbol"], e.get("sector"), e.get("sub_industry"), i,
            h["holder"], h["type"], h["shares"], h["pct_owned"],
            h["market_value_usd"], h.get("date"), h.get("source", "Nasdaq"),
        ])
nrows = ws.max_row
for r in range(2, nrows + 1):
    ws.cell(r, 8).number_format = SHARES
    ws.cell(r, 9).number_format = PCT
    ws.cell(r, 10).number_format = MONEY
widths = [34, 9, 22, 30, 11, 38, 24, 16, 10, 18, 12, 12]
for i, w in enumerate(widths, 1):
    ws.column_dimensions[get_column_letter(i)].width = w
ws.freeze_panes = "A2"
ws.auto_filter.ref = f"A1:{get_column_letter(len(cols))}{nrows}"

# ============ Sheet 2: Companies summary ============
ws2 = wb.create_sheet("Companies")
cols2 = ["Company", "Ticker", "Sector", "Shares Outstanding",
         "Institutional Ownership %", "# Holders Listed", "Value of Listed Holdings (USD)"]
ws2.append(cols2)
for c in range(1, len(cols2) + 1):
    cell = ws2.cell(1, c); cell.fill = HEAD; cell.font = HEADF
    cell.alignment = Alignment(horizontal="center", vertical="center"); cell.border = BORD
for e in data:
    tot = sum(h["market_value_usd"] for h in e["holders"] if h.get("market_value_usd"))
    ws2.append([e["company"], e["symbol"], e.get("sector"),
                e.get("shares_outstanding"), e.get("institutional_pct"),
                len(e["holders"]), tot])
n2 = ws2.max_row
for r in range(2, n2 + 1):
    ws2.cell(r, 4).number_format = SHARES
    ws2.cell(r, 5).number_format = PCT
    ws2.cell(r, 7).number_format = MONEY
for i, w in enumerate([34, 9, 22, 18, 22, 16, 28], 1):
    ws2.column_dimensions[get_column_letter(i)].width = w
ws2.freeze_panes = "A2"
ws2.auto_filter.ref = f"A1:{get_column_letter(len(cols2))}{n2}"

# ============ Sheet 3: README ============
ws3 = wb.create_sheet("README")
readme = [
    ("Follow the Money — S&P 500 Institutional Ownership", True),
    ("", False),
    (f"Generated: {date.today().isoformat()}", False),
    (f"Companies covered: {len(data)} of 503 S&P 500 constituents", False),
    (f"Total holder rows: {sum(len(e['holders']) for e in data):,}", False),
    ("", False),
    ("What this is", True),
    ("For each S&P 500 company, the top institutional shareholders (up to 25),", False),
    ("ranked by the market value of their reported stake.", False),
    ("", False),
    ("Columns", True),
    ("Shares Held — shares reported in the holder's latest 13F filing.", False),
    ("% Owned — Shares Held divided by total shares outstanding.", False),
    ("Market Value (USD) — reported market value of the stake.", False),
    ("Holder Type — best-effort sub-type from the holder name. All holders here", False),
    ("   are institutional 13F filers; the sub-type is a heuristic label.", False),
    ("Report Date — the 'as of' date of the holder's reported position.", False),
    ("", False),
    ("Source & caveats", True),
    ("Primary source: Nasdaq institutional-holdings data.", False),
    ("Brown-Forman (BF.B): top 10 holders sourced from Yahoo Finance (Nasdaq had", False),
    ("   no record); fewer than 25 holders available for this one company.", False),
    ("Institutional ownership reflects quarterly 13F filings and is not real-time.", False),
    ("Aggregate institutional % can exceed 100% due to filing overlaps / securities lending.", False),
    ("Holder names appear as filed (e.g., multiple Vanguard/BlackRock entities).", False),
]
for i, (txt, hd) in enumerate(readme, 1):
    cell = ws3.cell(i, 1, txt)
    if hd:
        cell.font = Font(bold=True, size=13 if i == 1 else 11, color="0B3D2E")
ws3.column_dimensions["A"].width = 95

wb.save("Follow_the_Money_SP500.xlsx")
print("Saved Follow_the_Money_SP500.xlsx")
print("Holdings rows:", nrows - 1, "| Companies:", n2 - 1)

# ---- stats for report ----
print("\nSectors:", dict(Counter(e["sector"] for e in data).most_common()))
print("\nHolder types:", dict(Counter(h["type"] for e in data for h in e["holders"]).most_common()))
# most common holders
hc = Counter(h["holder"] for e in data for h in e["holders"])
print("\nTop 12 most widespread holders:")
for n, c in hc.most_common(12):
    print(f"  {c:4d}  {n}")
# date range
dates = [h.get("date") for e in data for h in e["holders"] if h.get("date")]
print("\nReport date sample range:", min(dates), "->", max(dates))
