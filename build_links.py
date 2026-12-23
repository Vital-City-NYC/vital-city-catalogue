#!/usr/bin/env python3
"""Join the toolkit's tools to one another -> data/links.enc

Each tool is built from its own sources, and until now none of them knew what
the others held: the catalogue didn't know which pieces brought in signups or
were cited, the contact card didn't know who was on the press map or worked at
a funder, and four pages counted press citations by four slightly different
rules. This runs last in the nightly refresh, after every tool is built, and
writes one small encrypted file the pages read alongside their own data:

  citations  the one record of who cites Vital City: the Prospects impact
             ledger's rows (the strictest checks: page read, roundups and
             passing mentions dropped, duplicates merged), counted by month
             and kind. Also written into private/growth.json so the growth
             dashboard counts by the same rule.
  pieces     per catalogue piece: members-only or not, signups it brought in,
             newsletter clicks, citations that name it, upcoming reshare dates
  people     per email address: the page they signed up on, their press-map
             record, the funder they work at, the Prospects lists they're on,
             appearances logged under their name
             and any donor follow-up saved in Contacts
  week       the toolkit home page's Monday summary
  todo       the home page's list for today: donors to ask again, next steps
             that are due, people to welcome, pieces to pitch, posts to reshare
  list       the newsletter's size, Mailchimp's live list, the one figure every
             page shows

It writes two more files for pages that need them: search.json (the index
behind the search box on every page) and review.json (press mentions nobody has
checked, and names nobody has confirmed, most important first).

Reads (all plaintext, gitignored, written earlier in the same run):
  private/growth.json  private/prospects.json  private/press.json
  private/resharing.json  private/people.json  data/catalogue.json
  private/signup_by_email.json (optional; growth_pull writes it)
  private/people_overrides.json (optional; edits saved from the pages)

Usage:
  python3 build_links.py                  # build, write private/links.json, inject citations into growth.json
  python3 build_links.py --no-inject      # leave growth.json alone
  python3 build_links.py --src DIR        # read the inputs from DIR (testing against decrypted copies)
Then encrypt_links.py seals all three into data/.
"""
import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PRIV = ROOT / "private"
OUT = PRIV / "links.json"
LOG_SHEET = "https://docs.google.com/spreadsheets/d/1OlElkNQYaZEl4kYU2EexoU52MBgqTjkmdfGEkHwLWzc/edit"

# Kinds in the impact ledger that are someone else citing or featuring Vital
# City. "reader" (a decision-maker subscribed) and "outcome" (a funder's
# receipt) are evidence of reach, not citations, and stay on the Prospects page.
CITE_KINDS = ("press", "government", "policy", "republished", "appearance", "scholarly")
# The growth dashboard's "press and policy citations" indicator: written
# citations only, so a podcast appearance or a scholarly paper is not counted
# twice against the press tracker's own history.
INDICATOR_KINDS = ("press", "government", "policy", "republished")

TIER_LABELS = {
    "advisors": "Advisors, never asked", "researched": "Newly identified",
    "leads": "Introduction leads", "upgrade": "Upgrade candidates", "second": "The second gift",
    "notables": "Notable, never asked", "principals": "Principals",
    "foundation_staff": "Foundation staff", "lybunt": "Gave before, not this year",
    "party": "Nov. 2025 party",
}
_HONORIFIC = {"dr", "mr", "ms", "mrs", "prof", "jr", "sr", "ii", "iii", "phd"}


def log(m):
    print(m, file=sys.stderr, flush=True)


def load(path, default):
    try:
        return json.loads(Path(path).read_text())
    except Exception as e:
        log(f"  links: {Path(path).name} not read ({type(e).__name__}); that join is skipped")
        return default


def norm(s):
    s = (s or "").lower().replace("’", "'")
    return re.sub(r"[^a-z0-9 ]+", "", re.sub(r"\s+", " ", s)).strip()


def name_key(s):
    """'Dr. Jane Q. Doe Jr.' -> 'jane doe': a bucket for candidates, always
    confirmed with same_person() before two names are joined."""
    w = [x for x in norm(s).split() if x not in _HONORIFIC]
    return f"{w[0]} {w[-1]}" if len(w) >= 2 else ""


