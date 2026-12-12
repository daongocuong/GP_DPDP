# Lệnh tái lập E0

Working directory: `D:\LA\ablation_instance9_e1`. Chưa chạy lệnh simulation bên dưới. Chỉ dùng sau khi người dùng xác nhận máy đã idle và cho phép thực hiện. Ghi nội dung xác nhận thực tế thay chuỗi minh họa; flags không thay thế xác nhận người dùng.

Prepare-only đã thực hiện (standard library; không import project):

```powershell
python D:\LA\ablation_instance9_e1\e0_prepare.py
```

Script giữ nguyên file stage đã có; nếu hash lệch sẽ dừng. Muốn chiến dịch khác phải dùng thư mục nghiên cứu mới, không sửa run nguồn. Preflight đọc `SOURCE_VERSION_MANIFEST.csv`, copy byte đã khôi phục, dataset/xe/common network, model và runtime nhỏ; không copy rollout folder.

Sau xác nhận, chạy lần lượt pilot cùng cây r06:

```powershell
python .\e0_run.py --case E0.1 --pilot-epochs 3 --execute --training-idle-confirmed --confirmation-note "XAC_NHAN_THUC_TE_CUA_NGUOI_DUNG"
python .\e0_run.py --case E0.2 --pilot-epochs 3 --execute --training-idle-confirmed --confirmation-note "XAC_NHAN_THUC_TE_CUA_NGUOI_DUNG"
python .\e0_compare.py --old .\e0_isolated\runs\E0.1_pilot.jsonl --new .\e0_isolated\runs\E0.2_pilot.jsonl --old-result .\e0_isolated\runs\E0.1_pilot\result.json --new-result .\e0_isolated\runs\E0.2_pilot\result.json --output .\e0_isolated\compare_r06_pilot
```

Pilot3 epoch có thể chưa gặp đơn vì đơn Test release muộn: kiểm telemetry có candidate/scoring thực tế trước mở rộng; nếu chưa có workload, chọn pilot dài hơn trong **campaign mới** và báo lại scope. Không gọi một pilot rỗng là bằng chứng thuật toán. Script chỉ gate có event; người phân tích phải kiểm độ phủ candidate/feature/protected division.

Nếu pilot có bất kỳ divergence, dừng và đọc comparison.json. Nếu pilot cùng cây/data/source không có divergence và có đủ candidate thực tế, full Test25:

```powershell
python .\e0_run.py --case E0.1 --full --pilot-comparison .\e0_isolated\compare_r06_pilot\comparison.json --execute --training-idle-confirmed --confirmation-note "XAC_NHAN_THUC_TE_CUA_NGUOI_DUNG"
python .\e0_run.py --case E0.2 --full --pilot-comparison .\e0_isolated\compare_r06_pilot\comparison.json --execute --training-idle-confirmed --confirmation-note "XAC_NHAN_THUC_TE_CUA_NGUOI_DUNG"
python .\e0_compare.py --old .\e0_isolated\runs\E0.1_full.jsonl --new .\e0_isolated\runs\E0.2_full.jsonl --old-result .\e0_isolated\runs\E0.1_full\result.json --new-result .\e0_isolated\runs\E0.2_full\result.json --output .\e0_isolated\compare_r06_full
```

E0.3 native không chạy do OLD không nhận cây r05 depth7 và serialized limits8/None. E0.4 NEW có thể chạy sau xác nhận, nhưng không tạo được cặp native equivalence với E0.3; không dùng riêng J của nó kết luận PASS.

Panel cùng evaluator OLD/NEW, Train55/Train75/Test25, ví dụ sau xác nhận:

```powershell
python .\e0_run.py --representative simple_g0 --side OLD --partition train55 --pilot-epochs 3 --execute --training-idle-confirmed --confirmation-note "XAC_NHAN_THUC_TE_CUA_NGUOI_DUNG"
python .\e0_run.py --representative simple_g0 --side NEW --partition train55 --pilot-epochs 3 --execute --training-idle-confirmed --confirmation-note "XAC_NHAN_THUC_TE_CUA_NGUOI_DUNG"
python .\e0_compare.py --old .\e0_isolated\runs\simple_g0_OLD_train55_pilot.jsonl --new .\e0_isolated\runs\simple_g0_NEW_train55_pilot.jsonl --old-result .\e0_isolated\runs\simple_g0_OLD_train55_pilot\result.json --new-result .\e0_isolated\runs\simple_g0_NEW_train55_pilot\result.json --output .\e0_isolated\compare_simple_train55_pilot
```

Các label khác xem `preflight.json` → panel; thay partition khi cần. Các mục có thể trùng tree hash, nên chọn tập distinct tree khi lập campaign thực tế. Không chạy cả panel tự động. Output đã tồn tại được bảo vệ bằng chế độ tạo mới. Telemetry limit mặc định50 MB; nếu thiếu evidence do limit/timeout, kết luận INCONCLUSIVE, không xóa file cũ để chạy lại.

Không sửa observer để làm hai output khớp. Observer chưa được thực thi trong audit này; cần pilot xác minh coverage và overhead trước khi dùng full run. Khi comparator báo BEHAVIOR_DIFFERENCE, nó chỉ định raw first event; tên function theo kind: input_state→Snapshot.observe, feasibility→Snapshot.check/candidates, forecast→predict_fixed_routes, metrics→Snapshot.metrics, gp_score→TreeRanker.__call__, route_updated→InsertionPolicy.decide. Root cause phải được kiểm tra thêm bằng fixture tối thiểu trước ablation.
