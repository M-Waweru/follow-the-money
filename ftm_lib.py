"""Follow the Money - shared library: parse S&P 500 list + fetch Nasdaq institutional holders."""
import re, json, time, subprocess
from bs4 import BeautifulSoup

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"


def parse_sp500(html_path="sp500_wiki.html"):
    with open(html_path, "r", encoding="utf-8") as f:
        soup = BeautifulSoup(f.read(), "lxml")
    table = soup.find("table", {"id": "constituents"})
    rows = []
    for tr in table.find("tbody").find_all("tr")[1:]:
        cells = tr.find_all(["td", "th"])
        if len(cells) < 4:
            continue
        symbol = cells[0].get_text(strip=True)
        company = cells[1].get_text(strip=True)
        sector = cells[2].get_text(strip=True)
        subind = cells[3].get_text(strip=True)
        if symbol:
            rows.append({"symbol": symbol, "company": company,
                         "sector": sector, "sub_industry": subind})
    return rows


def _curl_json(url, timeout=30):
    """Fetch JSON via curl (honors proxy, mimics browser). Returns dict or None."""
    try:
        out = subprocess.run(
            ["curl", "-s", "--max-time", str(timeout), "-A", UA,
             "-H", "Accept: application/json, text/plain, */*",
             "-H", "Accept-Language: en-US,en;q=0.9",
             "-H", "Origin: https://www.nasdaq.com",
             "-H", "Referer: https://www.nasdaq.com/",
             url],
            capture_output=True, text=True, timeout=timeout + 10)
        if not out.stdout.strip():
            return None
        return json.loads(out.stdout)
    except Exception:
        return None


def _num(s):
    """Parse '1,426,283,914' or '$415,875,864' -> float, else None."""
    if s is None:
        return None
    s = str(s).replace(",", "").replace("$", "").replace("%", "").strip()
    if s in ("", "N/A", "--", "New"):
        return None
    try:
        return float(s)
    except ValueError:
        return None


# Holder-type classification. NOTE: Nasdaq's institutional-holdings feed lists only
# 13F institutional filers, so every holder here is institutional. This assigns a
# best-effort sub-type. Known-entity overrides first (cover the bulk of rows), then
# keyword heuristics, then a generic "Institution" default.
_OVERRIDES = [
    ("vanguard group", "Index/ETF Manager"),
    ("blackrock", "Index/ETF Manager"),
    ("state street", "Index/ETF Manager"),
    ("geode capital", "Index/ETF Manager"),
    ("charles schwab", "Index/ETF Manager"),
    ("fmr", "Investment Manager"),
    ("fidelity", "Investment Manager"),
    ("t. rowe price", "Investment Manager"),
    ("t rowe price", "Investment Manager"),
    ("price t rowe", "Investment Manager"),
    ("capital research", "Investment Manager"),
    ("capital world", "Investment Manager"),
    ("capital international", "Investment Manager"),
    ("wellington management", "Investment Manager"),
    ("jennison", "Investment Manager"),
    ("dodge & cox", "Investment Manager"),
    ("berkshire hathaway", "Holding Company"),
    ("norges bank", "Sovereign Wealth Fund"),
    ("northern trust", "Bank"),
    ("bank of new york mellon", "Bank"),
    ("bank of america", "Bank"),
    ("jpmorgan", "Bank"),
    ("j.p. morgan", "Bank"),
    ("morgan stanley", "Bank"),
    ("goldman sachs", "Bank"),
    ("wells fargo", "Bank"),
    ("ubs", "Bank"),
    ("deutsche bank", "Bank"),
    ("toronto dominion", "Bank"),
]


def classify(name):
    n = name.lower()
    for key, label in _OVERRIDES:
        if key in n:
            return label
    if any(k in n for k in ["etf", "index fund", "ishares", "spdr"]):
        return "Index/ETF Manager"
    if any(k in n for k in ["pension", "retirement", "teachers", "calpers", "calstrs", "employees' "]):
        return "Pension Fund"
    if any(k in n for k in ["insurance", "assurance", "life ins", "metlife", "prudential"]):
        return "Insurance"
    if any(k in n for k in ["bancorp", "bancshares", " bank", "bank ", "trust co"]):
        return "Bank"
    if any(k in n for k in ["hedge", "lp", "l.p.", "partners", "associates"]):
        return "Hedge Fund / Partnership"
    if any(k in n for k in ["capital", "asset", "advisors", "advisers", "management", "investment", "wealth", "global"]):
        return "Asset Manager"
    return "Institution"


def fetch_holders(symbol, limit=25):
    """Return dict with summary + list of top `limit` institutional holders."""
    sym = symbol.strip().upper()
    # Nasdaq API uses the plain symbol; dotted class shares work as-is (BRK.B)
    url = (f"https://api.nasdaq.com/api/company/{sym}/institutional-holdings"
           f"?limit={limit}&type=TOTAL&sortColumn=marketValue&sortOrder=DESC&assetclass=stocks")
    data = _curl_json(url)
    if not data or not data.get("data"):
        return {"symbol": symbol, "ok": False, "error": "no_data", "holders": []}
    d = data["data"]
    summary = d.get("ownershipSummary") or {}
    shares_out = None
    try:
        so = summary.get("ShareoutstandingTotal", {}).get("value")
        shares_out = _num(so)
        if shares_out:
            shares_out *= 1_000_000  # value is in millions
    except Exception:
        pass
    inst_pct = None
    try:
        inst_pct = _num(summary.get("SharesOutstandingPCT", {}).get("value"))
    except Exception:
        pass
    holders = []
    try:
        tbl = (d.get("holdingsTransactions") or {}).get("table") or {}
        for r in (tbl.get("rows") or [])[:limit]:
            shares = _num(r.get("sharesHeld"))
            mv = _num(r.get("marketValue"))  # in $1,000s
            name = (r.get("ownerName") or "").strip()
            pct = (shares / shares_out * 100) if (shares and shares_out) else None
            holders.append({
                "holder": name,
                "type": classify(name),
                "shares": shares,
                "pct_owned": round(pct, 4) if pct is not None else None,
                "market_value_usd": int(mv * 1000) if mv is not None else None,
                "date": r.get("date"),
            })
    except Exception as e:
        return {"symbol": symbol, "ok": False, "error": f"parse:{e}", "holders": []}
    return {"symbol": symbol, "ok": len(holders) > 0,
            "shares_outstanding": shares_out, "institutional_pct": inst_pct,
            "holders": holders}


if __name__ == "__main__":
    const = parse_sp500()
    print(f"Parsed {len(const)} constituents. First 3: {const[:3]}")
    print(f"Dotted tickers: {[c['symbol'] for c in const if '.' in c['symbol']]}")
    for sym in ["AAPL", "BRK.B", "BF.B", "JPM"]:
        time.sleep(1)
        r = fetch_holders(sym, limit=25)
        print(f"\n=== {sym} ok={r['ok']} shares_out={r.get('shares_outstanding')} "
              f"inst%={r.get('institutional_pct')} n_holders={len(r['holders'])}")
        for h in r["holders"][:3]:
            print("   ", h)
