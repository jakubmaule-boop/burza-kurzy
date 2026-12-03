"""Kurzy hry platné k zadanému času (např. přesný konec hry), z historie tohoto repozitáře.

Použití: python3 at_time.py 2026-12-02T18:03:27Z
Zapíše /tmp/gu_end.json (stejný tvar jako game_update.json) a /tmp/all_end.json (širší seznam pro vlastní tituly).
Bere poslední verzi souboru uloženou nejpozději v daném čase. Robot ukládá každých 10 minut.
"""
import json, subprocess, sys, tempfile
from datetime import datetime, timedelta, timezone
import urllib.request

REPO = "jakubmaule-boop/burza-kurzy"
T = sys.argv[1]
t = datetime.fromisoformat(T.replace("Z", "+00:00")).astimezone(timezone.utc)
until = t.strftime("%Y-%m-%dT%H:%M:%SZ")


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "burza-kurzy", "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()


def via_api(path):
    commits = json.loads(get(f"https://api.github.com/repos/{REPO}/commits?path={path}&until={until}&per_page=1"))
    sha = commits[0]["sha"]
    return json.loads(get(f"https://raw.githubusercontent.com/{REPO}/{sha}/{path}")), sha


def via_git(path, cache={}):
    if "dir" not in cache:
        d = tempfile.mkdtemp()
        since = (t - timedelta(days=2)).strftime("%Y-%m-%d")
        subprocess.run(["git", "clone", "-q", "--filter=blob:none", "--no-checkout", f"--shallow-since={since}",
                        f"https://github.com/{REPO}.git", d], check=True)
        cache["dir"] = d
    d = cache["dir"]
    sha = subprocess.run(["git", "-C", d, "log", "-1", f"--before={until}", "--format=%H", "--", path],
                         capture_output=True, text=True, check=True).stdout.strip()
    data = subprocess.run(["git", "-C", d, "show", f"{sha}:{path}"], capture_output=True, text=True, check=True).stdout
    return json.loads(data), sha


for path, out in (("game_update.json", "/tmp/gu_end.json"), ("all.json", "/tmp/all_end.json")):
    try:
        data, sha = via_api(path)
        how = "api"
    except Exception as e:
        print(f"{path}: API selhalo ({e}), zkouším git")
        data, sha = via_git(path)
        how = "git"
    json.dump(data, open(out, "w"), ensure_ascii=False)
    age = (t - datetime.fromisoformat(data["at"].replace("Z", "+00:00"))).total_seconds() / 60
    print(f"{path}: stav {data['at']} ({age:.0f} min před {until}), commit {sha[:8]} přes {how} -> {out}")
    if age > (30 if path == "game_update.json" else 75):
        print(f"POZOR: {path} je o {age:.0f} min starší než požadovaný čas")
