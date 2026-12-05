#!/usr/bin/env python3
"""Undervisited Radar: rank the next Roblox breakout.

Reads one simulated snapshot (JSON) and writes a ranked list of at most 10
eligible game ids (visits < 25000) most likely to reach 100,000 total visits
within the 30 days after the snapshot.

Method (fitted on the kit's 12 public practice snapshots):
  * For each eligible game, project its next-30-day visits by extrapolating
    its recent daily level with its log-linear growth rate, sustained for a
    duration that grows with its favorites share and session length
    ("staying power"), then flat with a small decay.
  * A one-day spike that fades (a sharp jump from the immediately preceding
    days, followed by geometric decay) is detected and the game is scored on
    its pre-spike baseline instead, so spike games do not explode the
    ranking. The jump is measured against the 3 days right before the peak,
    not a longer window, so a steady grower whose peak is merely the top of
    a smooth climb is never mistaken for a spike.
  * Brand-new launches (4 or fewer days of history) are lottery tickets in
    the practice data (only ~6% break out, with no visible feature separating
    hits from misses), so they are never picked.
  * The week type is read from the established games (visits >= 25000):
    when their daily totals drift down (last 3 days vs first 3 days below
    0.93) the week looks like a no-breakout week and the program outputs an
    empty list, which is the only passing answer then.

Usage:
  python3 main.py                 # reads /input/*.in, writes /output/<id>.out
  python3 main.py <in> <out>      # explicit paths (local testing)

Standard library only. Deterministic. No network, no environment secrets.
"""

import glob
import json
import math
import os
import sys

# --- tuned constants (fitted on the 12 public practice snapshots) ---
SPIKE_JUMP = 3.0      # peak / median of the 3 days before it: a spike jumps
NEW_NZ = 4            # games with <= this many nonzero days are new launches
R_MIN = -0.05         # floor on the daily log growth rate
R_CAP = 0.18          # cap on the daily log growth rate
D_BASE = 6.0          # base growth duration in days
D_FAV = 120.0         # extra duration per unit of favorites share
D_SESS = 0.3          # extra duration per minute of session length
D_MIN = 4
D_MAX = 20
DECAY = 0.97          # daily decay factor after the growth duration ends
EMPTY_DRIFT = 0.93    # established-games drift below this -> empty list
PICK_FRAC = 0.6       # pick games whose projected total is >= this * 100000
TARGET = 100000
MAX_PICKS = 10
ELIGIBLE_VISITS = 25000


