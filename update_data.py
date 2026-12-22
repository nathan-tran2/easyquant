"""Nightly data refresh for Stock Overflow.

Runs in GitHub Actions (which can reach Yahoo Finance and Stooq). It keeps the
existing data.json as a fallback, downloads fresh adjusted daily prices for every
ticker in UNIVERSE, and writes data.json in the format the site expects:
{cal, tickers:{K:{label,kind,s,c,o?}}, vix:{s,c}, spm:{d,p,dv,cpi}, meta:{...}}
"""
import csv, io, json, math, time, urllib.request
from datetime import datetime, timezone

START = "1989-12-01"

# key: (Yahoo symbol, label, kind)
UNIVERSE = {
    # broad funds
    "SPY": ("SPY", "SPDR S&P 500 ETF (index fund)", "ETF"),
    "QQQ": ("QQQ", "Invesco QQQ (Nasdaq-100)", "ETF"),
    "IWM": ("IWM", "iShares Russell 2000 (small caps)", "ETF"),
    "DIA": ("DIA", "SPDR Dow Jones Industrial Average", "ETF"),
    "VTI": ("VTI", "Vanguard Total Stock Market", "ETF"),
    "VXUS": ("VXUS", "Vanguard Total International Stock", "ETF"),
    "EFA": ("EFA", "iShares MSCI EAFE (developed markets)", "ETF"),
    "EEM": ("EEM", "iShares MSCI Emerging Markets", "ETF"),
    "BND": ("BND", "Vanguard Total Bond Market", "ETF"),
    "AGG": ("AGG", "iShares Core U.S. Aggregate Bond", "ETF"),
    "TLT": ("TLT", "iShares 20+ Year Treasury Bond", "ETF"),
    "IEF": ("IEF", "iShares 7-10 Year Treasury Bond", "ETF"),
    "SHY": ("SHY", "iShares 1-3 Year Treasury Bond", "ETF"),
    "SGOV": ("SGOV", "iShares 0-3 Month Treasury Bond", "ETF"),
    "GLD": ("GLD", "SPDR Gold Shares", "ETF"),
    "VNQ": ("VNQ", "Vanguard Real Estate", "ETF"),
    # sector funds (a fixed list, so no hindsight in which ones exist)
    "XLK": ("XLK", "Technology Select Sector SPDR", "Sector ETF"),
    "XLF": ("XLF", "Financial Select Sector SPDR", "Sector ETF"),
    "XLE": ("XLE", "Energy Select Sector SPDR", "Sector ETF"),
    "XLV": ("XLV", "Health Care Select Sector SPDR", "Sector ETF"),
    "XLY": ("XLY", "Consumer Discretionary Select Sector SPDR", "Sector ETF"),
    "XLP": ("XLP", "Consumer Staples Select Sector SPDR", "Sector ETF"),
    "XLI": ("XLI", "Industrial Select Sector SPDR", "Sector ETF"),
    "XLU": ("XLU", "Utilities Select Sector SPDR", "Sector ETF"),
    "XLB": ("XLB", "Materials Select Sector SPDR", "Sector ETF"),
    "XLRE": ("XLRE", "Real Estate Select Sector SPDR", "Sector ETF"),
    "XLC": ("XLC", "Communication Services Select Sector SPDR", "Sector ETF"),
    # original stocks (refreshed where they still trade)
    "AAPL": ("AAPL", "Apple", "Stock"), "AMD": ("AMD", "AMD", "Stock"), "AMZN": ("AMZN", "Amazon", "Stock"),
    "BABA": ("BABA", "Alibaba", "Stock"), "BAC": ("BAC", "Bank of America", "Stock"), "BBY": ("BBY", "Best Buy", "Stock"),
    "C": ("C", "Citigroup", "Stock"), "FB": ("META", "Meta (Facebook)", "Stock"), "GE": ("GE", "General Electric", "Stock"),
    "GM": ("GM", "General Motors", "Stock"), "GOOG": ("GOOG", "Google (Alphabet)", "Stock"), "JPM": ("JPM", "JPMorgan Chase", "Stock"),
    "MA": ("MA", "Mastercard", "Stock"), "MSFT": ("MSFT", "Microsoft", "Stock"), "NVDA": ("NVDA", "NVIDIA", "Stock"),
    "ORCL": ("ORCL", "Oracle", "Stock"), "PFE": ("PFE", "Pfizer", "Stock"), "RRC": ("RRC", "Range Resources", "Stock"),
    "SBUX": ("SBUX", "Starbucks", "Stock"), "T": ("T", "AT&T", "Stock"), "UAA": ("UAA", "Under Armour", "Stock"),
    "WMT": ("WMT", "Walmart", "Stock"), "XOM": ("XOM", "ExxonMobil", "Stock"),
    # newer and widely followed names
    "TSLA": ("TSLA", "Tesla", "Stock"), "AVGO": ("AVGO", "Broadcom", "Stock"), "NFLX": ("NFLX", "Netflix", "Stock"),
    "COST": ("COST", "Costco", "Stock"), "LLY": ("LLY", "Eli Lilly", "Stock"), "V": ("V", "Visa", "Stock"),
    "UNH": ("UNH", "UnitedHealth", "Stock"), "HD": ("HD", "Home Depot", "Stock"), "KO": ("KO", "Coca-Cola", "Stock"),
    "PEP": ("PEP", "PepsiCo", "Stock"), "JNJ": ("JNJ", "Johnson & Johnson", "Stock"), "PG": ("PG", "Procter & Gamble", "Stock"),
    "DIS": ("DIS", "Disney", "Stock"), "NKE": ("NKE", "Nike", "Stock"), "ADDYY": ("ADDYY", "adidas (U.S. ADR)", "Stock"),
    "WFC": ("WFC", "Wells Fargo", "Stock"), "PYPL": ("PYPL", "PayPal", "Stock"), "IBM": ("IBM", "IBM", "Stock"),
    "INTC": ("INTC", "Intel", "Stock"), "CSCO": ("CSCO", "Cisco", "Stock"), "CRM": ("CRM", "Salesforce", "Stock"),
    "ADBE": ("ADBE", "Adobe", "Stock"), "QCOM": ("QCOM", "Qualcomm", "Stock"), "TSM": ("TSM", "TSMC (U.S. ADR)", "Stock"),
    "UBER": ("UBER", "Uber", "Stock"), "RBLX": ("RBLX", "Roblox", "Stock"), "PLTR": ("PLTR", "Palantir", "Stock"),
}
KEEP_OPENS = {"SPY", "QQQ", "GOOG", "NVDA", "ORCL", "AAPL", "MSFT", "AMZN", "TSLA", "FB"}


