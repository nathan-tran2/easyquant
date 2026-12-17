"""Can you profit by copying senators' stock trades? Run by GitHub Actions (needs Yahoo Finance access).

History: Senate Periodic Transaction Reports 2012-2020 from the open senate-stock-watcher-data project
(parsed from efdsearch.senate.gov). That archive has trade dates but not filing dates, so the fair
"copycat" test assumes you learn of each trade 45 days later, the STOCK Act's reporting deadline
(late filers exist, so even this can be slightly optimistic).

Recent trades: LuxAlgo/market-trackers-data (parsed from the House Clerk and Senate eFD).

Writes congress.json with an event study (stock return minus SPY after each trade), clustered by month
so many trades on the same news don't count as independent evidence.
"""
import gzip, json, math, re, time, urllib.request
from datetime import datetime, timedelta, timezone

UA = {"User-Agent": "StockOverflow/1.0 (research)"}
HIST = "https://raw.githubusercontent.com/timothycarambat/senate-stock-watcher-data/master/aggregate/all_transactions.json"
RECENT = "https://raw.githubusercontent.com/LuxAlgo/market-trackers-data/main/congress/trades/snapshot.json.gz"
HORIZONS = [20, 60, 120]
LAG_DAYS = 45


def fetch(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120).read()


def prices(tickers):
    import yfinance as yf
    out = {}
    tickers = sorted(set(tickers))
    for i in range(0, len(tickers), 80):
        chunk = tickers[i:i + 80]
        for attempt in range(3):
            try:
                df = yf.download(chunk, start="2011-12-01", end="2021-12-31", auto_adjust=True, progress=False,
                                 group_by="ticker", threads=True)
                break
            except Exception as e:  # noqa: BLE001
                print("download error", e)
                time.sleep(5)
        else:
            continue
        for t in chunk:
            try:
                s = (df[t]["Close"] if len(chunk) > 1 else df["Close"]).dropna()
                if len(s) > 150:
                    out[t] = (s.index.strftime("%Y-%m-%d").tolist(), s.tolist())
            except Exception:  # noqa: BLE001
                pass
        print("prices", i + len(chunk), "/", len(tickers), "have", len(out))
        time.sleep(1)
    return out


def idx_on_or_after(dates, d):
    lo, hi = 0, len(dates)
    while lo < hi:
        m = (lo + hi) // 2
        if dates[m] < d:
            lo = m + 1
        else:
            hi = m
    return lo if lo < len(dates) else None


def study(trades, P, spy, lag):
    """Calendar-time portfolio: each day, hold (equal weight) every stock entered in the last h trading days.
    Its daily return minus SPY's is one series, so overlapping trades are not double-counted as evidence."""
    sd_i = {d: k for k, d in enumerate(spy[0])}
    res = {}
    for h in HORIZONS:
        legs = {}  # SPY day index -> list of daily returns of active positions (sign-adjusted)
        n = 0
        per_trade = []
        for t in trades:
            if t["tk"] not in P:
                continue
            d, c = P[t["tk"]]
            start = (datetime.strptime(t["date"], "%Y-%m-%d") + timedelta(days=lag)).strftime("%Y-%m-%d")
            i = idx_on_or_after(d, start)
            if i is None or i + h >= len(d):
                continue
            ok = False
            for k in range(i + 1, i + h + 1):
                j = sd_i.get(d[k])
                if j is None or j == 0:
                    continue
                r = c[k] / c[k - 1] - 1
                if not math.isfinite(r) or abs(r) > 1:
                    continue
                legs.setdefault(j, []).append(r * t["side"] - (spy[1][j] / spy[1][j - 1] - 1) * t["side"])
                ok = True
            if ok:
                n += 1
                j0 = sd_i.get(d[i])
                if j0 is not None and j0 + h < len(spy[0]):
                    per_trade.append(((c[i + h] / c[i] - 1) - (spy[1][j0 + h] / spy[1][j0] - 1)) * t["side"])
        daily = [sum(v) / len(v) for j, v in sorted(legs.items()) if len(v) >= 5]
        if len(daily) < 250:
            continue
        mu = sum(daily) / len(daily)
        sd = math.sqrt(sum((x - mu) ** 2 for x in daily) / (len(daily) - 1))
        res[str(h)] = {"trades": n, "days": len(daily), "excess_per_year": mu * 252,
                       "t": mu / (sd / math.sqrt(len(daily))) if sd else 0,
                       "avg_trade_excess": sum(per_trade) / len(per_trade) if per_trade else None,
                       "hit": sum(x > 0 for x in per_trade) / len(per_trade) if per_trade else None}
    return res


def main():
    raw = json.loads(fetch(HIST))
    trades = []
    for r in raw:
        tk = (r.get("ticker") or "").strip().upper()
        typ = r.get("type") or ""
        if not re.fullmatch(r"[A-Z]{1,5}", tk) or (r.get("asset_type") or "") != "Stock":
            continue
        side = 1 if typ == "Purchase" else -1 if typ.startswith("Sale") else 0
        if not side:
            continue
        try:
            d = datetime.strptime(r["transaction_date"], "%m/%d/%Y").strftime("%Y-%m-%d")
        except Exception:  # noqa: BLE001
            continue
        big = (r.get("amount") or "").replace(",", "")
        big = any(x in big for x in ("$50001", "$100001", "$250001", "$500001", "$1000001", "$5000001"))
        trades.append({"tk": tk, "date": d, "side": side, "big": big, "who": r.get("senator", "")})
    print("usable trades", len(trades))
    P = prices([t["tk"] for t in trades] + ["SPY"])
    spy = P.get("SPY")
    if not spy:
        raise SystemExit("no SPY prices")
    buys = [t for t in trades if t["side"] == 1]
    sells = [t for t in trades if t["side"] == -1]
    out = {
        "updated": datetime.now(timezone.utc).isoformat(timespec="minutes"),
        "source": "Senate PTRs 2012-2020 (senate-stock-watcher-data), prices from Yahoo Finance",
        "n_trades": len(trades), "n_priced": sum(1 for t in trades if t["tk"] in P),
        "period": [min(t["date"] for t in trades), max(t["date"] for t in trades)],
        "lag_days": LAG_DAYS,
        "results": {
            "buy_trade_date": study(buys, P, spy, 0),        # what the senator got (you can't copy this)
            "buy_copy": study(buys, P, spy, LAG_DAYS),       # what a copier could get
            "big_buy_copy": study([t for t in buys if t["big"]], P, spy, LAG_DAYS),
            "sell_trade_date": study(sells, P, spy, 0),      # sign flipped: positive = stock lagged after the sale
            "sell_copy": study(sells, P, spy, LAG_DAYS),
        },
    }
    try:
        rec = json.loads(gzip.decompress(fetch(RECENT)))
        rec = sorted(rec, key=lambda r: r.get("filedAt") or "", reverse=True)[:60]
        out["recent"] = [{"filed": r.get("filedAt"), "traded": r.get("transactedAt"), "tk": r.get("ticker"),
                          "side": r.get("side"), "amount": (r.get("amountRange") or {}).get("text"),
                          "who": (r.get("member") or {}).get("name"), "party": (r.get("member") or {}).get("party"),
                          "chamber": r.get("chamber"), "url": (r.get("provenance") or {}).get("sourceUrl")} for r in rec]
    except Exception as e:  # noqa: BLE001
        print("recent error", e)
    json.dump(out, open("congress.json", "w"), separators=(",", ":"))
    print(json.dumps(out["results"], indent=1))


if __name__ == "__main__":
    main()