def same_person(a, b):
    """Two spellings of one name: same last name, first names equal or one a
    short form of the other (Jeff, Jeffery), and no conflicting middle names
    (Jane Ann Doe is not Jane Beth Doe)."""
    wa = [x for x in norm(a).split() if x not in _HONORIFIC]
    wb = [x for x in norm(b).split() if x not in _HONORIFIC]
    if len(wa) < 2 or len(wb) < 2 or wa[-1] != wb[-1]:
        return False
    fa, fb = wa[0], wb[0]
    if not (fa == fb or (min(len(fa), len(fb)) >= 3 and (fa.startswith(fb) or fb.startswith(fa)))):
        return False
    ma, mb = [x for x in wa[1:-1] if len(x) > 1], [x for x in wb[1:-1] if len(x) > 1]
    return not (ma and mb and ma != mb)


def slug_of(url):
    u = (url or "").split("?")[0].rstrip("/")
    return u.rsplit("/", 1)[-1].lower() if "vitalcitynyc.org" in u else ""


def day(s):
    return str(s or "")[:10]


def emails_of(r):
    return [e.lower() for e in (r.get("emails") or [r.get("e")]) if e]


# ----- citations ------------------------------------------------------------

def build_citations(prospects, today):
    rows = [{k: r.get(k) for k in ("date", "kind", "source", "title", "url", "detail", "who", "area", "context") if r.get(k)}
            for r in ((prospects.get("impact_ledger") or {}).get("rows") or []) if r.get("kind") in CITE_KINDS]
    rows.sort(key=lambda r: r.get("date") or "", reverse=True)
    for i, r in enumerate(rows):
        r["id"] = i          # the row's position: pieces, people and the week refer to rows by it
    monthly = Counter(day(r.get("date"))[:7] for r in rows if r["kind"] in INDICATOR_KINDS and len(day(r.get("date"))) >= 7)
    counts = {}
    for k in CITE_KINDS:
        ds = [day(r.get("date")) for r in rows if r["kind"] == k]
        counts[k] = {w: sum(1 for d in ds if d and d >= (today - timedelta(days=n)).isoformat())
                     for w, n in (("d7", 7), ("d30", 30), ("d90", 90), ("d365", 365))}
        counts[k]["all"] = len(ds)
    return {"asof": today.isoformat(), "rule": "Prospects impact ledger", "rows": rows,
            "monthly": dict(sorted(monthly.items())), "counts": counts, "indicator_kinds": list(INDICATOR_KINDS)}


# ----- pieces ---------------------------------------------------------------

def build_pieces(catalogue, growth, resharing, cites):
    pidx = ((growth.get("ga4") or {}).get("piece_index") or {})
    idx = {p.get("slug"): p for p in (pidx.get("pieces") or [])}
    # Titles long enough to identify a piece when a citation quotes them.
    by_title = {}
    for c in catalogue:
        t = norm(c.get("title"))
        if len(t) > 18:
            by_title[t] = c.get("slug")
    cite_by = defaultdict(set)
    for r in cites["rows"]:
        text = norm(" ".join(str(r.get(k) or "") for k in ("title", "detail", "context")))
        hit = {slug_of(r.get("url"))} - {""}
        hit |= {s for t, s in by_title.items() if t in text}
        for s in hit:
            cite_by[s].add(r["id"])
    reshare = defaultdict(list)
    for u in resharing.get("upcoming") or []:
        for pk in u.get("picks") or []:
            reshare[pk.get("slug")].append({"date": u.get("post_on") or u.get("date"),
                                            "label": u.get("label") or (u.get("event") or {}).get("title")})
    always = {p.get("slug") for p in (resharing.get("always_on") or [])}

    out = {}
    for c in catalogue:
        s = c.get("slug")
        if not s:
            continue
        p = idx.get(s) or {}
        rec = {}
        if (c.get("visibility") or "public") != "public":
            rec["mo"] = 1
        for k_out, k_in in (("su", "signups"), ("su30", "signups30"), ("nlc", "nl_clicks"), ("nlu", "nl_unique"),
                            ("nls", "nl_sends"), ("v", "views"), ("v30", "views30"), ("u", "users")):
            if p.get(k_in) is not None:
                rec[k_out] = p[k_in]
        if p.get("views") and p.get("secs"):
            rec["sec"] = round(p["secs"] / p["views"])
        qs = [q.get("q") or q.get("query") for q in (p.get("queries") or [])[:3]]
        if any(qs):
            rec["q"] = [q for q in qs if q]
        if cite_by.get(s):
            rec["c"] = sorted(cite_by[s])
        if reshare.get(s):
            rec["rs"] = sorted(reshare[s], key=lambda x: x["date"] or "")[:4]
        if s in always:
            rec["ao"] = 1
        if rec:
            out[s] = rec
    return out, pidx.get("signups_since") or ""


