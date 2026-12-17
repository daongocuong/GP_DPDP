# K?t qu? E1 ?? ho?n t?t

?? ch?y 45 Validation m?i b?ng OLD, tu?n t? 1 worker; c? 45 ho?n th?nh, independent feasibility audit PASS v? scorer h?p l?. T?i s? d?ng 5 Validation c? sau ki?m provenance. Kh?ng s?a r06/r05. ?? kh?a selection tr??c Test; c? n?m ph??ng ph?p ch?n c?ng c?y rank1 xu?t hi?n ??u ? G8/M5, depth5/node23, Validation J14190.6155556 v? Test J72.72. Kh?ng c?n Test m?i.

M? r?ng Top5 l?n10/20/50 kh?ng ??i winner ho?c c?i thi?n Validation/Test. Spearman Train rank?Validation rank tr?n Top50 ?? s?ng l?c l? -0.04120407; kh?ng suy r?ng sang815 c?y. J l?n ch? y?u do penalty tardiness. Kh?ng th?y d?u hi?u overfitting t? vi?c ??i winner trong E1 n?y; d? li?u kh?ng ch?ng minh kh?ng c? overfitting n?i chung. Test25 ch? exploratory.

T?ng elapsed c?a45 rollout m?i c?ng replay ??c l?p: 68.528s. Resource CSV ghi wall/cache v? snapshot RAM/CPU/disk chung v?i timestamp r?; kh?ng c? ?o peak RAM. Chi ti?t ??y ?? v? bi?u ?? b?n d??i. D?ng sau E1, kh?ng ch?y E6 ho?c nghi?n c?u kh?c.

# E1 — completed exploratory experiment

Status: COMPLETED. OLD evaluator reconstructed by exact r06 source hashes; no NEW fitness mixed. 45 new Validation rollouts, 0 new Test rollouts, 1 worker sequential. No Training/Ablation/RS/Final Evaluation. Historical r06/r05 artifacts untouched. Existing5 Validation reused after source/dataset/seed/protocol provenance checks; selected historical Test reused. Full normal evidence retained, no candidate telemetry or unverified retention.

| Experiment | Train rank | First generation | Train J | Validation J | Test J | Depth | Nodes |
|---|---|---|---|---|---|---|---|
| E1.1 | 1 | 8 | 42994.74888888888888888888889 | 14190.61555555555555555555556 | 72.72 | 5 | 23 |
| E1.2 | 1 | 8 | 42994.74888888888888888888889 | 14190.61555555555555555555556 | 72.72 | 5 | 23 |
| E1.3 | 1 | 8 | 42994.74888888888888888888889 | 14190.61555555555555555555556 | 72.72 | 5 | 23 |
| E1.4 | 1 | 8 | 42994.74888888888888888888889 | 14190.61555555555555555555556 | 72.72 | 5 | 23 |
| E1.5 | 1 | 8 | 42994.74888888888888888888889 | 14190.61555555555555555555556 | 72.72 | 5 | 23 |

Full hashes, expressions, components, first provenance generation/member and runtime are in E1_SELECTION_RESULTS.csv. Distance/tardiness columns without test_ prefix refer to Validation; test_ columns refer to Test. Validation selection list was locked in e1_execution/selection_locked.json before any new Test. Ranking uses original unique G0-G9 Train ordering; Validation ties use Decimal Valid J, Decimal Train J, nodes, canonical AST.

All five methods selected the same tree: True. Minimum Validation J across nested TopK: ['14190.61555555555555555555556', '14190.61555555555555555555556', '14190.61555555555555555555556', '14190.61555555555555555555556']. Test J: ['72.72', '72.72', '72.72', '72.72']. No change in selected rule or Test improvement was observed from expanding K in this run. This does not imply Validation is useless generally. No selection-overfitting signal from a changing winner is observable here; one instance/seed and repeatedly observed Test25 cannot establish absence of overfitting.

Spearman correlation Train rank versus Validation rank = -0.04120407; ties use average rank. This is a Train-screened sample of50 trees, not the whole815; restriction of range and many Validation ties limit interpretation. Total tardiness penalty across50 Validation scores=47782847.22222222222222222224; total distance component=2980.86. Large J is dominated by tardiness, not distance; components per tree retained.

Measured new rollout plus replay wall total=68.528s. Resource snapshot during execution is e1_execution/resource_snapshot.json; E1_RESOURCE_STATISTICS.csv records per-rollout elapsed wall and cache status. RAM peak/CPU time were not instrumented; do not present a point snapshot as peak. Pilot ranks6-10 and all subsequent runs passed full completion, independent score and feasibility replay; no technical failure triggered a rerun. Normal manifests record data/source/tree hashes and interpreter. No numerical J was used to decide continuation.

![Train vs Validation rank](E1_train_valid_rank.png)
![Selected Validation and Test scores](E1_selected_scores.png)

Test25 is exploratory only. These results do not establish final generalization. Stop after E1; no E6 or other study executed.
