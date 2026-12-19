# E4 generalization on five unseen instances

Replay E0 and E4 on the 25 already-trained F4 r04 champions for I01, I04, I05, I06, and I07 (GP seeds 42–46). No GP training is performed. E0 and E4 use the same Test25 payload, simulator seed 0, champion pair, and initial vehicle positions for each matched seed.

The E4 selector and native source are pinned to commit `a4262f0af08ebc4945810632de512e63d9453b67`. The E4 rule is unchanged: minimize the number of newly late original orders per vehicle at S and among finalists at R; GP score and existing tie-breaks resolve ties.

## Overall results

Mean/median/std/worst J are across 25 paired champions. Delay, distance, and late orders are summed; zero-delay counts runs with no late order. Runtime columns report median and cumulative scorer time.

| Variant | Mean J | Median J | Std J | Worst J | Late orders | Delay seconds | Distance km | Zero-delay | Runtime median (s) | Runtime total (s) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
{{OVERALL_TABLE}}

## Per-instance results

| Instance | Variant | Mean J | Median J | Std J | Worst J | Late orders | Delay seconds | Distance km | Zero-delay | Runtime median (s) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
{{INSTANCE_TABLE}}

## Paired E4 vs E0

Across 25 matched seed pairs: late-order count lower/equal/higher = {{LATE_FEWER}}/{{LATE_EQUAL}}/{{LATE_MORE}}; total delay lower/equal/higher = {{DELAY_LOWER}}/{{DELAY_EQUAL}}/{{DELAY_HIGHER}}; J lower/equal/higher = {{J_BETTER}}/{{J_EQUAL}}/{{J_WORSE}}.

Newly late order records in E4 relative to E0: {{NEW_LATE_COUNT}}.

{{NEW_LATE_LIST}}

## Audit

{{AUDIT_PASS}}/{{ROLLOUTS}} rollouts passed scorer and independent log checks. All 25 pairs were checked for identical champion hashes, Test25 payload hash, simulator seed, and initial-location hash. The Python/native E4 parity checks covered {{PARITY_CANDIDATES}} candidate insertions across {{PARITY_GROUPS}} insertion groups.

The stored Test25 scores from the separate DMD24 Top5 campaign are not reused because their AST hashes differ from the r04 champions. E0 is replayed for all 25 champions in the same evaluator session as E4. An independently saved R13 result is also checked for {{R13_REFERENCE_CHECKS}} I06 seeds when its champion and payload hashes match exactly.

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