# ----- people ---------------------------------------------------------------

def build_people(people, growth, prospects, press, signup_by_email, cites):
    out = defaultdict(dict)

    # 1. The page each subscriber signed up on (Ghost records it), last 180 days.
    recent = {(r.get("email") or "").lower(): r for r in ((growth.get("ghost_signup_attribution") or {}).get("recent_signups") or [])}
    for em, r in list(signup_by_email.items()) + list(recent.items()):
        em = (em or "").lower().strip()
        if not em:
            continue
        url = r.get("landing_url") or ""
        out[em]["sp"] = {"t": r.get("landing_title") or "", "u": url, "d": day(r.get("ts") or r.get("date")),
                         "src": r.get("source") or "", "slug": slug_of(url)}

    # 2. The press map: by published address, else by name for people the
    #    contact tool already marks as press or journalists.
    press_by_email, press_by_name = {}, defaultdict(list)
    outlet_name = {o.get("id"): o.get("name") or o.get("id") for o in press.get("outlets") or []}
    for p in press.get("people") or []:
        beats = sorted(p.get("beats") or [], key=lambda b: -(b.get("count") or 0))[:3]
        rec = {"id": p.get("id"), "n": p.get("name"), "o": outlet_name.get(p.get("outlet"), p.get("outlet")), "sc": p.get("story_count"),
               "l": day(p.get("latest")), "b": [[b.get("label"), b.get("count")] for b in beats],
               "act": bool(p.get("active"))}
        if p.get("email"):
            press_by_email[p["email"].lower()] = rec
        k = name_key(p.get("name"))
        if k:
            press_by_name[k].append((p.get("name"), rec))
    for r in people:
        ems = emails_of(r)
        hit = next((press_by_email[e] for e in ems if e in press_by_email), None)
        if not hit and (r.get("press") or "journalist" in (r.get("types") or [])):
            cands = [rec for nm, rec in press_by_name.get(name_key(r.get("n")), []) if same_person(nm, r.get("n"))]
            if len(cands) == 1:
                hit = cands[0]
        if hit:
            for e in ems:
                out[e]["pm"] = hit

    # 3. Funders: an address at a funder's domain. Two entries can share a
    #    domain (a foundation and one of its programs); the current funder
    #    wins, else the first listed.
    funders = {}
    for f in prospects.get("funders") or []:
        d = (f.get("domain") or "").lower().strip()
        if d and (d not in funders or (f.get("current") and not funders[d]["cur"])):
            funders[d] = {"k": f.get("key"), "n": f.get("name"), "cur": bool(f.get("current"))}
    # 4. Prospects lists.
    tiers = defaultdict(list)
    for key, rows in (prospects.get("tiers") or {}).items():
        for p in rows or []:
            if p.get("e"):
                tiers[p["e"].lower()].append({"k": key, "l": TIER_LABELS.get(key, key), "w": p.get("why") or ""})
    for r in people:
        ems = emails_of(r)
        f = next((funders[e.split("@")[-1]] for e in ems if e.split("@")[-1] in funders), None)
        t = [x for e in ems for x in tiers.get(e, [])]
        for e in ems:
            if f:
                out[e]["fu"] = f
            if t:
                out[e]["pt"] = t

    # 5. Appearances and citations logged under the person's name, for people
    #    who write for Vital City (a name match alone is too loose for anyone else).
    by_name = defaultdict(list)
    for c in cites["rows"]:
        k = name_key(c.get("who"))
        if k:
            by_name[k].append((c.get("who"), c["id"]))
    for r in people:
        if not (r.get("auth") or r.get("senior")):
            continue
        ids = [i for who, i in by_name.get(name_key(r.get("n")), []) if same_person(who, r.get("n"))]
        if ids:
            for e in emails_of(r):
                out[e]["c"] = ids
    return {k: v for k, v in out.items() if v}


