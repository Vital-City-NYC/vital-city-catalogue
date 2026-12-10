#!/usr/bin/env python3
"""Which pages people were reading when they signed up for the newsletter.

    python3 signup_pieces.py                    # March 1, 2026 to now, top 25
    python3 signup_pieces.py --since 2026-10-01 --top 40

Uses Ghost signup events (one per new member) and the page Ghost recorded with
each one. Bulk imports are left out. Prints the top articles, then the counts
for the homepage, other site pages and signups with no page recorded.
Needs GHOST_ADMIN_KEY or private/.ghost_admin_key (see growth_pull.py).
"""
import argparse, collections, datetime as dt, json, sys, urllib.parse
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent))
import growth_pull as gp

NY = ZoneInfo("America/New_York")
MON = ["Jan.", "Feb.", "March", "April", "May", "June", "July", "Aug.", "Sept.", "Oct.", "Nov.", "Dec."]


def ap(d):
    return f"{MON[d.month - 1]} {d.day}"


def pull(since):
    tok = gp._ghost_admin_token()
    if not tok:
        raise SystemExit("GHOST_ADMIN_KEY not set")
    rows, imports, cursor = [], 0, None
    while True:
        flt = "type:signup_event" + (f"+id:<{cursor}" if cursor else "")
        data = json.loads(gp.http_get(
            f"{gp.GHOST_ADMIN_API}/members/events/?filter={urllib.parse.quote(flt)}&limit=100",
            headers={"Authorization": f"Ghost {tok}", "Accept-Version": "v5.0"}, timeout=60))
        batch = data.get("events") or []
        if not batch:
            break
        done = False
        for e in batch:
            d = e.get("data") or {}
            ts = d.get("created_at")
            if not ts:
                continue
            day = dt.datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone(NY).date()
            if day < since:
                done = True
                break
            if d.get("source") == "import":
                imports += 1
                continue
            rows.append((day, d.get("attribution_type"), d.get("attribution_title"), d.get("attribution_url")))
        cursor = batch[-1].get("data", {}).get("id") or batch[-1].get("id")
        if done or not cursor:
            break
    if not rows:
        raise SystemExit("FAIL: Ghost returned no signups in the window")
    return rows, imports


def post_titles():
    """slug -> title for every published post."""
    tok = gp._ghost_admin_token()
    out, page = {}, 1
    while page:
        data = json.loads(gp.http_get(
            f"{gp.GHOST_ADMIN_API}/posts/?fields=slug,title&limit=100&page={page}",
            headers={"Authorization": f"Ghost {tok}", "Accept-Version": "v5.0"}, timeout=60))
        for p in data.get("posts") or []:
            out[p["slug"]] = p["title"]
        page = data.get("meta", {}).get("pagination", {}).get("next")
    return out


def main():
    ap_ = argparse.ArgumentParser()
    ap_.add_argument("--since", default="2026-03-01")
    ap_.add_argument("--top", type=int, default=25)
    a = ap_.parse_args()
    rows, imports = pull(dt.date.fromisoformat(a.since))
    posts, first, other = collections.Counter(), {}, collections.Counter()
    titles = post_titles()
    for day, typ, title, url in rows:
        slug = (urllib.parse.urlparse(url or "").path or "").strip("/")
        if slug in titles:
            title = titles[slug]
            posts[title] += 1
            first[title] = min(first.get(title, day), day)
        elif not url:
            other["(no page recorded)"] += 1
        elif url.rstrip("/") in ("", "/") or url == "/":
            other["Homepage"] += 1
        else:
            other[title or url] += 1
    print(f"{len(rows)} signups since {a.since} ({imports} imported members left out); "
          f"{sum(posts.values())} through {len(posts)} articles")
    for i, (t, n) in enumerate(posts.most_common(a.top), 1):
        print(f"{i}\t{t}\t{n}\t{ap(first[t])}")
    print("\nNot articles:")
    for t, n in other.most_common(12):
        print(f"\t{t}\t{n}")


if __name__ == "__main__":
    main()
