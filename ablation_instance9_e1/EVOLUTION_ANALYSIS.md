# Evolution analysis

Spearman=0.9904037747801953; Kendall tau-b=0.9406805848004622; Top overlap={5: 4, 10: 8, 20: 19} (ties broken by member ID for this overlap). Fitness ranks use average ties.

r06: G0 best 80939.26222222223; G9 best 42994.74888888889; improvement 46.8802%.

r05: G0 best 451684.87333333335; G9 best 340793.5711111111; improvement 24.5506%.

Fitness/selection diverge already at G0 because workloads differ; inspect POPULATION_DIVERGENCE for first genotype divergence. Best Train fitness improves within each observed run; this proves improvement on its own fixed training workload, not generalization or statistical superiority. Mean/std are population statistics over member occurrences, computed in float; original J strings preserved in paired/candidate CSV. Token columns count AST node occurrences, separately population-weighted and distinct-tree weighted. Invalid ratio is per member request, not independently executed rollout count (cache reuse exists).

Parent hashes and tournament samples exist in official_training/breeding_g*_to_g*.json, but exact parent member identity is ambiguous when hashes repeat; no unobserved parentage or RNG history inferred here. Source/evaluator and tree-limit confounders remain as documented in SOURCE_DIFF_AUDIT.md.

E6 lists Top5 G0/G9 (rank1 is Best) and Best across all generations. Existing summary J is extracted evidence only, not certified reuse: verify fingerprint/data/source before use. Pending Validation for r05 has no historical Validation partition and needs an explicitly fixed dataset. No simulator or training was run.

Generalization evidence is insufficient: one seed, different Train sizes/evaluator versions/limits and only selected Test results; missing G0-vs-evolved paired held-out comparisons prevent attributing held-out gains to evolution.

Figures: [depth.png](evolution_figures/depth.png), [diversity.png](evolution_figures/diversity.png), [fitness.png](evolution_figures/fitness.png), [g0_rank_scatter.png](evolution_figures/g0_rank_scatter.png), [nodes.png](evolution_figures/nodes.png), [relative_improvement.png](evolution_figures/relative_improvement.png)