# ----- the Monday summary ---------------------------------------------------

def build_week(growth, prospects, resharing, cites, initiatives, today, slugs):
    ga4 = growth.get("ga4") or {}
    as_of = day(ga4.get("as_of")) or today.isoformat()
    # The last full Monday-to-Sunday week before the data's as-of date.
    weeks = [w for w in (ga4.get("traffic_weekly") or []) if w.get("wk") and
             (date.fromisoformat(w["wk"]) + timedelta(days=6)).isoformat() < as_of]
    res = {"asof": as_of}
    if weeks:
        wk = weeks[-1]
        s = date.fromisoformat(wk["wk"]); e = s + timedelta(days=6)
        res["from"], res["to"] = s.isoformat(), e.isoformat()
        prior = weeks[-5:-1]
        pw = [(date.fromisoformat(w["wk"]), date.fromisoformat(w["wk"]) + timedelta(days=6)) for w in prior]
        act = {r["d"]: r for r in ((growth.get("mailchimp") or {}).get("daily_activity") or [])}
        gifts = {r.get("d"): r for r in ((growth.get("donorbox") or {}).get("daily_series") or [])}

        def span(rows, a, b, k):
            return sum((rows.get((a + timedelta(days=i)).isoformat()) or {}).get(k, 0) or 0 for i in range((b - a).days + 1))

        def avg(vals):
            vals = [v for v in vals if v is not None]
            return round(sum(vals) / len(vals)) if vals else None
        res["n"] = {
            "visits": [wk.get("visits"), avg([w.get("visits") for w in prior])],
            "signups": [span(act, s, e, "subs"), avg([span(act, a, b, "subs") for a, b in pw])],
            "unsubs": [span(act, s, e, "unsubs"), avg([span(act, a, b, "unsubs") for a, b in pw])],
            "gifts": [span(gifts, s, e, "gifts"), avg([span(gifts, a, b, "gifts") for a, b in pw])],
        }
        res["cites"] = [c["id"] for c in cites["rows"] if s.isoformat() <= day(c.get("date")) <= e.isoformat()]
    # Who joined, most read and gifts cover the same Monday-to-Sunday week as
    # the numbers above. Where a source has no data for that week (an older
    # growth.json), they fall back to the last seven days, and say so ("span").
    flows = growth.get("role_flows") or {}
    rf = next((w for w in (flows.get("weeks") or []) if (w.get("join") or {}).get("from") == res.get("from")), None)
    j, lv = ((rf or flows.get("week") or {}).get(k) or {} for k in ("join", "leave"))
    res["join"] = {"from": j.get("from"), "to": j.get("to"), "total": j.get("total"), "notable": (j.get("notable") or [])[:8],
                   "span": "week" if rf else "7d"}
    res["leave"] = {"total": lv.get("total"), "notable": (lv.get("notable") or [])[:5]}

    def piece(path):
        return (path or "").strip("/").split("/")[-1] in slugs   # pieces only, not section pages like /data/
    wt = next((w for w in ((ga4.get("story_weekly") or {}).get("week_top") or []) if w.get("wk") == res.get("from")), None)
    if wt:
        res["top"] = [{"t": t, "p": p, "v": v} for p, t, v in wt["rows"] if piece(p)][:5]
        res["top_span"] = "week"
    else:
        top = [p for p in ((growth.get("ghost_traffic") or {}).get("top_pages_7d") or [])
               if piece(p.get("path") or p.get("pathname"))][:5]
        res["top"] = [{"t": p.get("title"), "p": p.get("path") or p.get("pathname"),
                       "v": p.get("visits") or p.get("visitors") or p.get("views")} for p in top]
        res["top_span"] = "7d"
    horizon = (today + timedelta(days=8)).isoformat()
    res["reshare"] = [{"date": u.get("post_on"), "label": u.get("label"),
                       "picks": [{"t": p.get("title"), "u": p.get("url"), "slug": p.get("slug")} for p in (u.get("picks") or [])[:2]]}
                      for u in (resharing.get("upcoming") or []) if today.isoformat() <= (u.get("post_on") or "") <= horizon][:5]
    ga, gb = res.get("from") or (today - timedelta(days=7)).isoformat(), res.get("to") or today.isoformat()
    res["gifts"] = [{"d": g.get("d"), "n": g.get("n"), "a": g.get("a"), "rec": g.get("rec"), "inst": g.get("inst")}
                    for g in ((prospects.get("gifts") or {}).get("rows") or []) if ga <= (g.get("d") or "")[:10] <= gb][:8]
    res["log"] = (initiatives.get("items") or [])[-4:]          # the latest entries, newest last
    res["log_url"] = initiatives.get("sheet_url") or LOG_SHEET
    return res


