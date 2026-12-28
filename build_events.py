#!/usr/bin/env python3
"""Encrypt the events list -> events/data.enc

Reads  private/events_log.json  (plaintext, gitignored)
Writes events/data.enc          (AES-256-GCM, same passphrase as every tool)

The record of Vital City's events is the "Events" tab of the audience data
spreadsheet; events_log.json is a copy of it plus, for each event, the slug of
its page on vitalcitynyc.org, its guest lists ("lists", keyed by the row's sort
date) and the de-duplicated invitation list ("master"). To update: change the spreadsheet, make the same
change in events_log.json, run this, commit events/data.enc and push. Nothing
rebuilds it overnight, so toolkit.js marks it "static".

Passphrase: $VC_NETWORK_PASS, else private/.netpass. $VC_PRIVATE_DIR points at
another private/ folder (for work in a git worktree).
"""
import base64, json, os, secrets, sys
from pathlib import Path
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes

ROOT = Path(__file__).resolve().parent
PRIV = Path(os.environ.get("VC_PRIVATE_DIR") or ROOT / "private")
OUT = ROOT / "events" / "data.enc"
ITERS = 600_000


def main():
    src = json.loads((PRIV / "events_log.json").read_text())
    rows = [dict(zip(src["cols"], r)) for r in src["rows"]]
    if not rows or any(len(r) != len(src["cols"]) for r in src["rows"]):
        sys.exit("events_log.json is empty or has a malformed row; nothing written")
    lists = src.get("lists", {})
    stray = set(lists) - {r["sort"] for r in rows}
    if stray:
        sys.exit(f"guest lists for unknown events {sorted(stray)}; nothing written")
    for r in rows:
        r["lists"] = [{"label": t, "url": u} for t, u in lists.get(r["sort"], [])]
    pw = os.environ.get("VC_NETWORK_PASS") or (PRIV / ".netpass").read_text().strip()
    salt, iv = secrets.token_bytes(16), secrets.token_bytes(12)
    key = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt,
                     iterations=ITERS).derive(pw.encode())
    data = json.dumps({"as_of": src["as_of"], "source": src["source"],
                       "master": src.get("master"), "events": rows}).encode()
    b = lambda x: base64.b64encode(x).decode()
    OUT.write_text(json.dumps({"v": 1, "kdf": "PBKDF2-SHA256", "iters": ITERS, "salt": b(salt),
                               "iv": b(iv), "ct": b(AESGCM(key).encrypt(iv, data, None))}))
    print(f"{len(rows)} events, {sum(bool(r['slug']) for r in rows)} linked, {sum(bool(r['lists']) for r in rows)} with guest lists -> {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
