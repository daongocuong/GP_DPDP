# Preflight — trạng thái thực tế

## Đã PASS offline

- Exact NEW source map vàruntime manifest, executable/version/package/hash driver/helper.
- Dữ liệu/fleet/network, Train75=Train55+Validation20 chronological,Test25 byte-identical.
- Prepare sáu run G0-only,verify từ process mới; RNG/g0ordered100 khớp.
- Configlimits tới initialization,breed,save/load,selection,checkpoint; full511nodes chỉC,depth+1reject.
- Pure breed trace/control equality600offspring; C2history900offspring/finalRNG khớp.
- Sáu Train fingerprints riêng;run-local emptycache khóa protocol;full retention không delete/zip.
- C2reuse775summaries vàselectedTest provenance.

Evidence machine-readable: DRIVER_CHECK_RESULTS.json vàruns/<ID>/protocol.json. Chưa chạy Training/simulation.

## Trước full Training (nhiệm vụ sau, cần được cho phép)

1. Dùng resume_ablation.ps1 kiểmprocess/resources vàcampaignlock,worker1;hash/spec phải verify lại. Config vàsource đã khóa: đổi làcampaign mới,không reseal checkpoint để lách drift.
2. Pilot `-MaxTrainMembers 5` trong chínhrun,giữpop100/G0–G9;đây làpause,cầnresume chứkhông giảm thiết kế.
3. Kiểm valid/provenance,normal independent score/feasibility receipts,diskbytes/RAM/runtime;không dựaJ tốt/xấu đểmởrộng.
4. Resume saupause,đối chiếucursor/RNG/cache/trace. Thử real crash/in-flight recovery trongnamespacefixture riêng trước production dài;chưađượcchứngnhậnchỉbằngG0checkpoint.
5. Không nângworker trongversion này. Nếu cầnparallel,tạo driver/version cùng protocol mới vàkiểmcompletion-order/retry ownership riêng.

Bộ thửoffline không gọi `t.run_main`,supervisor hoặcSimPy. Chưa córuntime/diskpilot mới. C2reuse không dùngtiming16worker đểdự báo1worker. Không dùngprepare_ablation.py cũ đểghi đè specs mới;scriptđó làartifact thiết kế cũ,khôngentrypoint thực thi của adapter.