# ----- who to pitch ---------------------------------------------------------

def _beat_re(term):
    """The press page's own rule (beatRe in press/index.html), so ICE does not
    match "police" here either."""
    if term.endswith("*"):
        return re.compile(r"\b" + re.escape(term[:-1]) + r"\w*", re.I)
    if term == term.upper() and len(term) <= 5:
        return re.compile(r"\b" + re.escape(term) + r"\b")
    return re.compile(r"\b" + re.escape(term) + r"s?\b", re.I)


def build_pitches(catalogue, press, per_piece=6):
    """The reporters whose own bylines fall on a piece's subject: the press
    page's ranking (clips on the topic times the outlet's reach, Vital City's
    press list doubled), cut to the first few, two per outlet at most."""
    outs = {o.get("id"): o for o in press.get("outlets") or []}
    beats = {b: [_beat_re(x) for x in (v.get("terms") or [])] for b, v in (press.get("beats") or {}).items()}

    def size(p):
        s = [o.get("size") or (2 if o.get("tier") == 1 else 1)
             for o in (outs.get(i) for i in [p.get("outlet"), *(p.get("also_at") or [])] if i) if o]
        return max(s) if s else (2 if p.get("tier") == 1 else 1)
    by_beat, meta = defaultdict(list), {}
    for p in press.get("people") or []:
        o = outs.get(p.get("outlet")) or {}
        friend = bool((p.get("vc") or {}).get("press_list"))
        if not (p.get("tier") == 1 or friend):
            continue
        floor = 1 if (o.get("pin") or o.get("core")) else 2
        w = size(p) * (1 if p.get("active") else .55) * (.6 if p.get("scope") == "national+metro" else 1) * (2 if friend else 1)
        for b in p.get("beats") or []:
            if (b.get("count") or 0) >= floor:
                by_beat[b.get("id")].append((p["id"], b["count"], w))
        meta[p["id"]] = [p.get("name"), o.get("name") or p.get("outlet_text") or "", p.get("email") or "", 1 if friend else 0,
                         p.get("outlet") or p["id"]]
    picks, used, labels = {}, set(), {k: v.get("label") for k, v in (press.get("beats") or {}).items()}
    for c in catalogue:
        text = ". ".join(x for x in (c.get("title"), c.get("summary")) if x)
        hits = {b: sum(1 for r in rs if r.search(text)) for b, rs in beats.items()}
        hits = {b: n for b, n in hits.items() if n}
        if not hits:
            continue
        top, best = max(hits.values()), {}
        for b, n in hits.items():
            for pid, cnt, w in by_beat.get(b, []):
                s = cnt * n / top * w
                if s > best.get(pid, (0,))[0]:
                    best[pid] = (s, b, cnt)
        rows, seen = [], Counter()
        for pid, (s, b, cnt) in sorted(best.items(), key=lambda x: -x[1][0]):
            if seen[meta[pid][4]] >= 2:
                continue
            seen[meta[pid][4]] += 1
            rows.append([pid, b, cnt])
            if len(rows) == per_piece:
                break
        if rows:
            picks[c["slug"]] = rows
            used |= {r[0] for r in rows}
    return picks, {i: meta[i][:4] for i in used}, labels


# ----- edits saved from the pages -------------------------------------------

