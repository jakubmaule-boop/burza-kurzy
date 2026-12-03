"""Doplní do /tmp/gu.json kurzy vlastních titulů hry (config.custom) z /tmp/all.json.
Použití: python3 merge.py /tmp/custom.json [/tmp/gu.json] [/tmp/all.json]   (custom.json = pole config.custom z databáze hry)"""
import json, sys
US = {"NASDAQ", "NYSE", "NYSEARCA", "NYSEAMERICAN", "BATS", "NYSEMKT", "OTCMKTS", "US"}
def key(q):
    q = q.strip().upper()
    if ":" not in q:
        return q
    t, ex = q.split(":", 1)
    return f"{t}:US" if ex in US else f"{t}:{ex}"
GU = sys.argv[2] if len(sys.argv) > 2 else "/tmp/gu.json"
ALL = sys.argv[3] if len(sys.argv) > 3 else "/tmp/all.json"
gu = json.load(open(GU))
allq = json.load(open(ALL)).get("byg", {})
custom = json.load(open(sys.argv[1])) if len(sys.argv) > 1 else []
hit, miss = [], []
for c in custom:
    s, q = c.get("s"), c.get("q", "")
    if not s or s in gu["quotes"]:
        continue
    v = allq.get(key(q))
    if v:
        gu["quotes"][s] = {"p": v["p"], "at": v["at"], "t": "Yahoo " + v["at"][:16].replace("T", " ") + " UTC"}
        hit.append(s)
    else:
        miss.append(f"{s} ({q})")
json.dump(gu, open(GU, "w"), ensure_ascii=False)
print("doplneno:", hit, "| bez kurzu:", miss)
