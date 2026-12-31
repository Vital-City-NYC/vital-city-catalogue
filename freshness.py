#!/usr/bin/env python3
"""Write data/freshness.json: when each toolkit data file last changed.

The home page shows these dates. GitHub Pages gives every file the time of the
latest publish, so the date has to be kept here: a file whose contents differ
from the hash on record gets the current time, and the rest keep their date.
Runs just before the commit step in network-refresh.yml; safe to run by hand.
"""
import hashlib, json, re
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "data" / "freshness.json"

paths = sorted(set(re.findall(r'\bdata:\s*"([^"]+)"', (ROOT / "toolkit.js").read_text())))
if not paths:
    raise SystemExit("no data files found in toolkit.js; refusing to write an empty list")
old = json.loads(OUT.read_text()) if OUT.exists() else {}
now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
new = {}
for p in paths:
    f = ROOT / p
    if not f.exists():
        print(f"WARNING: {p} is listed in toolkit.js but does not exist")
        continue
    h = hashlib.sha256(f.read_bytes()).hexdigest()[:16]
    was = old.get(p) or {}
    new[p] = was if was.get("sha") == h else {"sha": h, "changed": now}
OUT.write_text(json.dumps(new, indent=1) + "\n")
print(f"freshness: {len(new)} files, {sum(v['changed'] == now for v in new.values())} changed")
