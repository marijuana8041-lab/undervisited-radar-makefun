# Report: Undervisited Radar

**Date of analysis:** 2026-12-05. **Data source:** the 13 public examples
shipped in the competition kit (`examples/input/`, `examples/reference/`).
The hidden snapshots are simulated by make.fun, not recorded from Roblox;
all numbers below come from those simulated practice snapshots only. No real
Roblox figures are used or claimed anywhere in this report.

## Task

Rank the games under 25,000 total visits most likely to reach 100,000 total
visits within 30 days after the snapshot (at most 10 ids, likeliest first),
or output an empty list when the week looks like one where nothing breaks
out. Scored with an NDCG-style formula (correct picks earn
1/log2(rank+1); wrong picks dilute the score; an empty list scores 1 only
when nothing broke out).

## Method

`main.py` (Python 3.13, standard library only) scores each eligible game by
a projected 30-day total:

1. **Recent level** `L`: median of the last 3 nonzero daily visits
   (spike-resistant; a single huge day cannot set the level).
2. **Growth rate** `r`: log-linear slope of daily visits, capped to
   [-0.05, +0.18] per day. The slower of the 14-day slope and the recent
   4-day slope is used, so a game whose last days already turn down is not
   extrapolated upwards.
3. **Growth duration** `D`: `6 + 120 * (favorites/visits) + 0.3 * avg_session_min`,
   clipped to [4, 20] days. Favorites share and session length are the
   simulation's noisy signals of staying power.
4. **Projection**: daily visits grow at `r` for `D` days, then stay flat
   with a 0.97 daily decay; the sum plus current visits is the projected
   total. Games projecting to at least 60,000 are picked, ranked by
   projected total.

Two guards sit around the projection:

- **Spike episodes.** If a game's peak day jumps to more than 3x the
  median of the 3 days right before it, and the days after the peak decay
  (or the peak is the last day), the game is scored on its pre-spike
  baseline level and slope instead. In the practice data, spike games look
  like `[~100/day x 11, 4000, 2800, 1800, 750, 550]` — a one-day burst
  that fades within days — and naive extrapolation of their slope scores
  them astronomically. The jump is measured against the immediately
  preceding days, not a longer window, so a steady grower whose peak is
  merely the top of a smooth climb (e.g. p09 g60654, peak 810 vs 361
  median of the prior 3 days, ratio 2.2) is never mistaken for a spike,
  while true spikes jump 12–40x.
- **New launches.** Games with 4 or fewer nonzero days are never picked.
  In the practice data only 17 of 296 such games broke out (~6%), and the
  visible features do not separate hits from misses (the highest
  level-to-need launches mostly collapsed to ~30% of their launch level
  within the 30 days).
- **No-breakout weeks.** The week type is read from the established games
  (visits >= 25,000): their daily totals' last-3-days / first-3-days drift
  is 0.85–0.88 in the three no-breakout practice weeks vs 0.98–1.57 in the
  nine breakout weeks. Below 0.93 the program outputs `[]`.

## Practice results (checker: `node examples/reference/checker/pack/main.ts`)

| case | week type (breakouts) | score | bar | result | runtime |
|------|----------------------|-------|-----|--------|---------|
| ex1  | example (1)          | 1.000 | 1.0 | pass   | 48 ms   |
| p01  | quiet (2)            | 0.613 | 0.4 | pass   | 49 ms   |
| p02  | quiet (2)            | 0.613 | 0.4 | pass   | 49 ms   |
| p03  | quiet (3)            | 0.586 | 0.4 | pass   | 59 ms   |
| p04  | normal (5)           | 0.470 | 0.4 | pass   | 50 ms   |
| p05  | normal (4)           | 0.637 | 0.4 | pass   | 47 ms   |
| p06  | normal (7)           | 0.619 | 0.4 | pass   | 46 ms   |
| p07  | viral (15)           | 0.574 | 0.4 | pass   | 45 ms   |
| p08  | viral (14)           | 0.860 | 0.4 | pass   | 46 ms   |
| p09  | viral (16)           | 0.739 | 0.4 | pass   | 51 ms   |
| p10  | none (0)             | 1.000 | 0.4 | pass   | 44 ms   |
| p11  | none (0)             | 1.000 | 0.4 | pass   | 43 ms   |
| p12  | none (0)             | 1.000 | 0.4 | pass   | 43 ms   |

13/13 pass; total score 9.711. Leave-one-case-out validation (re-tuning on
the other 12 cases, testing on the held-out one) passes 12/13 — only p04,
whose breakouts sit barely above 100,000 with modest visible growth, fails
when held out. The chosen parameters sit on a broad plateau: varying the
spike jump 2.5–4.0 or the empty-week drift 0.90–0.97 leaves the total
unchanged, and the pick fraction 0.60–0.65 changes it by less than 0.02
(0.55 costs 0.37; 0.70 costs 0.14).

## Worked example: p08 top 5 picks (viral week, drift 1.57, 14 breakouts)

All five are true breakouts. Each shows the same signature: a smooth,
multi-day climb with no single-day jump, a recent level already near or
above 1,000/day, and a favorites share around 0.04–0.08.

| rank | game | visits | fav share | session | recent level | projected total | actual 30-day total |
|------|------|--------|-----------|---------|--------------|-----------------|---------------------|
| 1 | g1831 | 6,810 | 0.071 | 22.3 min | ~1,366/day | 560,841 | 258,816 |
| 2 | g30685 | 6,416 | 0.053 | 26.8 min | ~861/day | 355,626 | 409,979 |
| 3 | g21666 | 10,373 | 0.082 | 13.6 min | ~1,001/day | 344,391 | 255,846 |
| 4 | g79002 | 5,458 | 0.079 | 19.1 min | ~747/day | 308,431 | 286,346 |
| 5 | g34519 | 6,446 | 0.036 | 13.3 min | ~1,244/day | 221,074 | 269,460 |

Example series (g30685, oldest first):
`[79, 62, 99, 131, 109, 198, 241, 269, 295, 502, 467, 573, 861, 942]` —
roughly a 12x rise over 14 days with no day more than ~1.7x the previous
one. Contrast a spike game from the same practice set (p01 g97760):
`[79, 98, 94, 69, 99, 86, 86, 84, 77, 2547, 1026, 729, 489, 310]` — flat,
then one 30x day that halves daily; its 30-day total was only 13,829.

## Limitations

- **Flat-then-rising games are invisible.** A few games sit flat for 14
  days and only start rising inside the 30 days after the snapshot (e.g.
  p04 g11256: ~70/day flat, 30-day total 129,182). Nothing in the snapshot
  distinguishes them; the program cannot catch them.
- **Marginal breakouts are a coin flip.** Games whose 30-day total lands
  just above 100,000 with modest visible growth (p04 g18291, g93851) are
  often ranked below the pick threshold. p04 is the weakest practice case
  (0.470) for this reason.
- **New launches are deliberately skipped.** A few do explode (p05 g75490:
  one day of history, 828 visits, 30-day total 428,716), but at a ~6% hit
  rate the expected value of picking them is negative, especially in quiet
  weeks where each wrong pick dilutes the score.
- **Week-type detection has one threshold.** The 0.93 drift cut sits in a
  clean gap in the practice data (0.88 vs 0.98), but a hidden no-breakout
  week drifting slightly higher, or a quiet week drifting slightly lower,
  would flip the empty-list decision and cost that whole case.
- **Parameters are fitted to 12 simulated weeks.** The hidden weeks come
  from the same simulator, but with only 12 practice weeks the fit could
  still be optimistic; the leave-one-out check above is the honest
  estimate (12/13).
