"""Full pull: top-25 institutional holders for every S&P 500 constituent."""
import json, time, random, sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from ftm_lib import parse_sp500, fetch_holders

const = parse_sp500()
print(f"Constituents: {len(const)}", flush=True)

results = {}
failures = []


def work(c):
    sym = c["symbol"]
    for attempt in range(3):
        r = fetch_holders(sym, limit=25)
        if r.get("ok"):
            r.update(company=c["company"], sector=c["sector"], sub_industry=c["sub_industry"])
            return sym, r
        time.sleep(1.5 + random.random() * 1.5)
    r.update(company=c["company"], sector=c["sector"], sub_industry=c["sub_industry"])
    return sym, r


done = 0
with ThreadPoolExecutor(max_workers=6) as ex:
    futs = {ex.submit(work, c): c for c in const}
    for fut in as_completed(futs):
        sym, r = fut.result()
        results[sym] = r
        done += 1
        if not r.get("ok"):
            failures.append(sym)
        if done % 50 == 0 or done == len(const):
            print(f"  {done}/{len(const)} done, failures so far: {len(failures)}", flush=True)

# Order results to match constituent order
ordered = [results[c["symbol"]] for c in const if c["symbol"] in results]
total_rows = sum(len(r["holders"]) for r in ordered if r.get("ok"))
ok_count = sum(1 for r in ordered if r.get("ok"))

with open("ftm_data.json", "w") as f:
    json.dump(ordered, f)

print(f"\n=== SUMMARY ===", flush=True)
print(f"Companies with data: {ok_count}/{len(const)}", flush=True)
print(f"Total holder rows: {total_rows}", flush=True)
print(f"Failures ({len(failures)}): {sorted(failures)}", flush=True)
