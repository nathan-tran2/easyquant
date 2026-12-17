"""Alternative signals for Stock Overflow, run nightly by GitHub Actions after update_data.py.

1. attention.json: weekly English-Wikipedia page views per company since July 2015
   (a free, hindsight-free measure of public attention).
2. ledger.json: a forecasting ledger. Every weekday, each forecaster predicts the chance that each
   watchlist ticker closes higher in 1, 5 and 20 trading days. Predictions are appended, never edited,
   and git history timestamps them. The site grades them against later closes in data.json.
   Forecasters: simple baselines always; Claude and/or another model only if API keys are set as
   repository secrets (ANTHROPIC_API_KEY, OPENAI_API_KEY with OPENAI_MODEL).
"""
import json, os, time, urllib.parse, urllib.request
from datetime import date, datetime, timedelta, timezone

UA = {"User-Agent": "StockOverflow/1.0 (https://github.com/nathan-tran2/easyquant; research project)"}

# Several titles per company: the API counts exact titles only, so renamed articles are summed.
WIKI = {
    "AAPL": ["Apple_Inc."], "AMD": ["AMD", "Advanced_Micro_Devices"], "AMZN": ["Amazon_(company)", "Amazon.com"],
    "BABA": ["Alibaba_Group"], "BAC": ["Bank_of_America"], "BBY": ["Best_Buy"], "C": ["Citigroup"],
    "FB": ["Meta_Platforms", "Facebook,_Inc."], "GE": ["General_Electric", "GE_Aerospace"], "GM": ["General_Motors"],
    "GOOG": ["Google", "Alphabet_Inc."], "JPM": ["JPMorgan_Chase"], "MA": ["Mastercard"], "MSFT": ["Microsoft"],
    "NVDA": ["Nvidia"], "ORCL": ["Oracle_Corporation"], "PFE": ["Pfizer"], "RRC": ["Range_Resources"],
    "SBUX": ["Starbucks"], "T": ["AT&T"], "UAA": ["Under_Armour"], "WMT": ["Walmart"], "XOM": ["ExxonMobil"],
    "TSLA": ["Tesla,_Inc.", "Tesla_Motors"], "AVGO": ["Broadcom", "Broadcom_Inc."], "NFLX": ["Netflix"],
    "COST": ["Costco"], "LLY": ["Eli_Lilly_and_Company"], "V": ["Visa_Inc."], "UNH": ["UnitedHealth_Group"],
    "HD": ["The_Home_Depot", "Home_Depot"], "KO": ["The_Coca-Cola_Company", "Coca-Cola_Company"], "PEP": ["PepsiCo"],
    "JNJ": ["Johnson_&_Johnson"], "PG": ["Procter_&_Gamble"], "DIS": ["The_Walt_Disney_Company"],
    "NKE": ["Nike,_Inc.", "Nike"], "ADDYY": ["Adidas"], "WFC": ["Wells_Fargo"], "PYPL": ["PayPal"], "IBM": ["IBM"],
    "INTC": ["Intel"], "CSCO": ["Cisco", "Cisco_Systems"], "CRM": ["Salesforce", "Salesforce.com"],
    "ADBE": ["Adobe_Inc.", "Adobe_Systems"], "QCOM": ["Qualcomm"], "TSM": ["TSMC"], "UBER": ["Uber"],
    "RBLX": ["Roblox_Corporation"], "PLTR": ["Palantir_Technologies"],
}
WATCH = ["SPY", "QQQ", "AAPL", "MSFT", "NVDA", "AMZN", "GOOG", "FB", "TSLA", "AVGO", "JPM", "WMT", "COST",
         "LLY", "NFLX", "NKE", "ADDYY", "WFC", "PYPL", "RBLX", "XOM", "DIS"]
HORIZONS = [1, 5, 20]


def get_json(url, headers=None, data=None, timeout=60):
    req = urllib.request.Request(url, data=data, headers={**UA, **(headers or {})})
    return json.loads(urllib.request.urlopen(req, timeout=timeout).read().decode())


def attention():
    end = (date.today() - timedelta(days=1)).strftime("%Y%m%d")
    out = {}
    for tk, titles in WIKI.items():
        daily = {}
        for t in titles:
            url = ("https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/en.wikipedia/all-access/user/"
                   f"{urllib.parse.quote(t, safe='')}/daily/20150701/{end}")
            try:
                for it in get_json(url)["items"]:
                    d = it["timestamp"][:8]
                    daily[d] = daily.get(d, 0) + it["views"]
            except Exception as e:  # noqa: BLE001
                print("wiki miss", tk, t, str(e)[:80])
            time.sleep(0.2)
        if not daily:
            continue
        weeks = {}
        for d, v in daily.items():
            dt = date(int(d[:4]), int(d[4:6]), int(d[6:]))
            wk = (dt - timedelta(days=dt.weekday())).isoformat()  # Monday of that week
            weeks[wk] = weeks.get(wk, 0) + v
        ks = sorted(weeks)
        out[tk] = {"w0": ks[0], "v": [weeks[k] for k in ks]}
        print("wiki ok", tk, ks[0], ks[-1], sum(weeks.values()))
    json.dump({"updated": datetime.now(timezone.utc).isoformat(timespec="minutes"), "weeks": out},
              open("attention.json", "w"), separators=(",", ":"))


