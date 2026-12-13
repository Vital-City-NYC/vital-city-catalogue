#!/usr/bin/env python3
"""Encrypt the toolkit's shared files

Reads  private/links.json, search.json, review.json  (plaintext, gitignored;
       build_links.py writes all three)
Writes data/links.enc   the joins between tools, read by most pages
       data/search.enc  the index behind the search box on every page
       data/review.enc  the two lists on the Review page
All AES-256-GCM ciphertext, zipped first ("gz") to keep the downloads small.

Same scheme and same shared passphrase as the growth, contacts, prospects and
catalogue-analysis tools, so there is one password for the whole toolkit.

It is encrypted because it joins names and addresses to the press map,
funders and the Prospects lists. A password prompt in front of public JSON is decoration -- anyone can
request the JSON directly -- so the data itself is encrypted.
"""
import base64, gzip, json, os, secrets
from pathlib import Path
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes

ROOT = Path(__file__).resolve().parent
FILES = [(ROOT / "private" / f"{n}.json", ROOT / "data" / f"{n}.enc") for n in ("links", "search", "review")]
ITERS = 600_000
PASS_FILE = ROOT / "private" / ".netpass"


def resolve_passphrase():
    p = os.environ.get("VC_NETWORK_PASS")
    if p:
        return p.strip()
    if PASS_FILE.exists() and PASS_FILE.read_text().strip():
        return PASS_FILE.read_text().strip()
    raise SystemExit("no passphrase: set VC_NETWORK_PASS or run encrypt_people.py "
                     "first to seed private/.netpass")


def seal(data, passphrase):
    salt, iv = secrets.token_bytes(16), secrets.token_bytes(12)
    key = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt,
                     iterations=ITERS).derive(passphrase.encode())
    ct = AESGCM(key).encrypt(iv, gzip.compress(data, 9), None)
    return json.dumps({
        "v": 1, "gz": 1, "kdf": "PBKDF2-SHA256", "iters": ITERS,
        "salt": base64.b64encode(salt).decode(),
        "iv": base64.b64encode(iv).decode(),
        "ct": base64.b64encode(ct).decode(),
    })


def main():
    if not FILES[0][0].exists():
        raise SystemExit(f"{FILES[0][0]} missing — run build_links.py first")
    passphrase = resolve_passphrase()
    for src, out in FILES:
        if not src.exists():
            print(f"{src.name} missing; {out.name} left as it was")
            continue
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(seal(src.read_bytes(), passphrase))
        print(f"Wrote {out} ({out.stat().st_size // 1024} KB encrypted)")


if __name__ == "__main__":
    main()
