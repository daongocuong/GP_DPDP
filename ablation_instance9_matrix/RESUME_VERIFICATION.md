# Resume verification

PASS cho pause/resume bình thường có giới hạn; không đồng nghĩapilot fitnessPASS.

- Process1 cursor0→5; process2 cursor5→10; requests0..9 xuất hiện đúngmộtlần trongTRAIN_MEMBER trace.
- Prefix5 member rows sauprocess1 giữnguyênbytegiátrị sauprocess2; khôngrecompute/overwrite5INVALID.
- Ordered100population vàgp_random_state giốngtrước/giữa/sau; generation0 khôngbreed.
- Cache10keys đúngfitness_by_tree_hash; cacheprotocol/evaluationfingerprint đúng; checkpointcacheSHA vàtraceSHA khớpfile.
- CheckpointphaseTRAIN,next_member10; khôngGP_TEST,khôngTestoutputs; khôngcampaign/perrunlockđanggiữ saupause.
- Metadatafixtures5casePASS; realcrash/in-flightrecoverychưađượcchứngminh.

OverallA1pilotFAIL vì5startupfailures. Khôngđánhđồng việcgiữđúngcácfitnessnullvớiphụchồiđúngmộtthínghiệmTraininghợplệ. Xem ABLATION_PILOT_REPORT.md vàpilot_A1/RECOVERY_FIXTURE_RESULTS.json.