def closes(data, tk):
    t = data["tickers"].get(tk)
    if not t:
        return []
    cal = data["cal"]
    return [(cal[t["s"] + i], x) for i, x in enumerate(t["c"]) if x is not None]


def ask_claude(prompt):
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        return None
    body = json.dumps({"model": os.environ.get("CLAUDE_MODEL") or "claude-sonnet-5-5", "max_tokens": 2000,
                       "messages": [{"role": "user", "content": prompt}]}).encode()
    r = get_json("https://api.anthropic.com/v1/messages", {"x-api-key": key, "anthropic-version": "2023-06-01",
                                                           "content-type": "application/json"}, body, 120)
    return "".join(b.get("text", "") for b in r.get("content", []))


def ask_openai(prompt):
    key, model = os.environ.get("OPENAI_API_KEY"), os.environ.get("OPENAI_MODEL")
    if not key or not model:
        return None
    body = json.dumps({"model": model, "messages": [{"role": "user", "content": prompt}]}).encode()
    r = get_json("https://api.openai.com/v1/chat/completions", {"Authorization": f"Bearer {key}",
                                                                 "content-type": "application/json"}, body, 120)
    return r["choices"][0]["message"]["content"]


def parse_probs(text):
    try:
        a, b = text.index("{"), text.rindex("}") + 1
        obj = json.loads(text[a:b])
        out = {}
        for tk, v in obj.items():
            if tk in WATCH and isinstance(v, dict):
                out[tk] = {str(h): max(0.0, min(1.0, float(v.get(str(h), v.get(h, 0.5))))) for h in HORIZONS}
        return out
    except Exception:  # noqa: BLE001
        return {}


def ledger():
    data = json.load(open("data.json"))
    asof = closes(data, "SPY")[-1][0]  # last day with a real SPY close
    led = json.load(open("ledger.json")) if os.path.exists("ledger.json") else {"preds": []}
    from zoneinfo import ZoneInfo
    today_et = datetime.now(ZoneInfo("America/New_York")).date().isoformat()
    if asof != today_et:
        # Only predict from today's close, made the same evening, so no outcome is already known.
        print(f"ledger: latest close is {asof}, not today ({today_et}); skipping so nothing is predicted after the fact")
        return
    if any(p["asof"] == asof for p in led["preds"]):
        print("ledger: already have predictions for", asof)
        return
    made = datetime.now(timezone.utc).isoformat(timespec="minutes")
    rows, lines = [], []
    for tk in WATCH:
        c = closes(data, tk)
        if len(c) < 260 or c[-1][0] != asof:
            continue
        px = [x for _, x in c]
        r = lambda n: px[-1] / px[-1 - n] - 1  # noqa: E731
        ma200 = sum(px[-200:]) / 200
        rows.append((tk, px, r, ma200))
        lines.append(f"{tk}: last {px[-1]:.2f}; 1d {r(1):+.2%}, 5d {r(5):+.2%}, 1m {r(21):+.2%}, 3m {r(63):+.2%}, "
                     f"12m {r(252):+.2%}; {'above' if px[-1] > ma200 else 'below'} its 200-day average")
    preds = []
    for tk, px, r, ma200 in rows:
        mom = px[-22] / px[-253] - 1
        for h in HORIZONS:
            preds += [
                {"asof": asof, "made": made, "src": "Always up", "tk": tk, "h": h, "p": 0.55},
                {"asof": asof, "made": made, "src": "Trend rule", "tk": tk, "h": h, "p": 0.6 if px[-1] > ma200 else 0.4},
                {"asof": asof, "made": made, "src": "Momentum rule", "tk": tk, "h": h, "p": 0.6 if mom > 0 else 0.4},
            ]
    prompt = ("You are one forecaster in a public, graded forecasting ledger. Using only the data below (closing prices "
              f"through {asof}) and your general knowledge, give the probability that each ticker's close will be HIGHER "
              f"than its {asof} close after 1, 5 and 20 trading days. Be calibrated: 0.5 means no view. Return ONLY JSON "
              'like {"AAPL":{"1":0.52,"5":0.55,"20":0.58}, ...} for every ticker listed.\n\n' + "\n".join(lines))
    for name, fn in [("Claude", ask_claude), ("Other AI", ask_openai)]:
        try:
            txt = fn(prompt)
        except Exception as e:  # noqa: BLE001
            print(name, "error", str(e)[:120])
            txt = None
        if not txt:
            continue
        label = name if name == "Claude" else os.environ.get("OPENAI_MODEL", name)
        for tk, hp in parse_probs(txt).items():
            for h in HORIZONS:
                preds.append({"asof": asof, "made": made, "src": label, "tk": tk, "h": h, "p": round(hp[str(h)], 3)})
        print(name, "ok")
    led["preds"] += preds
    led["updated"] = made
    json.dump(led, open("ledger.json", "w"), separators=(",", ":"))
    print("ledger: added", len(preds), "predictions for", asof)


if __name__ == "__main__":
    for step in (ledger, attention):
        try:
            step()
        except Exception as e:  # noqa: BLE001
            print(step.__name__, "failed:", e)
