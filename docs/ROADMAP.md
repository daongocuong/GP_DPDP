# Roadmap

1. Fix EXPORT-001 and add a focused regression for operator-statistics export.
2. Validate fixed-tree large-instance cases through the production coordinator, ledger, and audit path with exactly 16 workers and the 600-second limit.
3. Profile PERF-001 and improve throughput while preserving candidate enumeration, objective, feature semantics, and GP operators.
4. Replace or formally validate the experimental Hold audit protocol against the complete V3 invariants before broader production use.
5. Establish supported backend routing for feature sets beyond F4 without changing their semantics.
6. Continue scientific validation on declared training data and keep Test25 sealed from implementation tuning.
