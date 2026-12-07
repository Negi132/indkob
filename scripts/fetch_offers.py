"""Write offers.json: this week's REMA 1000 avis (Tjek API) for the page's red offer tags.

Stdlib only. Output format: {"label": "Uge NN (from – to)", "offers": [{"h", "p", "d", "to"}]}.
"""
import json, os, re, time, urllib.request
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

DEALER = "11deC"  # REMA 1000 Denmark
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

def main():
    cats = get(f"https://squid-api.tjek.com/v2/catalogs?dealer_id={DEALER}&order_by=-publication_date&offset=0&limit=24")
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
    offers.sort(key=lambda o: o["h"])
    out = {"label": f"{cat['label']} ({dk_date(cat['run_from'])} – {dk_date(cat['run_till'])})", "offers": offers}
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=0)
    print(out["label"], len(offers), "offers")

if __name__ == "__main__":
    main()
