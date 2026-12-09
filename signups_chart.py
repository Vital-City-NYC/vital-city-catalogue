#!/usr/bin/env python3
"""Daily and weekly newsletter-signup charts from Ghost, current to today.

    python3 signups_chart.py                  # Aug. 1 to today, daily + weekly
    python3 signups_chart.py --since 2026-01-01
    python3 signups_chart.py --out ~/Desktop

Counts Ghost signup events (one per new member), by New York date. Bulk imports
(event registration lists) are left out, since nobody signed up on the site.
A dashed line marks Aug. 7, 2026, when some articles began asking for an email.
Needs GHOST_ADMIN_KEY or private/.ghost_admin_key (see growth_pull.py).
"""
import argparse, collections, datetime as dt, json, os, sys, urllib.parse
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent))
import growth_pull as gp

NY = ZoneInfo("America/New_York")
GATE = dt.date(2026, 8, 7)
MON = ["Jan.", "Feb.", "March", "April", "May", "June", "July", "Aug.", "Sept.", "Oct.", "Nov.", "Dec."]


def ap(d, year=False):
    s = f"{MON[d.month - 1]} {d.day}"
    return s + (f", {d.year}" if year else "")


def pull(since):
    tok = gp._ghost_admin_token()
    if not tok:
        raise SystemExit("GHOST_ADMIN_KEY not set")
    days, imports, cursor = collections.Counter(), 0, None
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
            days[day] += 1
        cursor = batch[-1].get("data", {}).get("id") or batch[-1].get("id")
        if done or not cursor:
            break
    if not days:
        raise SystemExit("FAIL: Ghost returned no signups in the window")
    return days, imports


def style(ax):
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.tick_params(axis="y", length=0, labelsize=9, colors="#707175")
    ax.tick_params(axis="x", labelsize=9, colors="#707175")
    ax.grid(axis="y", color="#e5e5e5", linewidth=0.8)
    ax.set_axisbelow(True)


def main():
    ap_ = argparse.ArgumentParser()
    ap_.add_argument("--since", default="2026-08-01")
    ap_.add_argument("--out", default=str(Path.home() / "Desktop"))
    a = ap_.parse_args()
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.dates as mdates

    since = dt.date.fromisoformat(a.since)
    today = dt.datetime.now(NY).date()
    days, imports = pull(since)
    span = [since + dt.timedelta(n) for n in range((today - since).days + 1)]
    vals = [days.get(d, 0) for d in span]
    out = Path(os.path.expanduser(a.out))
    tag = f"{MON[since.month-1].rstrip('.')}-{MON[today.month-1].rstrip('.')}-{today.year}"
    src = (f"Source: Ghost signup events, by New York date, {ap(since, True)} to {ap(today, True)}"
           f"; today's count is partial. Bulk imports excluded"
           + (f" ({imports:,} in this window)." if imports else "."))

    # daily
    fig, ax = plt.subplots(figsize=(12, 5.2), dpi=200)
    colors = ["#ff7c53" if d >= GATE else "#c9cacc" for d in span]
    ax.bar(span, vals, width=0.85, color=colors)
    style(ax)
    ax.xaxis.set_major_locator(mdates.WeekdayLocator(byweekday=0, interval=2))
    ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: ap(mdates.num2date(x).date())))
    if since < GATE <= today:
        ax.axvline(GATE - dt.timedelta(hours=12), color="#1a1a1a", ls="--", lw=1)
        ax.text(GATE, max(vals) * 0.97, "  Some articles start asking for an email, Aug. 7",
                fontsize=9, va="top", color="#1a1a1a")
    ax.annotate(f"{vals[-1]}", (span[-1], vals[-1]), xytext=(0, 3), textcoords="offset points",
                ha="center", fontsize=8, color="#1a1a1a")
    total = sum(vals)
    fig.suptitle("Vital City newsletter signups by day", x=0.06, ha="left", fontsize=15, fontweight="bold")
    ax.set_title(f"{total:,} signups from {ap(since)} through {ap(today, True)}", loc="left",
                 fontsize=10, color="#707175")
    fig.text(0.06, 0.015, src, fontsize=7.5, color="#707175")
    fig.tight_layout(rect=(0.02, 0.04, 1, 0.97))
    p1 = out / f"Vital-City-Signups-by-Day-{tag}.png"
    fig.savefig(p1)
    plt.close(fig)

    # weekly (Monday starts; the current week is partial)
    wk = collections.Counter()
    for d, v in zip(span, vals):
        wk[d - dt.timedelta(d.weekday())] += v
    weeks = sorted(wk)
    fig, ax = plt.subplots(figsize=(12, 5.2), dpi=200)
    wv = [wk[w] for w in weeks]
    ax.bar(weeks, wv, width=5.5, color=["#ff7c53" if w + dt.timedelta(6) >= GATE else "#c9cacc" for w in weeks])
    style(ax)
    ax.set_xticks(weeks[::2])
    ax.set_xticklabels([ap(w) for w in weeks[::2]])
    for w, v in zip(weeks, wv):
        ax.annotate(f"{v}", (w, v), xytext=(0, 3), textcoords="offset points", ha="center", fontsize=8)
    fig.suptitle("Vital City newsletter signups by week", x=0.06, ha="left", fontsize=15, fontweight="bold")
    ax.set_title(f"Weeks start Monday; the week of {ap(weeks[-1])} is partial", loc="left",
                 fontsize=10, color="#707175")
    fig.text(0.06, 0.015, src, fontsize=7.5, color="#707175")
    fig.tight_layout(rect=(0.02, 0.04, 1, 0.97))
    p2 = out / f"Vital-City-Signups-by-Week-{tag}.png"
    fig.savefig(p2)
    plt.close(fig)

    print(f"{total:,} signups; today {vals[-1]}; yesterday {vals[-2] if len(vals) > 1 else 0}")
    print(p1)
    print(p2)


if __name__ == "__main__":
    main()
