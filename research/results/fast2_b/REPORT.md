# FAST2-B benchmark report

## Scope and implementation

FAST2-B compiles the S and R trees into immutable C++ postfix programs and caches the compiled schema/layout by tree hash within each worker. The native evaluator takes a Python feature dictionary for each score call. Candidate generation, feature creation, candidate order, the Python comparison key and tie-breaking, mutable simulator state, and the F4 semantics remain unchanged. No GP training was run.

The proposed target was a 20% runtime reduction, or at least `1.25x` median rollout speedup. The target was not met.

## Manual benchmark

Run `20261220_144840` completed on the pinned Windows bundle using 16 workers, empty fitness cache, identical parity tracing, and the 600-second per-case timeout. FAST2-A control ran first, followed by FAST2-B. Raw case outputs, CPU samples, preflight output, and the generated summary are in [`runs/20261220_144840/`](runs/20261220_144840/).

The run built with CPython 3.13.17 and MSVC toolset 14.44.35207 using `/fp:strict`. The staged native hashes were `f4batch` `07a91ef77338d0a7f245e4ffac11c110c5e4cb9ffba5c38f43d7052983d160eb` and `fast_forecast` `06f782af4a3a5d11cdf66bd5a8826cf87e18752d035c095e03895205f7965cd5`; every case record carries the same hashes.

| Measure | Result |
|---|---:|
| Cases with semantic parity | 16/16 |
| FAST2-A control cases passing | 16/16 |
| FAST2-B cases passing | 16/16 |
| Median per-case rollout speedup (control / FAST2-B) | 0.98699x |
| Median per-case wall speedup (control / FAST2-B) | 0.99019x |
| Proposed 1.25x target | Not met |

By instance, median rollout speedup was I17 `1.00087x`, I41 `0.98180x`, I49 `1.01103x`, and I57 `0.91936x`. Ratios below `1.0x` mean FAST2-B took longer. The I57/G1_P87 case completed in 506.79 seconds in FAST2-B versus 470.15 seconds in control (`0.9277x`, about 7.2% slower); it remained under the 600-second timeout. I49/G1_P87 was `0.8897x`.

The evaluator CPU monitor recorded 471.1 seconds for the control batch and 507.7 seconds for FAST2-B. Across the 16 case records, summed rollout elapsed time was 2,358.34 seconds for control and 2,502.14 seconds for FAST2-B. These are respectively batch wall time and the sum of overlapping per-case durations; neither is the median metric above.

## Semantic parity evidence

Every case is `PASS_MATCH`. The summarizer compared exact inputs and partition hashes; candidate count and candidate sets; S and R evaluation counts; terminal values; batch canonical and batch result trace hashes; ranking trace hashes and counts; and result fields including decision signature, initial locations, distance, tardiness, recalculated J, audit decisions, deliveries, orders, and items. All comparisons matched. Independent audit status was `PASS` for both modes in every case.

FAST2-B native R evaluation counts matched routing evaluation counts in every case. The count was 4,540 on I17, 75,900 on I41, 228,300 on I49, and 303,100 on I57 for each saved tree pair; two compiled tree programs were cached per worker. The separate native preflight compared Python and C++ score bits for 10 S/R programs over 4,105 feature vectors each (41,050 comparisons), with matching protected-division and saturation counters.

## Bottlenecks and limits of this measurement

The recorded feature-extraction counter summed to 1,686.20 seconds in control and 1,827.31 seconds in FAST2-B across the 16 case records. Machine-wide sampled CPU averaged 40.5% for control and 39.3% for FAST2-B, with 100% peaks in both. Task dispatch wait summed to 2.37 and 2.34 seconds respectively. These counters do not isolate per-worker idle time.

This run counted native R evaluations but did not time native R evaluation separately from Python-to-C++ dictionary conversion, Python feature construction, or ranking. It therefore confirms that all R calls used the native path but cannot identify which subphase caused the small median regression. The large S candidate counts and recorded feature-extraction time make feature construction and Python-side per-candidate work priorities for the next profile; the run does not prove their individual shares.

## Recommendation

Keep FAST2-B available on its research branch as a parity-verified experiment, but do not treat it as a runtime optimization. For FAST2-C, first add separate timing for feature creation, Python-to-C++ marshalling, native R evaluation, and ranking. If marshalling is material, evaluate a batch interface over schema-ordered binary64 feature rows to reduce Python/C++ crossings, while keeping feature values, candidate order, score order, tie-breaking, decisions, and J covered by the same parity checks. Do not change simulator semantics or GP operators.

## Publication state

The results are kept on the separate `fast2-b` branch. This branch is not merged into `main`.