FOLLOW_FIELDS = ("who", "last", "how", "next", "nextd", "note", "at")


def read_store(store):
    """Three kinds of saved edit matter here. "followup:<email>" is a donor
    follow-up from Contacts; "mention:<id>" is an answer from the Review page;
    everything else is a contact edit, carried so a page can add to an earlier
    edit instead of replacing it."""
    follow, verdicts, edits = {}, {}, {}
    for k, v in (store or {}).items():
        if not isinstance(v, dict):
            continue
        if k.startswith("followup:"):
            f = {x: str(v[x])[:600] for x in FOLLOW_FIELDS if v.get(x)}
            if set(f) - {"at"}:
                follow[k[9:].lower()] = f
        elif k.startswith("mention:"):
            if v.get("url") and v.get("kind"):
                verdicts[v["url"]] = v["kind"]
        elif not k.startswith("prospect:"):
            edits[k] = v
    return follow, verdicts, edits


# ----- today's list ---------------------------------------------------------

def plus_year(iso):
    y, m, d = int(iso[:4]) + 1, iso[5:7], iso[8:10]
    return f"{y}-{m}-{'28' if m == '02' and d == '29' else d}"


def build_todo(people, growth, resharing, catalogue, pitches, follow, review, today):
    t = today.isoformat()
    soon, recent = (today + timedelta(days=30)).isoformat(), (today - timedelta(days=60)).isoformat()
    month_ago = (today - timedelta(days=45)).isoformat()
    ask, steps = [], []
    for p in people:
        ems = emails_of(p)
        f = next((follow[e] for e in ems if e in follow), {})
        row = {"n": p.get("n") or p.get("e"), "e": p.get("e"), "org": p.get("inst") or "", "a": round(p.get("damt") or 0),
               "c": p.get("dcnt") or 0}
        if f.get("nextd") and f["nextd"] <= (today + timedelta(days=7)).isoformat():
            steps.append({**row, "d": f["nextd"], "what": f.get("next") or "", "who": f.get("who") or ""})
        last = day(p.get("dlast"))
        if not p.get("don") or len(last) != 10:
            continue
        if any(len(g) > 3 and g[3] and g[0] >= month_ago for g in (p.get("dgifts") or [])):
            continue                                            # gives monthly
        due = plus_year(last)
        if recent <= due <= soon and not (f.get("last") and f["last"] >= (today - timedelta(days=45)).isoformat()):
            ask.append({**row, "d": due, "last": last, "who": f.get("who") or ""})
    ask.sort(key=lambda r: (-r["a"], r["d"]))
    steps.sort(key=lambda r: r["d"])
    wk = ((growth.get("role_flows") or {}).get("week") or {}).get("join") or {}
    fresh = [c for c in sorted(catalogue, key=lambda c: c.get("published_date") or "", reverse=True)
             if (today - timedelta(days=10)).isoformat() <= day(c.get("published_date")) <= t and c.get("slug") in pitches][:4]
    horizon = (today + timedelta(days=8)).isoformat()
    return {"ask": ask[:40], "ask_n": len(ask), "steps": steps[:20],
            "welcome": (wk.get("notable") or [])[:10], "welcome_from": wk.get("from"),
            "pitch": [{"s": c["slug"], "t": c.get("title"), "d": day(c.get("published_date"))} for c in fresh],
            "reshare": [{"date": u.get("post_on"), "label": u.get("label"),
                         "picks": [{"t": p.get("title"), "u": p.get("url"), "slug": p.get("slug")} for p in (u.get("picks") or [])[:2]]}
                        for u in (resharing.get("upcoming") or []) if t <= (u.get("post_on") or "") <= horizon][:5],
            "review": {"mentions": len(review["mentions"]), "names": review["names_total"]}}


# ----- review lists ---------------------------------------------------------

