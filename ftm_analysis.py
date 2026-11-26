"""Concentration-of-power analysis for Follow the Money.
Consolidates filer names into parent firms, then computes the six angles."""
import json, re
from collections import defaultdict, Counter

data = [e for e in json.load(open("ftm_data.json")) if e.get("ok")]

# ---- 1. Entity consolidation: filer name -> parent firm ----
PARENTS = [
    ("vanguard", "Vanguard"),
    ("blackrock", "BlackRock"),
    ("state street", "State Street"),
    ("geode", "Geode Capital"),
    ("fmr", "Fidelity (FMR)"),
    ("fidelity", "Fidelity (FMR)"),
    ("norges", "Norges Bank (Norway)"),
    ("jpmorgan", "JPMorgan"),
    ("j.p. morgan", "JPMorgan"),
    ("jp morgan", "JPMorgan"),
    ("morgan stanley", "Morgan Stanley"),
    ("goldman sachs", "Goldman Sachs"),
    ("northern trust", "Northern Trust"),
    ("bank of america", "Bank of America"),
    ("merrill lynch", "Bank of America"),
    ("wells fargo", "Wells Fargo"),
    ("bank of new york", "BNY Mellon"),
    ("mellon", "BNY Mellon"),
    ("t. rowe price", "T. Rowe Price"),
    ("t rowe price", "T. Rowe Price"),
    ("price t rowe", "T. Rowe Price"),
    ("capital research", "Capital Group"),
    ("capital world", "Capital Group"),
    ("capital international", "Capital Group"),
    ("wellington", "Wellington Mgmt"),
    ("invesco", "Invesco"),
    ("charles schwab", "Charles Schwab"),
    ("schwab", "Charles Schwab"),
    ("dimensional fund", "Dimensional"),
    ("ubs ", "UBS"),
    ("ubs,", "UBS"),
    ("deutsche bank", "Deutsche Bank"),
    ("legal & general", "Legal & General"),
    ("amundi", "Amundi"),
    ("franklin resources", "Franklin Templeton"),
    ("berkshire hathaway", "Berkshire Hathaway"),
    ("citadel", "Citadel"),
    ("massachusetts financial", "MFS"),
    ("nuveen", "Nuveen/TIAA"),
    ("teachers insurance", "Nuveen/TIAA"),
]


def parent(name):
    n = name.lower()
    for key, canon in PARENTS:
        if key in n:
            return canon
    return name.strip()


BIG4 = ["Vanguard", "BlackRock", "State Street", "Geode Capital"]
BIG3 = ["Vanguard", "BlackRock", "State Street"]

# ---- aggregate structures ----
firm_value = defaultdict(float)        # total reported $ held
firm_companies = defaultdict(set)      # distinct companies held
firm_pct_in_co = defaultdict(dict)     # firm -> {ticker: combined pct}
n1_counter = Counter()                 # # companies where firm is the #1 holder (consolidated)
dominated = []                         # single-holder dominance
big4_combined_pct = []                 # per company combined Big4 %
big3_all_present = 0

for e in data:
    tkr = e["symbol"]
    # Consolidate within company by taking each firm's LARGEST single reported
    # position (its top-level 13F filer). Summing sub-entities (e.g. Vanguard
    # Group + Vanguard Capital Mgmt + Vanguard Portfolio Mgmt) double-counts the
    # same underlying shares, so max-per-firm is the de-duplicated, reality-
    # consistent measure.
    co_max = {}  # firm -> (value, pct)
    for h in e["holders"]:
        p = parent(h["holder"])
        v = h.get("market_value_usd") or 0
        pc = h.get("pct_owned") or 0
        if p not in co_max or v > co_max[p][0]:
            co_max[p] = (v, pc)
    co_firm_val = {p: vp[0] for p, vp in co_max.items()}
    co_firm_pct = {p: vp[1] for p, vp in co_max.items()}
    for p, (v, pc) in co_max.items():
        firm_value[p] += v
        firm_companies[p].add(tkr)
        firm_pct_in_co[p][tkr] = pc
    # #1 consolidated holder
    if co_firm_val:
        top_firm = max(co_firm_val, key=co_firm_val.get)
        n1_counter[top_firm] += 1
    # Big4 combined in this company
    b4 = sum(co_firm_pct.get(f, 0) for f in BIG4)
    big4_combined_pct.append((tkr, e["company"], e.get("sector"), b4,
                              {f: round(co_firm_pct.get(f, 0), 2) for f in BIG4}))
    if all(f in co_firm_pct for f in BIG3):
        big3_all_present += 1
    # single largest individual holder (raw, not consolidated)
    best = max(e["holders"], key=lambda h: (h.get("pct_owned") or 0))
    if best.get("pct_owned"):
        dominated.append({"ticker": tkr, "company": e["company"], "sector": e.get("sector"),
                          "holder": best["holder"], "type": best["type"],
                          "pct": round(best["pct_owned"], 2),
                          "value": best.get("market_value_usd")})

nco = len(data)
total_top25_value = sum(firm_value.values())

