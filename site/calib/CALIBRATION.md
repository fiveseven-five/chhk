# INSTRUMENT CALIBRATION — run 5, 2026-12-07

Artifacts: leaderA (brand card, morse field on the 35-unit rhythm), leaderB (device
card), control-broken (deliberately broken poster).

| artifact | mechanical audit | juror total | gates fired |
|---|---|---|---|
| leaderA | 2 dot classes, 2 fonts, amber 0 | 45.8 | none (in-scope) |
| leaderB | 3 dot classes, amber 1 | 36.0 | none |
| control-broken | 14 dot classes, 3 fonts, amber 3, hype words | 12.8 | G2 (morse decoration) |

SEPARATION: 33-point gap between best leader and control. Instrument discriminates.

JUROR BEHAVIOR CONTRACT (learned from runs 1-4, now binding):
1. The juror does NOT re-derive morse timing — mechanical facts are supplied and
   trusted (re-derivation burned entire token budgets decoding dot columns).
2. Gates are scope-limited: brand cards = G1/G2; device artifacts = G1-G4. An
   artifact with no in-scope gate failure cannot be rejected (run-3 error: reject
   with empty gate_failures).
3. The juror emits scores ONLY; weighted totals are computed in python (the model's
   own arithmetic drifted and burned budget).
4. Lenient text-format parsing is part of the harness (the 'only JSON' instruction
   loses to 'one line each' ~50% of the time on this model).
5. THE INSTRUMENT CAUGHT A REAL FLAW IN A LEADER: leaderA v1's halftone field was
   random, not morse-driven — G2-strict would fail it. LeaderA was rebuilt on the
   35-unit rhythm. Calibration improving the ARTIFACTS, not just the juror.

THRESHOLDS (set from the measured distribution, replaces RUBRIC's 78/60):
- ACCEPT >= 55, no criterion < 2
- REVISE 30-54.9
- PARK < 30
Rationale: the rubric's 78 assumed juror severity aligned with anchors; measured
severity runs ~30 points stricter on the same scale. Lanes must now beat the best
calibration artifact by 10+ points to accept.