def median(xs):
    xs = sorted(xs)
    n = len(xs)
    if n == 0:
        return 0.0
    return xs[n // 2] if n % 2 else 0.5 * (xs[n // 2 - 1] + xs[n // 2])


def log_slope(pts):
    """Slope of a least-squares line through (x, log value) points."""
    if len(pts) < 2:
        return None
    mx = sum(p[0] for p in pts) / len(pts)
    my = sum(p[1] for p in pts) / len(pts)
    den = sum((p[0] - mx) ** 2 for p in pts)
    if den <= 0:
        return 0.0
    return sum((p[0] - mx) * (p[1] - my) for p in pts) / den


def project_total(game):
    """Projected total visits 30 days after the snapshot.

    Returns 0.0 for games that are not ranked (no history, or a new launch).
    """
    daily = list(game.get("daily_visits") or [])
    if not daily:
        return 0.0
    nz = [x for x in daily if x > 0]
    nzc = len(nz)
    if nzc == 0 or nzc <= NEW_NZ:
        return 0.0
    visits = game.get("visits", 0)
    fav = game.get("favorites", 0) / max(1, visits)
    sess = game.get("avg_session_min", 0) or 0

    n = len(daily)
    # --- spike episode: one huge day, then geometric decay -------------
    # A spike is a sharp jump from the days right before the peak. A steady
    # grower's peak is only ~2x its recent days; a spike is 10-40x.
    level = None
    rate = None
    if nzc >= 8:
        peak_i = max(range(n), key=lambda i: daily[i])
        pre = [x for x in daily[max(0, peak_i - 7):peak_i] if x > 0]
        prev3 = [x for x in daily[max(0, peak_i - 3):peak_i] if x > 0]
        if len(pre) >= 3 and len(prev3) >= 2:
            jump_med = median(prev3)
            if jump_med > 0 and daily[peak_i] > SPIKE_JUMP * jump_med:
                post = daily[peak_i + 1:]
                decayed = (len(post) == 0) or (post[-1] < 0.85 * daily[peak_i])
                if decayed:
                    # Score on the pre-spike baseline, not the spike.
                    level = median(pre)
                    pts = [(i, math.log(x + 1.0))
                           for i, x in enumerate(daily[:peak_i]) if x > 0]
                    r = log_slope(pts)
                    rate = 0.0 if r is None else max(R_MIN, min(R_CAP, r))

    if level is None:
        # Recent level: median of the last 3 nonzero days (spike-resistant).
        recent = [x for x in daily[-7:] if x > 0]
        if len(recent) >= 3:
            level = median(recent[-3:])
        else:
            level = sum(recent) / len(recent)
        pts = [(i, math.log(x + 1.0)) for i, x in enumerate(daily) if x > 0]
        r_long = log_slope(pts)
        r_rec = log_slope(pts[-4:]) if len(pts) >= 3 else None
        rl = 0.0 if r_long is None else max(R_MIN, min(R_CAP, r_long))
        rr = rl if r_rec is None else max(R_MIN, min(R_CAP, r_rec))
        # Take the slower of the long-run and recent growth: a game whose
        # last days already turn down is not extrapolated upwards.
        rate = min(rl, rr)

    if level <= 0:
        return 0.0

    duration = D_BASE + D_FAV * fav + D_SESS * sess
    duration = max(D_MIN, min(D_MAX, duration))
    growth = 1.0 + rate
    future = 0.0
    peak_level = level * (growth ** duration)
    for t in range(1, 31):
        if t <= duration:
            future += level * (growth ** t)
        else:
            future += peak_level * (DECAY ** (t - duration))
    return visits + future


def week_drift(games):
    """Drift of established games' daily totals: last 3 days / first 3 days.

    Viral weeks drift up, quiet weeks sit near flat, no-breakout weeks drift
    down. Returns 1.0 when there are no established games to read.
    """
    est = [g for g in games if g.get("visits", 0) >= ELIGIBLE_VISITS]
    if not est:
        return 1.0
    width = min(len(g.get("daily_visits") or []) for g in est)
    if width < 3:
        return 1.0
    totals = [sum((g.get("daily_visits") or [])[i] for g in est)
              for i in range(width)]
    first = sum(totals[:3]) / 3.0
    if first <= 0:
        return 1.0
    return (sum(totals[-3:]) / 3.0) / first


def rank(snapshot):
    games = snapshot.get("games") or []
    if week_drift(games) < EMPTY_DRIFT:
        return []
    scored = []
    for game in games:
        if game.get("visits", 0) >= ELIGIBLE_VISITS:
            continue
        total = project_total(game)
        if total >= TARGET * PICK_FRAC:
            scored.append((total, game["id"]))
    # Highest projected total first; id breaks ties deterministically.
    scored.sort(key=lambda item: (-item[0], item[1]))
    return [gid for _, gid in scored[:MAX_PICKS]]


def run(in_path, out_path):
    with open(in_path, "r", encoding="utf-8") as fh:
        snapshot = json.load(fh)
    ranked = rank(snapshot)
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as fh:
        fh.write(json.dumps({"ranked": ranked}) + "\n")


def main(argv):
    if len(argv) >= 3:
        run(argv[1], argv[2])
        return
    in_dir = "/input"
    out_dir = "/output"
    paths = sorted(glob.glob(os.path.join(in_dir, "*.in")))
    for in_path in paths:
        stem = os.path.splitext(os.path.basename(in_path))[0]
        run(in_path, os.path.join(out_dir, stem + ".out"))


if __name__ == "__main__":
    main(sys.argv)