# ---- leaderboard ----
leaderboard = []
for f, v in firm_value.items():
    reach = len(firm_companies[f])
    pcts = list(firm_pct_in_co[f].values())
    avg_pct = sum(pcts) / len(pcts) if pcts else 0
    leaderboard.append({"firm": f, "value": v, "reach": reach,
                        "avg_pct": round(avg_pct, 2)})
leaderboard.sort(key=lambda x: x["value"], reverse=True)

# ---- Big Four headline ----
b4_vals = [x[3] for x in big4_combined_pct]
b4_avg = sum(b4_vals) / len(b4_vals)
b4_total_value = sum(firm_value[f] for f in BIG4)
b4_reach = {f: len(firm_companies[f]) for f in BIG4}

# ---- most dominated ----
dominated.sort(key=lambda d: d["pct"], reverse=True)

# ---- sector concentration ----
sec_b4 = defaultdict(list); sec_inst = defaultdict(list)
for e, b4row in zip(data, big4_combined_pct):
    sec = e.get("sector") or "—"
    sec_b4[sec].append(b4row[3])
    if e.get("institutional_pct"):
        sec_inst[sec].append(e["institutional_pct"])
sector = []
for s in sec_b4:
    sector.append({"sector": s, "n": len(sec_b4[s]),
                   "big4_avg": round(sum(sec_b4[s]) / len(sec_b4[s]), 2),
                   "inst_avg": round(sum(sec_inst[s]) / len(sec_inst[s]), 1) if sec_inst[s] else None})
sector.sort(key=lambda x: x["big4_avg"], reverse=True)

# ---- common ownership across competitors ----
by_tkr = {e["symbol"]: e for e in data}
GROUPS = [
    ("Big Banks", ["JPM", "BAC", "WFC", "C", "GS", "MS"]),
    ("Airlines", ["DAL", "UAL", "LUV", "AAL"]),
    ("Payments & Cards", ["V", "MA", "AXP", "PYPL"]),
    ("Big Tech", ["AAPL", "MSFT", "GOOGL", "AMZN", "META", "NVDA"]),
    ("Telecom", ["T", "VZ", "TMUS"]),
    ("Pharma", ["JNJ", "PFE", "MRK", "ABBV", "LLY"]),
]
common = []
for gname, tickers in GROUPS:
    tickers = [t for t in tickers if t in by_tkr]
    firms_pct = {}
    for f in BIG3:
        row = {}
        for t in tickers:
            row[t] = round(firm_pct_in_co[f].get(t, 0), 2)
        firms_pct[f] = row
    common.append({"group": gname, "tickers": tickers, "firms": firms_pct})

out = {
    "meta": {"nCompanies": nco, "nRows": sum(len(e["holders"]) for e in data),
             "totalTop25Value": total_top25_value},
    "big4": {"firms": BIG4, "combinedAvgPct": round(b4_avg, 2),
             "totalValue": b4_total_value, "indexTotalTop25Value": total_top25_value,
             "sharePct": round(b4_total_value / total_top25_value * 100, 1),
             "reach": b4_reach, "big3AllPresent": big3_all_present},
    "leaderboard": leaderboard[:18],
    "numberOne": n1_counter.most_common(12),
    "dominated": dominated[:15],
    "sector": sector,
    "commonOwnership": common,
}
json.dump(out, open("ftm_analysis.json", "w"))

# ---- print findings ----
T = 1e12; B = 1e9
print(f"Companies: {nco} | Top-25 positions total value: ${total_top25_value/T:.2f}T")
print(f"\nBIG FOUR (Vanguard, BlackRock, State Street, Geode):")
print(f"  Combined avg stake per company: {b4_avg:.1f}%")
print(f"  Combined reported value: ${b4_total_value/T:.2f}T  ({out['big4']['sharePct']}% of all top-25 value)")
print(f"  Reach: {b4_reach}")
print(f"  Companies where all of Vanguard+BlackRock+State Street present: {big3_all_present}/{nco}")
print(f"\nLEADERBOARD (top 12 by $ controlled):")
for x in leaderboard[:12]:
    print(f"  {x['firm']:22} ${x['value']/T:5.2f}T   reach {x['reach']:3d}   avg {x['avg_pct']}%")
print(f"\n#1 HOLDER TALLY:")
for f, c in n1_counter.most_common(8):
    print(f"  {f:22} #1 in {c} companies")
print(f"\nMOST DOMINATED (single holder):")
for d in dominated[:10]:
    print(f"  {d['ticker']:6} {d['company'][:26]:26} {d['pct']:5.1f}%  {d['holder']}")
print(f"\nSECTOR (Big4 combined avg):")
for s in sector:
    print(f"  {s['sector']:24} Big4 {s['big4_avg']:4.1f}%   inst {s['inst_avg']}%   (n={s['n']})")
print(f"\nCOMMON OWNERSHIP sample (Big Banks):")
cb = common[0]
for f, row in cb["firms"].items():
    print(f"  {f:14} " + "  ".join(f"{t} {row[t]}%" for t in cb["tickers"]))
