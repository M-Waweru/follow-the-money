import json, subprocess
from ftm_lib import classify, parse_sp500

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0 Safari/537.36"

def sh(cmd):
    return subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=60).stdout

# cookie + crumb
sh(f'curl -s -c yc.txt -A "{UA}" "https://fc.yahoo.com" -o /dev/null --max-time 15')
crumb = sh(f'curl -s -b yc.txt -A "{UA}" --max-time 15 "https://query1.finance.yahoo.com/v1/test/getcrumb"').strip()
raw = sh(f'curl -s -b yc.txt -A "{UA}" --max-time 25 '
         f'"https://query2.finance.yahoo.com/v10/finance/quoteSummary/BF-B?'
         f'modules=institutionOwnership%2CdefaultKeyStatistics&crumb={crumb}"')
j = json.loads(raw)
res = j["quoteSummary"]["result"][0]
ks = res.get("defaultKeyStatistics", {})
shares_out = (ks.get("sharesOutstanding") or {}).get("raw")
olist = res["institutionOwnership"]["ownershipList"]

holders = []
for o in olist:
    name = o.get("organization", "").strip()
    shares = (o.get("position") or {}).get("raw")
    pct = (o.get("pctHeld") or {}).get("raw")
    val = (o.get("value") or {}).get("raw")
    date = (o.get("reportDate") or {}).get("fmt")
    holders.append({
        "holder": name, "type": classify(name),
        "shares": float(shares) if shares is not None else None,
        "pct_owned": round(pct * 100, 4) if pct is not None else None,
        "market_value_usd": int(val) if val is not None else None,
        "date": "/".join([date.split("-")[1], date.split("-")[2], date.split("-")[0]]) if date else None,
        "source": "Yahoo Finance",
    })

const = {c["symbol"]: c for c in parse_sp500()}
c = const["BF.B"]
entry = {
    "symbol": "BF.B", "ok": len(holders) > 0,
    "shares_outstanding": float(shares_out) if shares_out else None,
    "institutional_pct": None, "holders": holders,
    "company": c["company"], "sector": c["sector"], "sub_industry": c["sub_industry"],
    "source_note": "Top holders from Yahoo Finance (Nasdaq had no record); fewer than 25 available.",
}

data = json.load(open("ftm_data.json"))
for i, e in enumerate(data):
    if e.get("symbol") == "BF.B":
        data[i] = entry; break
json.dump(data, open("ftm_data.json", "w"))
ok = sum(1 for e in data if e.get("ok"))
rows = sum(len(e["holders"]) for e in data if e.get("ok"))
gaps = [e["symbol"] for e in data if not e.get("ok")]
print(f"BF.B patched: {len(holders)} holders, shares_out={shares_out}")
print("e.g.", holders[0])
print(f"FINAL -> companies with data {ok}/{len(data)}, total rows {rows}, gaps {gaps}")