def sig(x):
    """Round to 6 significant digits to keep the file small."""
    if x is None or not math.isfinite(x) or x <= 0:
        return None
    return float(f"{x:.6g}")


def yahoo(sym):
    import yfinance as yf
    for attempt in range(3):
        try:
            df = yf.Ticker(sym).history(start=START, auto_adjust=True, actions=False)
            if df is not None and len(df) > 50:
                d = df.index.strftime("%Y-%m-%d").tolist()
                return d, df["Close"].tolist(), df["Open"].tolist(), "Yahoo"
        except Exception as e:  # noqa: BLE001
            print("  yahoo error", sym, e)
        time.sleep(2 + attempt * 3)
    return None


def stooq(sym):
    url = f"https://stooq.com/q/d/l/?s={sym.lower().replace('^', '')}{'' if sym.startswith('^') else '.us'}&i=d"
    try:
        raw = urllib.request.urlopen(url, timeout=30).read().decode()
        rows = list(csv.DictReader(io.StringIO(raw)))
        rows = [r for r in rows if r.get("Date", "") >= START and r.get("Close")]
        if len(rows) > 50:
            return [r["Date"] for r in rows], [float(r["Close"]) for r in rows], [float(r["Open"]) for r in rows], "Stooq"
    except Exception as e:  # noqa: BLE001
        print("  stooq error", sym, e)
    return None


