# Undervisited Radar: Rank the Next Roblox Breakout

[![make.fun](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![rank](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/marijuana8041-lab/undervisited-radar-makefun/rank.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![reward](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/marijuana8041-lab/undervisited-radar-makefun/reward.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)

A self-contained Python 3.13 program (`main.py`, standard library only) that
reads one snapshot of game records and ranks the under-25,000-visit games
most likely to pass 100,000 visits within the next 30 days.

## How it works

1. **Project each game's next 30 days.** Recent daily level (median of the
   last 3 nonzero days) is extrapolated with the game's log-linear growth
   rate (the slower of its 14-day and recent-4-day slopes), sustained for a
   duration that grows with its favorites share and session length, then
   held flat with a small decay.
2. **Ignore one-day spikes.** A sharp jump from the immediately preceding
   days, followed by decay, is a spike episode: the game is scored on its
   pre-spike baseline, not on the spike.
3. **Skip brand-new launches.** Games with 4 or fewer days of history are
   lottery tickets in the practice data (about 6% break out, with no visible
   feature separating hits from misses), so they are never picked.
4. **Detect no-breakout weeks.** When the established games' (visits
   >= 25,000) daily totals drift down (last 3 days / first 3 days < 0.93),
   the week looks like one where nothing breaks out, and the program outputs
   an empty list — the only answer that scores on such a week.

Games are ranked by projected 30-day total; those projecting to at least
60,000 are picked, at most 10.

## Usage

```sh
python3 main.py                 # reads /input/*.in, writes /output/<id>.out
python3 main.py <input> <output>   # explicit paths (local testing)
```

Deterministic, no network, no environment access, runs in ~50 ms per
snapshot (limit: 2 s).

## Local results (public examples, 2026-12-05)

| case | score | bar | result |
|------|-------|-----|--------|
| ex1  | 1.000 | 1.0 | pass |
| p01  | 0.613 | 0.4 | pass |
| p02  | 0.613 | 0.4 | pass |
| p03  | 0.586 | 0.4 | pass |
| p04  | 0.470 | 0.4 | pass |
| p05  | 0.637 | 0.4 | pass |
| p06  | 0.619 | 0.4 | pass |
| p07  | 0.574 | 0.4 | pass |
| p08  | 0.860 | 0.4 | pass |
| p09  | 0.739 | 0.4 | pass |
| p10  | 1.000 | 0.4 | pass |
| p11  | 1.000 | 0.4 | pass |
| p12  | 1.000 | 0.4 | pass |

13/13 pass, total NDCG-style score 9.711. See `REPORT.md` for the method,
features, and limitations.

## Files

- `main.py` — the entry, the only code file (Python 3.13, stdlib only)
- `README.md` — this file
- `REPORT.md` — method, practice results, worked example, limitations
- `LICENSE` — MIT (created by `makefun init`)

## License

MIT — see `LICENSE`.
