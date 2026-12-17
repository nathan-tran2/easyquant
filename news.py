"""News tone study input: GDELT daily news tone and volume per company, 2017 -> today.

GDELT (gdeltproject.org) scores the tone of news articles worldwide. For each company we ask for
articles that mention it together with stock / shares / earnings, and keep the daily average tone
and the share of all coverage. Writes news.json: {updated, source, firms: {tk: {d: [YYYY-MM-DD], tone: [...], vol: [...]}}}.
"""
import json, time, urllib.parse, urllib.request
from datetime import date, datetime, timezone

NAMES = {
    "AAPL": "Apple", "AMD": "AMD", "AMZN": "Amazon", "BABA": "Alibaba", "BAC": "Bank of America", "BBY": "Best Buy",
    "C": "Citigroup", "FB": "Facebook OR Meta Platforms", "GE": "General Electric", "GM": "General Motors",
    "GOOG": "Alphabet OR Google", "JPM": "JPMorgan", "MA": "Mastercard", "MSFT": "Microsoft", "NVDA": "Nvidia",
    "ORCL": "Oracle", "PFE": "Pfizer", "SBUX": "Starbucks", "T": "AT&T", "UAA": "Under Armour", "WMT": "Walmart",
    "XOM": "Exxon", "TSLA": "Tesla", "AVGO": "Broadcom", "NFLX": "Netflix", "COST": "Costco", "LLY": "Eli Lilly",
    "V": "Visa", "UNH": "UnitedHealth", "HD": "Home Depot", "KO": "Coca-Cola", "PEP": "PepsiCo",
    "JNJ": "Johnson & Johnson", "PG": "Procter & Gamble", "DIS": "Disney", "NKE": "Nike", "WFC": "Wells Fargo",
    "PYPL": "PayPal", "IBM": "IBM", "INTC": "Intel", "CSCO": "Cisco", "CRM": "Salesforce", "ADBE": "Adobe",
    "QCOM": "Qualcomm", "TSM": "TSMC", "UBER": "Uber",
}
API = "https://api.gdeltproject.org/api/v2/doc/doc"
UA = {"User-Agent": "stock-overflow-research (github.com/nathan-tran2/easyquant)"}


def query(name):
    names = [n.strip() for n in name.split(" OR ")]
    who = names[0] if len(names) == 1 else "(" + " OR ".join(f'"{n}"' for n in names) + ")"
    if len(names) == 1:
        who = f'"{who}"'
    return f"{who} (stock OR shares OR earnings) sourcelang:english"


def timeline(q, mode, start, end):
    url = API + "?" + urllib.parse.urlencode({"query": q, "mode": mode, "format": "json", "timelinesmooth": 0,
                                               "startdatetime": start + "000000", "enddatetime": end + "235959"})
    for attempt in range(4):
        try:
            raw = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120).read().decode()
            js = json.loads(raw)
            out = {}
            for s in js.get("timeline", []):
                for p in s.get("data", []):
                    out[p["date"][:8]] = out.get(p["date"][:8], []) + [p["value"]]
            return {k: sum(v) / len(v) for k, v in out.items()}
        except Exception as e:  # noqa: BLE001
            print("retry", mode, q[:40], str(e)[:100])
            time.sleep(10 * (attempt + 1))
    return {}


def main():
    today = date.today()
    firms = {}
    for tk, name in NAMES.items():
        q = query(name)
        tone, vol = {}, {}
        for y in range(2017, today.year + 1):  # one year per call keeps daily resolution
            s, e = f"{y}0101", (f"{y}1231" if y < today.year else today.strftime("%Y%m%d"))
            tone.update(timeline(q, "timelinetone", s, e)); time.sleep(6)
            vol.update(timeline(q, "timelinevol", s, e)); time.sleep(6)
        ds = sorted(set(tone) | set(vol))
        if len(ds) < 300:
            print("thin", tk, len(ds)); continue
        firms[tk] = {"d": [f"{d[:4]}-{d[4:6]}-{d[6:]}" for d in ds],
                     "tone": [round(tone[d], 3) if d in tone else None for d in ds],
                     "vol": [round(vol[d], 5) if d in vol else None for d in ds]}
        print("ok", tk, ds[0], ds[-1], len(ds), flush=True)
    if len(firms) < 10:
        raise SystemExit(f"only {len(firms)} firms, not writing")
    json.dump({"updated": datetime.now(timezone.utc).isoformat(timespec="minutes"),
               "source": "GDELT DOC 2.0 API, daily average tone and share of coverage", "firms": firms},
              open("news.json", "w"), separators=(",", ":"))


if __name__ == "__main__":
    main()