def fetch(sym):
    return yahoo(sym) or stooq(sym)


def main():
    old = json.load(open("data.json"))
    ocal = old["cal"]
    series = {}  # key -> dict(label, kind, closes{date:val}, opens{date:val}|None, src)
    for k, v in old["tickers"].items():
        cl = {ocal[v["s"] + i]: x for i, x in enumerate(v["c"]) if x is not None}
        op = {ocal[v["s"] + i]: x for i, x in enumerate(v["o"]) if x is not None} if v.get("o") else None
        series[k] = dict(label=v["label"], kind=v["kind"], c=cl, o=op, src="bundled (ends early)")
    vix = {ocal[old["vix"]["s"] + i]: x for i, x in enumerate(old["vix"]["c"]) if x is not None}

    fresh, failed = 0, []
    for k, (sym, label, kind) in UNIVERSE.items():
        r = fetch(sym)
        if not r:
            failed.append(k)
            print("FAILED", k)
            continue
        d, c, o, src = r
        series[k] = dict(label=label, kind=kind, c=dict(zip(d, c)), o=dict(zip(d, o)) if k in KEEP_OPENS else None, src=src)
        fresh += 1
        print("ok", k, src, d[0], d[-1], len(d))
        time.sleep(0.4)
    r = fetch("^VIX")
    if r:
        vix = dict(zip(r[0], r[1]))

    cal = sorted(set().union(*[set(s["c"]) for s in series.values()]))
    idx = {d: i for i, d in enumerate(cal)}
    tick = {}
    for k, s in series.items():
        ds = sorted(s["c"])
        if not ds:
            continue
        a, b = idx[ds[0]], idx[ds[-1]]
        ent = {"label": s["label"], "kind": s["kind"], "s": a, "c": [sig(s["c"].get(cal[i])) for i in range(a, b + 1)]}
        if s["o"]:
            ent["o"] = [sig(s["o"].get(cal[i])) for i in range(a, b + 1)]
        tick[k] = ent
    vd = [d for d in sorted(vix) if d in idx]
    va = idx[vd[0]]
    vixo = {"s": va, "c": [sig(vix.get(cal[i])) for i in range(va, idx[vd[-1]] + 1)]}

    spm = old["spm"]
    try:  # monthly S&P 500 since 1871 (Shiller), carry the last known dividend forward
        raw = urllib.request.urlopen("https://raw.githubusercontent.com/datasets/s-and-p-500/main/data/data.csv", timeout=30).read().decode()
        rows = list(csv.DictReader(io.StringIO(raw)))
        D, P, DV, CPI, ldv, lcpi = [], [], [], [], None, None
        for r in rows:
            p = float(r["SP500"]) if r.get("SP500") else None
            if not p:
                continue
            ldv = float(r["Dividend"]) if r.get("Dividend") else ldv
            lcpi = float(r["Consumer Price Index"]) if r.get("Consumer Price Index") else lcpi
            D.append(r["Date"][:7]); P.append(round(p, 2)); DV.append(round(ldv or 0, 2)); CPI.append(round(lcpi or 0, 2))
        if len(D) > 1500:
            spm = {"d": D, "p": P, "dv": DV, "cpi": CPI}
    except Exception as e:  # noqa: BLE001
        print("spm error", e)

    ff = old.get("ff")
    try:  # Fama-French 5 factors + momentum, monthly, from Ken French's data library
        import zipfile
        base = "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/"
        def ffcsv(name):
            z = zipfile.ZipFile(io.BytesIO(urllib.request.urlopen(base + name, timeout=60).read()))
            txt = z.read(z.namelist()[0]).decode("latin-1").splitlines()
            rows, started = {}, False
            for line in txt:
                parts = [p.strip() for p in line.split(",")]
                if len(parts) > 1 and parts[0].isdigit() and len(parts[0]) == 6:
                    started = True
                    rows[parts[0][:4] + "-" + parts[0][4:]] = [float(x) for x in parts[1:]]
                elif started and (not parts[0] or not parts[0].isdigit()):
                    break  # stop at the annual section
            return rows
        f5 = ffcsv("F-F_Research_Data_5_Factors_2x3_CSV.zip")
        mo = ffcsv("F-F_Momentum_Factor_CSV.zip")
        D = sorted(d for d in f5 if d in mo)
        ff = {"d": D, "mkt": [f5[d][0] for d in D], "smb": [f5[d][1] for d in D], "hml": [f5[d][2] for d in D],
              "rmw": [f5[d][3] for d in D], "cma": [f5[d][4] for d in D], "rf": [f5[d][5] for d in D], "mom": [mo[d][0] for d in D]}
        print("ff ok", D[0], D[-1])
    except Exception as e:  # noqa: BLE001
        print("ff error", e)

    macro = old.get("macro")
    try:  # FRED: yield-curve slope (10y minus 3m Treasury) and BAA corporate minus 10y Treasury, daily, forward-filled
        def fred(sid):
            raw = urllib.request.urlopen(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}", timeout=60).read().decode()
            out = {}
            for r in list(csv.reader(io.StringIO(raw)))[1:]:
                if len(r) > 1 and r[1] not in (".", ""):
                    out[r[0]] = float(r[1])
            return out
        term, cred = fred("T10Y3M"), fred("BAA10Y")
        start = max(min(term), min(cred), cal[0])
        a0 = next(i for i, d in enumerate(cal) if d >= start)
        last = lambda ser, d: ser[max(k for k in ser if k <= d)] if any(k <= d for k in ser) else None
        T, C, lt, lc = [], [], last(term, cal[a0]), last(cred, cal[a0])
        for i in range(a0, len(cal)):
            lt = term.get(cal[i], lt); lc = cred.get(cal[i], lc)
            T.append(lt); C.append(lc)
        if len(T) > 2000:
            macro = {"s": a0, "term": T, "cred": C}
        print("fred ok", cal[a0], len(T))
    except Exception as e:  # noqa: BLE001
        print("fred error", e)

    cpi = old.get("cpi")
    try:  # FRED CPIAUCSL: monthly consumer prices (seasonally adjusted), for "after inflation" views
        raw = urllib.request.urlopen("https://fred.stlouisfed.org/graph/fredgraph.csv?id=CPIAUCSL", timeout=60).read().decode()
        rows = [(r[0][:7], float(r[1])) for r in list(csv.reader(io.StringIO(raw)))[1:] if len(r) > 1 and r[1] not in (".", "")]
        if len(rows) > 600:
            cpi = {"d": [m for m, _ in rows], "v": [round(v, 3) for _, v in rows]}
        print("cpi ok", rows[0][0], rows[-1][0])
    except Exception as e:  # noqa: BLE001
        print("cpi error", e)

    out = {"cal": cal, "tickers": tick, "vix": vixo, "spm": spm, "ff": ff, "macro": macro, "cpi": cpi,
           "meta": {"updated": datetime.now(timezone.utc).isoformat(timespec="minutes"), "last_date": cal[-1],
                    "fresh": fresh, "failed": failed,
                    "sources": {k: s["src"] for k, s in series.items()}}}
    if fresh < 10:
        raise SystemExit(f"Only {fresh} tickers refreshed; keeping the old data.json")
    json.dump(out, open("data.json", "w"), separators=(",", ":"))
    print("wrote data.json", cal[0], "->", cal[-1], len(tick), "tickers,", fresh, "fresh, failed:", failed)


if __name__ == "__main__":
    main()
