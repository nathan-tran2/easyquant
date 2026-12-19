"""Earnings-day dates for the site's single stocks, from SEC EDGAR (8-K filings with Item 2.02, "Results of Operations").

Writes earnings.json: {updated, source, events: {ticker: [YYYY-MM-DD, ...]}} using each filing's acceptance date.
SEC asks for a descriptive User-Agent with contact info and at most 10 requests per second.
"""
import json, time, urllib.request
from datetime import datetime, timezone

UA = {"User-Agent": "Nathan Tran nathan-tran2@users.noreply.github.com", "Accept-Encoding": "identity"}
CIK = {"AAPL": 320193, "MSFT": 789019, "AMZN": 1018724, "NVDA": 1045810, "GOOG": 1652044, "META": 1326801, "TSLA": 1318605, "JPM": 19617,
       "BAC": 70858, "C": 831001, "WFC": 72971, "XOM": 34088, "KO": 21344, "PEP": 77476, "PG": 80424, "JNJ": 200406, "PFE": 78003,
       "WMT": 104169, "HD": 354950, "DIS": 1744489, "NKE": 320187, "INTC": 50863, "CSCO": 858877, "IBM": 51143, "ORCL": 1341439,
       "ADBE": 796343, "CRM": 1108524, "QCOM": 804328, "AMD": 2488, "AVGO": 1730168, "NFLX": 1065280, "COST": 909832, "LLY": 59478,
       "V": 1403161, "MA": 1141391, "UNH": 731766, "PYPL": 1633917, "UBER": 1543151, "SBUX": 829224, "T": 732717, "GE": 40545,
       "GM": 1467858, "BBY": 764478, "UAA": 1336917}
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
    cik = {t: str(c).zfill(10) for t, c in CIK.items()}
    events = {}
    for t in STOCKS:
        c = cik.get(t) or cik.get(t.replace("GOOG", "GOOGL"))
        if not c:
            print("no cik", t); continue
        sub = get(f"https://data.sec.gov/submissions/CIK{c}.json"); time.sleep(0.2)
        if not sub:
            continue
        if t not in sub.get("tickers", []) and not (t == "GOOG" and "GOOGL" in sub.get("tickers", [])):
            print("cik mismatch", t, sub.get("tickers")); continue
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
