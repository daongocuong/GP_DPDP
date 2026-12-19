# E4 generalization on five unseen instances

Replay E0 and E4 on the 25 already-trained F4 r04 champions for I01, I04, I05, I06, and I07 (GP seeds 42–46). No GP training is performed. E0 and E4 use the same Test25 payload, simulator seed 0, champion pair, and initial vehicle positions for each matched seed.

The E4 selector and native source are pinned to commit `a4262f0af08ebc4945810632de512e63d9453b67`. The E4 rule is unchanged: minimize the number of newly late original orders per vehicle at S and among finalists at R; GP score and existing tie-breaks resolve ties.

## Overall results

Mean/median/std/worst J are across 25 paired champions. Delay, distance, and late orders are summed; zero-delay counts runs with no late order. Runtime columns report median and cumulative scorer time.

| Variant | Mean J | Median J | Std J | Worst J | Late orders | Delay seconds | Distance km | Zero-delay | Runtime median (s) | Runtime total (s) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| E0 | 44.35 | 44.72 | 7.57 | 57.54 | 0 | 0 | 5,543.6 | 25/25 | 0.680 | 16.68 |
| E4 | 42.63 | 42.54 | 8.30 | 57.54 | 0 | 0 | 5,328.5 | 25/25 | 0.704 | 17.03 |

## Per-instance results

| Instance | Variant | Mean J | Median J | Std J | Worst J | Late orders | Delay seconds | Distance km | Zero-delay | Runtime median (s) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| I01 | E0 | 49.59 | 50.12 | 8.40 | 57.54 | 0 | 0 | 1,239.8 | 5/5 | 0.653 |
| I01 | E4 | 49.65 | 50.12 | 8.47 | 57.54 | 0 | 0 | 1,241.3 | 5/5 | 0.619 |
| I04 | E0 | 45.26 | 45.92 | 4.60 | 49.92 | 0 | 0 | 1,131.6 | 5/5 | 0.681 |
| I04 | E4 | 43.46 | 43.26 | 4.37 | 49.92 | 0 | 0 | 1,086.5 | 5/5 | 0.716 |
| I05 | E0 | 36.46 | 36.72 | 0.65 | 37.20 | 0 | 0 | 911.5 | 5/5 | 0.680 |
| I05 | E4 | 36.06 | 36.72 | 1.47 | 37.20 | 0 | 0 | 901.4 | 5/5 | 0.747 |
| I06 | E0 | 40.26 | 42.64 | 5.47 | 45.28 | 0 | 0 | 1,006.6 | 5/5 | 0.689 |
| I06 | E4 | 35.23 | 31.78 | 5.48 | 43.56 | 0 | 0 | 880.8 | 5/5 | 0.698 |
| I07 | E0 | 50.16 | 51.80 | 6.76 | 56.40 | 0 | 0 | 1,254.1 | 5/5 | 0.699 |
| I07 | E4 | 48.74 | 48.52 | 7.67 | 56.40 | 0 | 0 | 1,218.5 | 5/5 | 0.727 |

## Paired E4 vs E0

Across 25 matched seed pairs: late-order count lower/equal/higher = 0/25/0; total delay lower/equal/higher = 0/25/0; J lower/equal/higher = 9/14/2.

Newly late order records in E4 relative to E0: 0.

- None.

## Audit

50/50 rollouts passed scorer and independent log checks. All 25 pairs were checked for identical champion hashes, Test25 payload hash, simulator seed, and initial-location hash. The Python/native E4 parity checks covered 2,394 candidate insertions across 325 insertion groups.

The stored Test25 scores from the separate DMD24 Top5 campaign are not reused because their AST hashes differ from the r04 champions. E0 is replayed for all 25 champions in the same evaluator session as E4. An independently saved R13 result is also checked for 5 I06 seeds when its champion and payload hashes match exactly.

Runtime includes the E4 tracing and parity instrumentation and is measured at the scorer and subprocess levels. It is intended for within-campaign comparison, not as an external benchmark. Test25 is used only for retrospective comparison; no official champion is selected or changed.

## Files

- `rollouts.csv`: E0/E4 outcomes for all 50 replays, including hashes and runtime.
- `paired_results.csv`: one matched row per instance and GP seed.
- `summary.csv`: overall and per-instance statistics.
- `order_results.csv`, `new_late_orders.csv`: per-order delays and newly late cases.
- `decision_trace.jsonl`: full E0/E4 decision traces.
- `audit_summary.json`, `preflight.json`, `run_manifest.json`: audit and provenance.
- `pinned_e4/`: E4 selector, replay and native source pinned to the requested commit.

## Manual run

From `D:\LA\GP_DPDP`, run:

```powershell
.\research\results\f4_e4_generalization\run.ps1
```

The script builds the pinned E4 native module with MSVC 14.44, then runs 12 workers. It can resume valid per-run JSON results and refuses to overwrite finalized results.
