# Ablation cleanup ? 2026-12-03

Official matrix: A1 Train55/depth5/theoretical63/Test72.72; A2 Train75/depth5/theoretical63/Test7049.96444444; C1 Train55/depth8/theoretical511/Test4057.89777778; C2 Train75/depth8/theoretical511/Test14151.75777778 (HISTORICAL_REUSE).

Deleted 161 verified exclusive targets, 11985 files, 10405420033 logical bytes. Exact paths, ownership and sizes were inventoried BEFORE deletion in DELETE_TARGETS.csv, DELETE_ADDITIONAL.csv, DELETE_NODE_CONTROL.csv. Six run directories, private specs, logs, AST copies and dedicated node-control figures were removed.

Free bytes before: 91135016960; after: 91629965312; net free-space change: 494948352. Net volume free space also reflects concurrent unrelated disk activity and generated figures/dependencies; it is not a precise physical allocation recovery metric.

Updated 90 shared derived files. Recreated 78 mixed image files, plus36 new PNG/SVG/PDF figures (four trees and eight comparison views); three broader PDF reports were recompiled. Figure details: FIGURE_REFRESH_LOG.json. Source list: TEX_REFRESH_LOG.json. Some old plot filenames remain for links but now show explicitly labeled four-run views; they are not the original six-run figures.

Retained full-file SHA256 check: 28583 files, 13976370300 bytes, zero changes across A1/A2/C1/r05/r06. NEW A1/A2/C1 protocol verify PASS after restoring immutable specification execution_order metadata; historical specs still mention the original order for checksum/provenance only. Active reduced_workflow.py ignores this field. Pinned base_driver.py and parallel_driver.py were not edited.

Active scripts use reduced_workflow.py and reduced_results.py; no Training/Validation/Test/rollout was started. Official CSVs contain only A1/A2/C1/C2. Three new runs mean3000 requests, plus1000 historical C2 requests. Old offline six-run generators were retired.

Kept because shared or historical: AST.sqlite, raw evidence/manifest receipts, pinned source files and historical audit/check receipts listed in SHARED_UPDATE_LOG.json. These can retain original group labels and references as provenance, not current workflow links. No shared C1/C2 tree was deleted.

Remaining review limits: older mixed LaTeX methodology macros, embedded Python report templates and auxiliary indexes may still contain historical group labels or aggregate counts; these are not fully certified as four-run recomputations. The official report and figures are ablation_instance9_matrix_parallel/ABLATION_REPORT.md and figures_2x2. This cleanup does not claim every archival reference has been eradicated.
