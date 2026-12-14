"""Turn downloaded usage logs (tools/fetch_reports.py) into a bug-hunting summary. For the maintainer.

    python tools/log_report.py reports [--since 20261201]           summary of every install and session
    python tools/log_report.py reports --session 20261209-123839     one session as a timeline, checks left out

Prints no names: the logs carry none (telemetry.py), and problem reports are the user's own words."""
import argparse
import collections
import json
import pathlib
import statistics
import sys

NOISE = {"check", "http", "ws", "heartbeat", "session_start", "availability", "plan", "learned_cars", "notify"}
PROBLEMS = ["error", "ws_error", "book_error", "check_fail", "http_fail", "rate_limited", "booking_paused", "reserve_refused", "seats_unusable",
            "missed", "update_failed", "pdf_fail", "pay_link_fail", "pay_link_dead", "recover_drop_hold", "transfer_error",
            "extra_hold_cancelled", "user_report"]


def load(path):
    rows = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            r = json.loads(line)
        except ValueError:
            continue
        if isinstance(r, dict) and "kind" in r:
            rows.append(r)
    return rows


def sessions(root, since=""):
    for f in sorted(pathlib.Path(root).rglob("*.jsonl"), key=lambda p: p.name):
        if f.stem >= since:
            yield f.parent.name, f.stem, load(f)


def short(r, width=200):
    return json.dumps({k: v for k, v in r.items() if k not in ("t", "ts", "kind")}, ensure_ascii=False)[:width]


def summary(root, since):
    by_install = collections.defaultdict(list)
    for inst, name, rows in sessions(root, since):
        by_install[inst].append((name, rows))
    for inst, items in by_install.items():
        os_ = versions = set()
        kinds, took, examples, states = collections.Counter(), [], {}, collections.Counter()
        hours, empty, unclean, backwards, ends, no_ws = 0.0, 0, 0, 0, collections.Counter(), []
        link_ages = []
        versions = sorted({r.get("version") for _, rows in items for r in rows if r["kind"] == "start" and r.get("version")})
        for name, rows in items:
            if not rows:
                empty += 1
                continue
            hours += max(0.0, (rows[-1]["ts"] - rows[0]["ts"]) / 3600)
            backwards += sum(1 for a, b in zip(rows, rows[1:]) if b["ts"] < a["ts"] - 60)
            unclean += "stop" not in {r["kind"] for r in rows}
            if any(r["kind"] == "held" for r in rows) and not any(r["kind"] == "ws" for r in rows):
                no_ws.append(name)          # holds but no websocket event at all: no Pay links, no payment news
            only_waiting = all(r.get("state") in (None, "setup", "idle", "paused", "starting") for r in rows if r["kind"] == "state")
            if len(rows) < 30 and only_waiting:
                empty += 1
            for r in rows:
                k = r["kind"]
                kinds[k] += 1
                if k == "held":
                    took.append(r.get("took_s") or 0)
                if k == "pay_link_dead" and r.get("age_s"):
                    link_ages.append(r["age_s"])
                if k == "hold_end":
                    why = str(r.get("why"))
                    ends["expired unpaid" if "expire" in why else why] += 1
                if k == "state":
                    states[(r.get("state"), str(r.get("detail"))[:60])] += 1
                if k in PROBLEMS and k not in examples:
                    examples[k] = f"{name} {r.get('t', '')[:8]} {short(r)}"
        print(f"\n## install {inst[:8]}  versions {', '.join(versions) or '?'}  {len(items)} sessions, {hours:.1f} h"
              f" (no stop event: {unclean}, only waiting/setup: {empty}, clock jumps back: {backwards})")
        print(f"   bookings: {kinds['detect']} detections, {kinds['reserve_sent']} reserves, {kinds['held']} held, {kinds['paid']} paid,"
              f" ends {dict(ends)}" + (f", seats to held median {statistics.median(took):.2f} s" if took else ""))
        if no_ws:
            print(f"   WEBSOCKET DOWN while seats were held (no Pay links possible): {no_ws}")
        if link_ages:
            print(f"   bank pages died after {min(link_ages)}-{max(link_ages)} s ({len(link_ages)} links)")
        top_states = [f"{s}: {d}" for (s, d), _ in states.most_common(4)]
        print(f"   states seen: {top_states}")
        app = collections.Counter(r.get("action") for _, rows in items for r in rows if r["kind"] == "miniapp")
        if app:
            print(f"   mini app: {dict(app)}")
        for k in PROBLEMS:
            if kinds[k]:
                print(f"   {k:<20} {kinds[k]:>6}  e.g. {examples[k]}")
        for _, rows in items:
            for r in rows:
                if r["kind"] == "user_report":
                    print(f"   REPORT {r.get('t', '')[:8]}: {r.get('note')}")


def timeline(root, session, width):
    for inst, name, rows in sessions(root):
        if name == session:
            for r in rows:
                if r["kind"] not in NOISE:
                    print(f"{r.get('t', '')[:12]} {r['kind']:<20} {short(r, width)}")
            return
    sys.exit(f"no session {session} under {root}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("root")
    ap.add_argument("--since", default="", help="only sessions on or after this day (YYYYMMDD)")
    ap.add_argument("--session", help="print one session as a timeline")
    ap.add_argument("--width", type=int, default=220)
    a = ap.parse_args()
    timeline(a.root, a.session, a.width) if a.session else summary(a.root, a.since)
