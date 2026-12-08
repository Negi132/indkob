"""Write offers.json: this week's REMA 1000 and 365discount avis (Tjek API) for the page's red offer tags.

Stdlib only. Output format: {"label": "REMA 1000 Uge NN (from – to) · 365discount ...", "offers": [{"s", "h", "p", "d", "to"}]}.
"""
import json, os, re, time, urllib.request
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "offers.json")
DK = ZoneInfo("Europe/Copenhagen")

def get(url, tries=4):
    for a in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception:
            if a == tries - 1: raise
            time.sleep(2 * (a + 1))

def dk_date(iso):
    return datetime.strptime(iso[:19], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=timezone.utc).astimezone(DK).strftime("%Y-%m-%d")

def size(u, a, b):
    if a is None: return ""
    f = lambda v: "%g" % v
    return (f(a) if a == b or b is None else f"{f(a)}-{f(b)}") + {"pcs": " stk"}.get(u, u or "")

SHOPS = [("REMA", "REMA 1000", "11deC"), ("365", "365discount", "DWZE1w")]  # Tjek dealer ids

def shop_offers(dealer):
    cats = get(f"https://squid-api.tjek.com/v2/catalogs?dealer_id={dealer}&order_by=-publication_date&offset=0&limit=24")
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")
    weekly = [c for c in cats if re.match(r"(?i)uge\s*\d+", c.get("label") or "")]
    live = [c for c in weekly if c["run_from"][:19] <= now <= c["run_till"][:19]]
    cat = (live or weekly or cats)[0]
    offers, off = [], 0
    while True:
        page = get(f"https://squid-api.tjek.com/v2/offers?catalog_id={cat['id']}&limit=100&offset={off}")
        for x in page:
            q = x.get("quantity") or {}
            sz = q.get("size") or {}
            offers.append({"h": x["heading"], "p": x["pricing"]["price"],
                           "d": size((q.get("unit") or {}).get("symbol"), sz.get("from"), sz.get("to")),
                           "to": dk_date(x["run_till"])})
        if len(page) < 100: break
        off += 100
    return cat, offers

def main():
    labels, offers = [], []
    for code, name, dealer in SHOPS:
        try:
            cat, offs = shop_offers(dealer)
        except Exception as e:  # one shop failing shouldn't wipe the other's tags
            print(f"{name}: failed ({e})"); continue
        labels.append(f"{name} {cat['label']} ({dk_date(cat['run_from'])} – {dk_date(cat['run_till'])})")
        offers += [{"s": code, **o} for o in offs]
        print(labels[-1], len(offs), "offers")
    if not offers:
        raise SystemExit("No offers fetched; keeping the old offers.json")
    offers.sort(key=lambda o: o["h"])
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump({"label": " · ".join(labels), "offers": offers}, f, ensure_ascii=False, indent=0)

if __name__ == "__main__":
    main()