def build_review(people, growth, press, verdicts, edits):
    """Press mentions whose page could not be read, so how they use Vital City
    is unknown; and names guessed from an email address, most important first."""
    size = {norm(o.get("name")): o.get("size") or 0 for o in press.get("outlets") or []}
    ms = []
    skip = re.compile(r"(?:^|, )Vital City$|^Story Archive|^(Public Safety|Criminal Justice) News\b|\| Page \d+ of \d+")
    roundup = re.compile(r"\bheadlines\b|\bbriefing\b|round-?up|morning read|playbook|what we.re reading|links? of the day", re.I)
    for x in growth.get("news_mentions") or []:
        if skip.search(x.get("title") or "") or roundup.search(x.get("title") or ""):     # the same rules as mentions.js
            continue
        if (x.get("kind") != "media" or x.get("incidental") is True or x.get("verified") is False or x.get("own_post")
                or x.get("mention_context") or x.get("verified") is True or x.get("roundup") or x.get("url") in verdicts):
            continue
        ms.append({"u": x.get("url"), "t": x.get("title"), "s": x.get("source") or x.get("domain"), "sn": x.get("snippet") or "",
                   "d": day(x.get("published_iso") or x.get("published")), "w": size.get(norm(x.get("source")), 0)})
    ms.sort(key=lambda r: r["d"], reverse=True)
    ms.sort(key=lambda r: -r["w"])
    for r in ms:
        r.pop("w")
    names, total = [], 0
    official = {"city gov", "state gov", "fed gov", "current nyc.gov", "judge", "elected"}
    for p in people:
        if p.get("ns") != "guess" or not p.get("n") or p.get("unsub") or (edits.get(p.get("e")) or {}).get("n"):
            continue
        # An organization's address, where the guessed "last name" is only
        # the domain (news@example.com read as "News Example").
        site = (p.get("e") or "").split("@")[-1].split(".")[0].lower()
        if site and len(p["n"].split()) > 1 and p["n"].split()[-1].lower() == site:
            continue
        total += 1
        ty = set(p.get("types") or [])
        why = []
        if p.get("don"):
            why.append((500 + min(p.get("damt") or 0, 5000) / 10, "Donor"))
        if p.get("auth"):
            why.append((450, "Contributor"))
        if p.get("wiki"):
            why.append((220, "May be notable"))
        if p.get("press") or "journalist" in ty:
            why.append((260, "Press"))
        if ty & official:
            why.append((240, "Government"))
        if "funder" in ty:
            why.append((260, "Funder"))
        if (p.get("pros") or 0) >= 4:
            why.append((150, "Prospect"))
        eng = (p.get("erate") or 0) * 20 + (p.get("eopen") or 0)
        if (p.get("eopen") or 0) >= 60 and p.get("mem"):
            why.append((40, "Opens most emails"))
        score = sum(w for w, _ in why) + eng / 10 + (25 if p.get("inst") else 0)
        # A full name takes one click to confirm; a run-together one has to be looked up and typed.
        score += 120 if " " in p["n"].strip() else 0
        names.append((score, {"k": p.get("e"), "n": p.get("n"), "fn": p.get("fn") or "", "ln": p.get("ln") or "", "org": p.get("inst") or "",
                              "role": p.get("role") or "", "why": [x for _, x in sorted(why, reverse=True)], "o": p.get("eopen") or 0}))
    names.sort(key=lambda x: -x[0])
    return {"mentions": ms, "names": [r for _, r in names[:600]], "names_total": total}


# ----- search ---------------------------------------------------------------

