"""Earnings-day dates for the site's single stocks, from SEC EDGAR (8-K filings with Item 2.02, "Results of Operations").

Writes earnings.json: {updated, source, events: {ticker: [YYYY-MM-DD, ...]}} using each filing's acceptance date.
SEC asks for a descriptive User-Agent with contact info and at most 10 requests per second.
"""
import json, time, urllib.request
from datetime import datetime, timezone

UA = {"User-Agent": "Stock Overflow student research (github.com/nathan-tran2/easyquant) nathan-tran2@users.noreply.github.com"}
STOCKS = ["AAPL", "AMD", "AMZN", "BABA", "BAC", "BBY", "C", "META", "GE", "GM", "GOOG", "JPM", "MA", "MSFT", "NVDA", "ORCL", "PFE",
          "SBUX", "T", "UAA", "WMT", "XOM", "TSLA", "AVGO", "NFLX", "COST", "LLY", "V", "UNH", "HD", "KO", "PEP", "JNJ", "PG", "DIS",
          "NKE", "WFC", "PYPL", "IBM", "INTC", "CSCO", "CRM", "ADBE", "QCOM", "UBER"]


def get(url):
    for attempt in range(4):
        try:
            return json.loads(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read())
        except Exception as e:  # noqa: BLE001
            print("retry", url, e); time.sleep(3 * (attempt + 1))
    return None


def dates_from(block):
    out = []
    for form, items, acc in zip(block.get("form", []), block.get("items", []), block.get("acceptanceDateTime", [])):
        if form in ("8-K", "8-K/A") and "2.02" in (items or "").split(","):
            out.append(acc[:10])
    return out


def main():
    tick = get("https://www.sec.gov/files/company_tickers.json") or {}
    cik = {v["ticker"]: str(v["cik_str"]).zfill(10) for v in tick.values()}
    events = {}
    for t in STOCKS:
        c = cik.get(t) or cik.get(t.replace("GOOG", "GOOGL"))
        if not c:
            print("no cik", t); continue
        sub = get(f"https://data.sec.gov/submissions/CIK{c}.json"); time.sleep(0.2)
        if not sub:
            continue
        ds = dates_from(sub["filings"]["recent"])
        for f in sub["filings"].get("files", []):  # older filings live in extra files
            old = get("https://data.sec.gov/submissions/" + f["name"]); time.sleep(0.2)
            if old:
                ds += dates_from(old)
        events["FB" if t == "META" else t] = sorted(set(ds))
        print(t, len(ds), min(ds) if ds else "-", flush=True)
    if len(events) < 20:
        raise SystemExit(f"only {len(events)} stocks, not writing")
    json.dump({"updated": datetime.now(timezone.utc).isoformat(timespec="minutes"), "source": "SEC EDGAR submissions API, 8-K Item 2.02",
               "events": events}, open("earnings.json", "w"), separators=(",", ":"))


if __name__ == "__main__":
    main()
