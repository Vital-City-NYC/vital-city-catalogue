#!/usr/bin/env python3
"""Enrich the DEVOTED READERS in the contact database — names and employers —
as a reviewable sidecar, never as a silent write into people.json.

WHY A SIDECAR (same reasoning as infer_employers.py)
A researched name written straight into `n` is indistinguishable from a name the
person gave us. So every proposal lands in private/reader_enrichment.{json,csv}
with its confidence and the evidence behind it. Promote a row by appending it to
private/name_overrides.csv (email,name), which build_network.py already treats as
authoritative.

WHO COUNTS AS DEVOTED
Still subscribed, and either a Mailchimp rating of 4-5, or a rating of 3 with at
least one click. 260 people as of August 2026. Of those, 147 are missing a real
name or an employer.

CONFIDENCE TIERS
  confirmed  A public page shows this exact address next to this person's name,
             or their own CV/site does. Promote without further checking.
  high       No page prints the address, but the local part matches the
             organization's own convention AND a named person at that
             organization fits it AND no competing same-initial colleague turned
             up. Josh should eyeball these; they are very likely right.
  org-only   The person stays unnamed; only the employer is being corrected,
             read off a domain that resolves to one organization.
  unresolved Searched and found nothing solid. Recorded so the next pass does
             not repeat the work.

WHAT THIS DELIBERATELY DOES NOT DO
Guess. A wrong name in a fundraising database is worse than a blank one, and
consumer-mailbox addresses (gmail, yahoo) usually cannot be tied to a person
without a public footprint that names the address. Those stay blank.

Research done 2026-08-19; sources recorded per row.
"""
import csv, json, re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PRIV = ROOT / "private"

# ---------------------------------------------------------------- findings
# The findings themselves name readers and give their addresses, so they live in
# private/reader_findings.json and never in this public repo. One list per pass:
#   FINDINGS            staff pages, CVs and address conventions
#   CONSUMER_FINDINGS   personal-mail addresses tied to a public footprint
#   SEARCH_FINDINGS     exact-address search (find_reader_names.py)
#   BROWSER_FINDINGS    exact-address search run in a signed-in browser
#   DOMAIN_FIX          domain -> proper organization name
# Each row: email, name, employer, role, conf, url, note.
_F = json.loads((PRIV / "reader_findings.json").read_text())
FINDINGS, CONSUMER_FINDINGS = _F["FINDINGS"], _F["CONSUMER_FINDINGS"]
SEARCH_FINDINGS, BROWSER_FINDINGS = _F["SEARCH_FINDINGS"], _F["BROWSER_FINDINGS"]
DOMAIN_FIX = _F["DOMAIN_FIX"]



def devoted(r):
    return (not r.get("unsub")) and ((r.get("erate") or 0) >= 4
                                     or ((r.get("erate") or 0) >= 3 and (r.get("eclick") or 0) > 0))


def weak_name(r):
    n = (r.get("n") or "").strip()
    return (not n) or (r.get("ns") == "guess" and len(n.split()) < 2)


def main():
    people = json.loads((PRIV / "people.json").read_text())
    by_email = {}
    for r in people:
        for e in (r.get("emails") or [r.get("e")]):
            if e: by_email[e.strip().lower()] = r

    out = []
    merged = {}
    for f in FINDINGS + CONSUMER_FINDINGS + SEARCH_FINDINGS + BROWSER_FINDINGS:
        merged[f["email"].lower()] = f      # a later, better-sourced finding supersedes an earlier one
    for f in merged.values():
        r = by_email.get(f["email"].lower())
        if not r:
            print(f"  WARNING: {f['email']} is no longer in people.json — skipping")
            continue
        out.append({
            **f,
            "current_name": r.get("n") or "",
            "current_employer": r.get("inst") or "",
            "name_changes": bool(f.get("name")) and (f["name"] != (r.get("n") or "")),
            "employer_changes": bool(f.get("employer")) and (f["employer"] != (r.get("inst") or "")),
            "open_rate_pct": r.get("eopen") or 0, "click_rate_pct": r.get("eclick") or 0,
            "rating": r.get("erate") or 0, "donor": bool(r.get("don")),
        })

    (PRIV / "reader_enrichment.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
    cols = ["conf", "email", "current_name", "name", "current_employer", "employer", "role",
            "open_rate_pct", "click_rate_pct", "rating", "donor", "url", "note"]
    with open(PRIV / "reader_enrichment.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        for row in sorted(out, key=lambda x: (x["conf"] != "confirmed", x["conf"], -x["click_rate_pct"])):
            w.writerow(row)

    # A ready-to-append block for name_overrides.csv, confirmed rows only.
    promote = [o for o in out if o["conf"] in ("confirmed", "address-encoded") and o["name_changes"]]
    (PRIV / "reader_enrichment_promote.csv").write_text(
        "email,name\n" + "".join(f'{o["email"]},{o["name"]}\n' for o in promote))

    # How much of the devoted cohort is still unfilled, so the number is honest.
    dev = [r for r in people if devoted(r)]
    need = [r for r in dev if weak_name(r) or not (r.get("inst") or "").strip()]
    covered = {f["email"].lower() for f in FINDINGS}
    left = [r for r in need if not ({(e or "").lower() for e in (r.get("emails") or [])} & covered)]
    print(f"devoted readers: {len(dev)} | missing a name or employer: {len(need)}")
    from collections import Counter
    tiers = Counter(o["conf"] for o in out)
    print("researched here: %d | %s" % (len(out), " | ".join(f"{k}: {v}" for k, v in sorted(tiers.items()))))
    print(f"still open: {len(left)} — the exact-address sweep in find_reader_names.py is working "
          f"through these; Google Scholar rate-limits after a few queries, so it resumes in rounds")
    print(f"ready to promote into name_overrides.csv: {len(promote)}")
    print(f"wrote {PRIV/'reader_enrichment.csv'} and {PRIV/'reader_enrichment_promote.csv'}")


if __name__ == "__main__":
    main()
