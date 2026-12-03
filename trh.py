"""Které tituly se dají v tomto tahu obchodovat a za kolik (v Kč).

Použití: python3 trh.py /tmp/uni.json [/tmp/gu.json] [/tmp/stats.json]
  uni.json = config.universe + config.custom (pole objektů s klíči s, n, t, c, src)
Zapíše /tmp/trh.json: {"now", "fxOpen", "q": {KOD: {n, t, c, p, czk, ageMin, trade, why, ...statistiky}}}
Pravidlo: obchodovat jde jen titul, jehož trh je právě otevřený a kurz je čerstvý.
  Yahoo (akcie, indexy, komodity, krypto): kurz nejvýš 40 minut starý (zavřený trh = starý kurz = obchod zakázán).
  Pražská burza: jen v pracovní dny 9:00 až 16:20 pražského času.
  Cizí měna: kurz měny nejvýš 40 minut starý; o víkendu (měnový trh zavřený) platí páteční kurz.
Ocenění portfolia: czk = poslední známá cena × kurz měny (i když se titul obchodovat nedá).
"""
import json, sys
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

uni = json.load(open(sys.argv[1]))
gu = json.load(open(sys.argv[2] if len(sys.argv) > 2 else "/tmp/gu.json"))
try:
    st = json.load(open(sys.argv[3] if len(sys.argv) > 3 else "/tmp/stats.json")).get("s", {})
except Exception:
    st = {}
now = datetime.now(timezone.utc)
pr = now.astimezone(ZoneInfo("Europe/Prague"))
wd, hm = pr.weekday(), pr.hour * 60 + pr.minute
# měnový trh: neděle 23:00 až pátek 23:00 pražského času
fx_open = not (wd == 5 or (wd == 4 and hm >= 23 * 60) or (wd == 6 and hm < 23 * 60))
pse_open = wd < 5 and 9 * 60 <= hm <= 16 * 60 + 20
age = lambda iso: (now - datetime.fromisoformat(iso.replace("Z", "+00:00"))).total_seconds() / 60 if iso else 1e9
fx = gu.get("fx", {})


def rate(c):
    if c == "CZK":
        return 1.0, 0.0
    f = fx.get("GBP" if c == "GBX" else c)
    if not f:
        return None, 1e9
    return (f["p"] / 100 if c == "GBX" else f["p"]), age(f.get("at"))


out = {}
for i in uni:
    s = i["s"]
    q = gu.get("quotes", {}).get(s)
    r, fage = rate(i.get("c", "USD"))
    row = {"n": i.get("n"), "t": i.get("t"), "c": i.get("c")}
    if not q or r is None:
        row.update({"p": None, "czk": None, "trade": False, "why": "bez kurzu" if not q else "bez kurzu měny"})
    else:
        a = age(q.get("at"))
        row.update({"p": q["p"], "czk": round(q["p"] * r, 4), "ageMin": round(a), "at": q.get("at")})
        if i.get("src") == "pse":
            ok, why = pse_open, ("" if pse_open else "pražská burza je zavřená")
        else:
            ok, why = a <= 40, ("" if a <= 40 else f"trh zavřený nebo starý kurz ({round(a)} min)")
        if ok and i.get("c") != "CZK" and fx_open and fage > 40:
            ok, why = False, f"starý kurz měny ({round(fage)} min)"
        row.update({"trade": ok, "why": why})
    if s in st:
        row["stats"] = st[s]
    out[s] = row
json.dump({"now": now.strftime("%Y-%m-%dT%H:%M:%SZ"), "praha": pr.strftime("%a %d.%m. %H:%M"), "fxOpen": fx_open, "pseOpen": pse_open, "q": out},
          open("/tmp/trh.json", "w"), ensure_ascii=False)
ok = [s for s, v in out.items() if v["trade"]]
print(f"Praha {pr:%a %d.%m. %H:%M} | obchodovatelné {len(ok)}/{len(out)} | měny {'otevřené' if fx_open else 'zavřené'} | Praha {'otevřená' if pse_open else 'zavřená'}")
print("bez kurzu:", [s for s, v in out.items() if v["czk"] is None])
