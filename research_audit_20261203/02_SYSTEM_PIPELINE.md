> Scope updated 2026-12-03: Instance9 ablation now uses A1/A2/C1/C2 (2x2). Two auxiliary node-cap configurations were run in the original design and removed from the main study at the user's request. Historical raw evidence and pinned verification code remain immutable. Current results: D:/LA/ablation_instance9_matrix_parallel/ABLATION_REPORT.md.

# Pipeline GP–DPDP thực tế

Luồng dưới đây ứng với ablation Instance 9 dùng snapshot `ablation_instance9_e1/e0_isolated/NEW/`. Số dòng ghi theo snapshot đó trừ khi có tiền tố khác.

```mermaid
flowchart TD
    data["Orders, fleet, factory và OD CSV"] --> split["Temporal manifest, Train và Test"]
    split --> tr["Trainer: G0 có seed, RNG và limits"]
    tr --> lookup{"Cây có receipt Train hợp lệ trong cache?"}
    lookup -->|Có| results["Kết quả member theo thứ tự"]
    lookup -->|Chưa| worker["Evaluator subprocess: đọc Train, nạp một AST"]
    subgraph sim["Một rollout simulator"]
        worker --> build["Khởi tạo fleet, dock, provider và updater"]
        build --> epoch["Release event và epoch 600 giây"]
        epoch --> gp["Snapshot, sắp nhóm EDD và liệt kê insertion"]
        gp --> check["Feasibility rồi forecast, 5 terminal, TreeRanker"]
        check --> choose["Argmin theo score, xe, p, d"]
        choose -->|Còn nhóm trong epoch| gp
        choose --> guard["Guard và publication sau hết nhóm"]
        guard --> travel["Di chuyển, chờ dock, dỡ và nạp"]
        travel -->|Còn sự kiện| epoch
        travel -->|Kết thúc và giao đủ| score["Log score, independent audit, J"]
    end
    score --> results
    results --> cycle{"Còn member hoặc generation?"}
    cycle -->|Còn member| lookup
    cycle -->|Còn generation| breed["Elite, tournament, crossover, mutation, checkpoint RNG"]
    breed --> lookup
    cycle -->|Đến G9| pick["Khóa Best Train; r06 chọn từ shortlist Validation"]
    split --> test["Test partition riêng, evaluator và simulator"]
    pick --> test
    test --> done["Test receipt đúng cây đã khóa"]
```

Sơ đồ gộp các event travel/service xen kẽ theo SimPy. `periodic_updater` dừng theo lifecycle đơn, trong khi vòng runner tiếp tục tới khi hết event. `step_simulation_event:255–266` kiểm wall và horizon; horizon run chính 604.800 giây mô phỏng, wall rollout 3.600 giây, guard runner 3.660 và decision supervisor 600 theo config.