def build_search(people, catalogue, prospects, cites, press):
    """One short row per thing. People: [name, emails, org, flags, gifts, total
    given, pieces, joined]. Flags: s subscriber, d donor, a contributor,
    p press, w notable, u unsubscribed."""
    P = []
    for p in people:
        ems = [e for e in (p.get("emails") or [p.get("e")]) if e]
        if p.get("e") in ems:
            ems = [p["e"]] + [e for e in ems if e != p["e"]]
        fl = "".join(c for c, k in (("s", "mem"), ("d", "don"), ("a", "auth"), ("p", "press"), ("w", "wiki"), ("u", "unsub")) if p.get(k))
        P.append([p.get("n") or "", ems, p.get("inst") or "", fl, p.get("dcnt") or 0, round(p.get("damt") or 0), p.get("arts") or 0,
                  day(p.get("since"))])
    outlet = {o.get("id"): o.get("name") for o in press.get("outlets") or []}
    known = {e for r in P for e in r[1]}
    return {"people": P,
            "pieces": [[c.get("title"), c.get("slug"), day(c.get("published_date")), ", ".join(c.get("authors") or [])] for c in catalogue],
            "funders": [[f.get("name"), f.get("key"), 1 if f.get("current") else 0, f.get("domain") or ""] for f in prospects.get("funders") or []],
            "cites": [[c.get("title"), c.get("url"), c.get("source") or "", day(c.get("date")), c.get("kind")] for c in cites["rows"]],
            "reporters": [[p.get("name"), p.get("id"), outlet.get(p.get("outlet")) or p.get("outlet_text") or "", p.get("story_count") or 0]
                          for p in press.get("people") or [] if p.get("tier") == 1 or (p.get("email") and p["email"].lower() not in known)]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", help="read inputs from this folder instead of private/ (testing)")
    ap.add_argument("--no-inject", action="store_true")
    ap.add_argument("--out", default=str(OUT))
    a = ap.parse_args()
    src = Path(a.src) if a.src else PRIV
    today = datetime.now(timezone.utc).date()

    growth = load(src / "growth.json", {})
    prospects = load(src / "prospects.json", {})
    press = load(src / "press.json", {})
    resharing = load(src / "resharing.json", {})
    people = load(src / "people.json", [])
    signup_by_email = load(src / "signup_by_email.json", {})
    catalogue = load(ROOT / "data" / "catalogue.json", [])
    if not growth or not catalogue:
        raise SystemExit("links: growth.json or the catalogue is missing; nothing to join")

    follow, verdicts, edits = read_store(load(src / "people_overrides.json", {}))
    # An answer from the Review page settles how a mention uses Vital City;
    # mentions.js reads it as kind_set. "not" means the page isn't about us.
    for x in growth.get("news_mentions") or []:
        if x.get("url") in verdicts:
            x["kind_set"] = verdicts[x["url"]]

    cites = build_citations(prospects, today)
    pieces, signup_since = build_pieces(catalogue, growth, resharing, cites)
    persons = build_people(people, growth, prospects, press, signup_by_email, cites)
    week = build_week(growth, prospects, resharing, cites, growth.get("initiatives") or {}, today,
                      {c.get("slug") for c in catalogue})
    pitches, reporters, beat_labels = build_pitches(catalogue, press)
    for s, rows in pitches.items():
        pieces.setdefault(s, {})["pt"] = rows
    for e, f in follow.items():
        persons.setdefault(e, {})["fw"] = f
    review = build_review(people, growth, press, verdicts, edits)
    ln = (growth.get("mailchimp") or {}).get("total_subscribers")
    size = {"n": ln, "asof": growth.get("generated_at"), "src": "Mailchimp"} if ln else {}
    out = {"generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "citations": cites, "pieces": pieces, "signups_since": signup_since,
           "people": persons, "week": week, "tiers": TIER_LABELS,
           "todo": build_todo(people, growth, resharing, catalogue, pitches, follow, review, today),
           "list": size, "reporters": reporters, "beats": beat_labels, "edits": edits}
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(out, separators=(",", ":"), ensure_ascii=False))
    log(f"links: {len(cites['rows'])} citations, {len(pieces)} pieces, {len(persons)} addresses -> {a.out} "
        f"({Path(a.out).stat().st_size // 1024} KB)")

    for name, data in (("search", build_search(people, catalogue, prospects, cites, press)), ("review", review)):
        f = Path(a.out).with_name(f"{name}.json")
        f.write_text(json.dumps({"generated_at": out["generated_at"], **data}, separators=(",", ":"), ensure_ascii=False))
        log(f"links: {name}.json {f.stat().st_size // 1024} KB")

    # One rule for citations: the growth dashboard counts the same rows.
    if not a.no_inject and cites["rows"]:
        growth["citations"] = {k: cites[k] for k in ("asof", "rule", "monthly", "counts", "indicator_kinds")}
        growth["citations"]["rows"] = [{k: r.get(k) for k in ("date", "kind", "source", "title", "url")} for r in cites["rows"]]
        (src / "growth.json").write_text(json.dumps(growth, indent=2))
        log(f"links: citations written into {src / 'growth.json'}")


if __name__ == "__main__":
    main()
