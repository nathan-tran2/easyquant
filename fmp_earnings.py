"""Earnings history (date, EPS estimate vs. actual) for the site's single stocks, from Financial Modeling Prep.

Needs the repository secret FMP_API_KEY (Settings > Secrets and variables > Actions). The key never appears in the output.
Writes fmp_earnings.json: {updated, source, events: {ticker: [{d, est, act, rest, ract}, ...]}}.
How far back it goes depends on the FMP plan (free: about 5 years; Premium: about 30).
"""
import json, os, sys, time, urllib.request, urllib.parse
from datetime import datetime, timezone

from earnings import STOCKS

KEY = os.environ.get("FMP_API_KEY", "").strip()
URLS = ["https://financialmodelingprep.com/stable/earnings?symbol={t}&limit=1000&apikey={k}",
        "https://financialmodelingprep.com/api/v3/historical/earning_calendar/{t}?limit=1000&apikey={k}"]


def get(url):
    for attempt in range(3):
        try:
            return json.loads(urllib.request.urlopen(url, timeout=60).read())
        except Exception as e:  # noqa: BLE001
            print("retry", url.split("apikey=")[0], type(e).__name__); time.sleep(3 * (attempt + 1))
    return None


def num(x):
    try:
        return None if x is None else float(x)
    except (TypeError, ValueError):
        return None


def rows(data):
    out = []
    for r in data or []:
        d = (r.get("date") or "")[:10]
        est, act = num(r.get("epsEstimated")), num(r.get("epsActual", r.get("eps")))
        if d and est is not None and act is not None:
            out.append({"d": d, "est": est, "act": act,
                        "rest": num(r.get("revenueEstimated")), "ract": num(r.get("revenueActual", r.get("revenue")))})
    return sorted(out, key=lambda r: r["d"])


def main():
    if not KEY:
        sys.exit("FMP_API_KEY secret is not set")
    ev = {}
    for t in STOCKS:
        for u in URLS:
            data = get(u.format(t=urllib.parse.quote(t), k=KEY))
            if isinstance(data, list) and data:
                ev[t] = rows(data)
                break
        print(t, len(ev.get(t, [])), ev[t][0]["d"] if ev.get(t) else "-")
        time.sleep(0.5)  # well under any plan's rate limit
    json.dump({"updated": datetime.now(timezone.utc).strftime("%Y-%m-%d"), "source": "Financial Modeling Prep", "events": ev},
              open("fmp_earnings.json", "w"), separators=(",", ":"))


if __name__ == "__main__":
    main()
