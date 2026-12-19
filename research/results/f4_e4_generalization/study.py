"""Replay frozen F4 r04 champions under original E0 and pinned E4 selection."""
import argparse
import csv
import hashlib
import json
import os
import statistics
import subprocess
import sys
import tempfile
import time
import uuid
from concurrent.futures import ThreadPoolExecutor, as_completed
from decimal import Decimal as D
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PINNED = ROOT / "pinned_e4"
TRAIN = Path(os.environ.get("F4_E4_TRAINING_ROOT", r"D:\LA\experiments\training"))
RESEARCH = Path(os.environ.get("F4_E4_RESEARCH_ROOT", r"D:\LA\GP_DPDP\research\results"))
CAMPAIGN = TRAIN / "F4-DepthMatchedCross-MixedMut-D2-4_I1-I16_M10_r04"
ADAPTIVE = RESEARCH / "f4_adaptive_multi_scenario"
R13 = RESEARCH / "f4_routing_feature_ablation" / "runs" / "R13"
BASE_COMMIT = "a4262f0af08ebc4945810632de512e63d9453b67"
INSTANCES = (1, 4, 5, 6, 7)
SEEDS = tuple(range(42, 47))
VARIANTS = ("E0", "E4")
AGGREGATE_NAMES = (
    "rollouts.csv", "paired_results.csv", "order_results.csv", "new_late_orders.csv",
    "summary.csv", "decision_trace.jsonl", "audit_summary.json", "REPORT.md"
)


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def write_json_once(path, data):
    path = Path(path)
    payload = json.dumps(data, indent=2, sort_keys=True)
    if path.exists():
        if path.read_text(encoding="utf-8-sig") != payload:
            raise FileExistsError(f"Refusing to replace existing metadata: {path}")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + ".tmp-" + uuid.uuid4().hex)
    temp.write_text(payload, encoding="utf-8")
    os.replace(temp, path)


def write_csv(path, rows):
    if not rows:
        raise ValueError(f"No rows for {path}")
    with Path(path).open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def csv_rows(path):
    with Path(path).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def case_id(instance, seed):
    return f"F4_DMC_MIXW_D24_I{instance:02d}_seed{seed}_M10"


def pinned_code_manifest():
    manifest = read_json(PINNED / "PINNED_E4.json")
    if manifest.get("base_commit") != BASE_COMMIT:
        raise ValueError("Pinned E4 commit marker mismatch")
    for relative, expected in manifest["files"].items():
        path = PINNED / relative
        if not path.is_file() or digest(path) != expected:
            raise ValueError(f"Pinned E4 source hash mismatch: {relative}")
    return manifest


def preflight():
    pinned = pinned_code_manifest()
    source = Path(r"D:\LA\reports\benchmarks\new10_windows_release\work\source")
    data = Path(r"D:\LA\datasets\huawei-xingtian\benchmark")
    score = ADAPTIVE / "score_test25.py"
    support = ADAPTIVE / "support.py"
    for path in (source, data, score, support):
        if not path.exists():
            raise FileNotFoundError(f"Required evaluator input is missing: {path}")
    records = []
    payloads = {}
    for instance in INSTANCES:
        for seed in SEEDS:
            case = case_id(instance, seed)
            run_dir = CAMPAIGN / case
            if not run_dir.is_dir():
                raise FileNotFoundError(run_dir)
            complete = read_json(run_dir / "complete.json")
            cfg = read_json(run_dir / "run_config.json")
            winner_doc = read_json(run_dir / "winner_asts.json")
            audit = read_json(run_dir / "audit_summary.json")
            winner = winner_doc["winner"]
            checks = {
                "complete": complete.get("status") == "PASS" and complete.get("audit") == "PASS",
                "run_id": cfg.get("run_id") == case,
                "instance": int(cfg["instance"]) == instance,
                "seed": int(cfg["gp_seed"]) == seed,
                "simulator_seed": int(cfg["simulator_seed"]) == 0,
                "feature_set": cfg["feature_set"] == "F4",
                "train_fraction": float(cfg["train_fraction"]) == 0.75,
                "mutation": float(cfg["mutation"]) == 0.1,
                "mutation_operator": cfg["mutation_operator"] == "mixed",
                "crossover_operator": cfg["crossover_operator"] == "depth_matched_subtree",
                "crossover_probability": float(cfg["crossover_probability"]) == 0.8,
                "initial_depth": cfg["initial_target_depths"] == [2, 3, 4],
                "winner_audit": winner.get("audit") == "PASS",
                "audit_summary": audit.get("status") == "PASS",
            }
            if not all(checks.values()):
                raise ValueError(f"Champion preflight failed for {case}: {checks}")
            hashes = {"hash_s": winner["hash_s"], "hash_r": winner["hash_r"]}
            if len(hashes["hash_s"]) != 64 or len(hashes["hash_r"]) != 64:
                raise ValueError(f"Malformed champion hash for {case}")
            payload_hash = cfg["test_payload_sha256"]
            if payload_hash in (None, ""):
                raise ValueError(f"Missing locked Test25 payload hash for {case}")
            if instance in payloads and payloads[instance] != payload_hash:
                raise ValueError(f"Test25 payload differs across seeds for I{instance:02d}")
            payloads[instance] = payload_hash
            reference_path = R13 / case / "test25.json"
            reference = None
            if reference_path.is_file():
                reference_doc = read_json(reference_path)
                reference_match = (reference_doc.get("hash_s") == hashes["hash_s"]
                    and reference_doc.get("hash_r") == hashes["hash_r"]
                    and reference_doc.get("orders_sha256") == payload_hash)
                if reference_match:
                    reference = dict(path=str(reference_path), file_sha256=digest(reference_path),
                        J=reference_doc.get("J"), delay_seconds=reference_doc.get("delay_seconds"),
                        late_original_orders=reference_doc.get("late_original_orders"),
                        distance_km=reference_doc.get("distance_km"),
                        initial_locations_sha256=reference_doc.get("initial_locations_sha256"))
            records.append(dict(instance=instance, seed=seed, case=case,
                run_path=str(run_dir), test_payload_sha256=payload_hash,
                r13_e0_reference=reference, train_repo_revision=cfg.get("repo_revision"), **hashes))
    if len(records) != 25:
        raise ValueError(f"Expected 25 trained champions, found {len(records)}")
    return dict(status="PASS", base_commit=BASE_COMMIT, campaign=str(CAMPAIGN),
        instances=list(INSTANCES), gp_seeds=list(SEEDS), simulator_seed=0,
        requested_workers=12, champions=len(records), expected_rollouts=len(records)*2,
        test_payload_sha256_by_instance={str(k): v for k, v in sorted(payloads.items())},
        pinned_e4_files=pinned["files"], champions_manifest=records,
        evaluator_source=str(source), dataset=str(data), score_test25=str(score),
        test25_payloads_will_be_rebuilt_from_the_locked_train_run=True)


def task_path(variant, case):
    return ROOT / "runs" / variant / f"{case}.json"


def validate_trace(task, payload):
    trace = payload["trace"]
    result = trace["result"]
    if result.get("audit") != "PASS":
        raise ValueError((task["variant"], task["case"], "scorer audit is not PASS"))
    for field, expected in (("hash_s", task["hash_s"]), ("hash_r", task["hash_r"])):
        if result.get(field) != expected:
            raise ValueError((task["variant"], task["case"], field, result.get(field), expected))
    if int(result["instance"]) != task["instance"] or int(result["gp_seed"]) != task["seed"]:
        raise ValueError((task["case"], "instance/seed mismatch"))
    if int(result["simulator_seed"]) != 0:
        raise ValueError((task["case"], "simulator seed changed"))
    if result.get("feature_set") != "F4":
        raise ValueError((task["case"], "feature set changed"))
    if result.get("orders_sha256") != task["test_payload_sha256"]:
        raise ValueError((task["case"], "Test25 hash mismatch", result.get("orders_sha256"), task["test_payload_sha256"]))
    if task["variant"] == "E4":
        parity = trace.get("parity", {})
        if int(parity.get("s_candidates_checked", 0)) < 1 or int(parity.get("s_groups_checked", 0)) < 1:
            raise ValueError((task["case"], "missing E4 native/Python parity evidence"))

    items = trace["items"]
    delivery = trace["delivery"]
    deadlines = {str(k): D(str(v)) for k, v in trace["deadlines"].items()}
    if set(items) != set(delivery):
        raise ValueError((task["case"], "physical delivery set mismatch"))
    assignment = {}
    for event in trace["decisions"]:
        for group in event["chosen"]:
            for item in group["items"]:
                if item in assignment:
                    raise ValueError((task["case"], "duplicate assigned item", item))
                assignment[item] = dict(vehicle=str(group["vehicle"]), insertion_time=D(str(event["time"])))
    if set(assignment) != set(items):
        raise ValueError((task["case"], "decision/item coverage mismatch"))
    per_order = {}
    for item, spec in items.items():
        vehicle, arrival = delivery[item]
        if str(vehicle) != assignment[item]["vehicle"]:
            raise ValueError((task["case"], "delivery vehicle mismatch", item))
        order = str(spec["order"])
        if order not in deadlines:
            raise ValueError((task["case"], "deadline missing", order))
        row = per_order.setdefault(order, {"arrivals": [], "vehicles": set(), "items": []})
        row["arrivals"].append(D(str(arrival)))
        row["vehicles"].add(str(vehicle))
        row["items"].append(item)
    order_rows = []
    for order, row in sorted(per_order.items()):
        arrival = max(row["arrivals"])
        deadline = deadlines[order]
        delay = max(D(0), arrival - deadline)
        order_rows.append(dict(instance=task["instance"], seed=task["seed"], method=task["variant"],
            case=task["case"], order_id=order, deadline_s=str(deadline), arrival_s=str(arrival),
            delay_s=str(delay), late=int(delay > 0), vehicles="|".join(sorted(row["vehicles"])),
            item_count=len(row["items"])))
    late = sum(int(r["late"]) for r in order_rows)
    delay_seconds = sum((D(r["delay_s"]) for r in order_rows), D(0))
    if late != int(result["late_original_orders"]):
        raise ValueError((task["case"], "late-order count mismatch", late, result["late_original_orders"]))
    if delay_seconds != D(str(result["delay_seconds"])):
        raise ValueError((task["case"], "total delay mismatch", str(delay_seconds), result["delay_seconds"]))
    if len(per_order) != int(result["test_orders"]):
        raise ValueError((task["case"], "original-order count mismatch"))
    if len(items) != int(result["physical_deliveries"]):
        raise ValueError((task["case"], "delivery count mismatch"))
    j = D(str(result["J"]))
    score_parts = D(str(result["distance_score"])) + D(str(result["delay_score"]))
    if abs(j-score_parts) > D("1e-9"):
        raise ValueError((task["case"], "J score components mismatch"))
    km_formula = D(str(result["distance_km"])) / D(5) + D(str(result["delay_seconds"])) * D(10000) / D(3600)
    if abs(j-km_formula) > D("1e-8"):
        raise ValueError((task["case"], "official J formula mismatch"))
    return order_rows


def make_task(record, variant):
    return dict(instance=int(record["instance"]), seed=int(record["seed"]), case=record["case"],
        variant=variant, hash_s=record["hash_s"], hash_r=record["hash_r"],
        test_payload_sha256=record["test_payload_sha256"])


def save_error(task, message, stdout="", stderr=""):
    folder = ROOT / "errors"
    folder.mkdir(parents=True, exist_ok=True)
    name = f"{task['variant']}_{task['case']}_{time.strftime('%Y%m%dT%H%M%S')}_{uuid.uuid4().hex[:8]}.json"
    (folder / name).write_text(json.dumps(dict(task=task, error=message, stdout=stdout[-12000:],
        stderr=stderr[-12000:]), indent=2), encoding="utf-8")
    return folder / name


def run_one(task, resume):
    output = task_path(task["variant"], task["case"])
    if output.exists():
        if not resume:
            raise FileExistsError(f"Existing rollout; pass --resume to validate and reuse it: {output}")
        payload = read_json(output)
        if payload.get("task") != task:
            raise ValueError(f"Existing rollout metadata differs; will not overwrite: {output}")
        orders = validate_trace(task, payload)
        return payload, orders, "SKIP_VALID"
    env = os.environ.copy()
    env["F4_E4_TRAINING_ROOT"] = str(TRAIN)
    env["GP_DPDP_RESEARCH_ROOT"] = str(RESEARCH)
    adaptive_path = str(ADAPTIVE)
    env["PYTHONPATH"] = adaptive_path + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    replay = PINNED / "replay.py"
    command = [sys.executable, "-B", str(replay), "r04", task["case"], task["variant"]]
    started = time.perf_counter()
    process = subprocess.run(command, cwd=str(ROOT), env=env, capture_output=True, text=True, encoding="utf-8")
    wall = time.perf_counter() - started
    if process.returncode != 0:
        path = save_error(task, f"Replay exited {process.returncode}", process.stdout, process.stderr)
        raise RuntimeError(f"Replay failed ({path})")
    try:
        trace = json.loads(process.stdout)
    except Exception as exc:
        path = save_error(task, f"Replay stdout was not JSON: {exc}", process.stdout, process.stderr)
        raise RuntimeError(f"Invalid replay output ({path})") from exc
    payload = dict(task=task, trace=trace, subprocess_wall_seconds=wall)
    order_rows = validate_trace(task, payload)
    output.parent.mkdir(parents=True, exist_ok=True)
    temp = output.with_name(output.name + ".tmp-" + uuid.uuid4().hex)
    temp.write_text(json.dumps(payload, separators=(",", ":")), encoding="utf-8")
    if output.exists():
        temp.unlink(missing_ok=True)
        raise FileExistsError(f"Rollout appeared during run; preserving it: {output}")
    os.replace(temp, output)
    return payload, order_rows, "PASS"


def load_and_validate(record, variant):
    task = make_task(record, variant)
    path = task_path(variant, task["case"])
    if not path.exists():
        raise FileNotFoundError(path)
    payload = read_json(path)
    if payload.get("task") != task:
        raise ValueError(f"Saved result metadata mismatch: {path}")
    order_rows = validate_trace(task, payload)
    return payload, order_rows


def metric_row(task, payload):
    r = payload["trace"]["result"]
    return dict(instance=task["instance"], seed=task["seed"], method=task["variant"],
        run_id=task["case"], J=str(r["J"]), late_orders=int(r["late_original_orders"]),
        total_delay_s=str(r["delay_seconds"]), distance_km=str(r["distance_km"]),
        zero_delay=int(D(str(r["delay_seconds"])) == 0), scorer_runtime_s=str(r["elapsed_seconds"]),
        subprocess_wall_s=str(payload["subprocess_wall_seconds"]), simulator_seed=int(r["simulator_seed"]),
        hash_s=r["hash_s"], hash_r=r["hash_r"], orders_sha256=r["orders_sha256"],
        initial_locations_sha256=r["initial_locations_sha256"], audit=r["audit"],
        parity_candidates=int(payload["trace"].get("parity", {}).get("s_candidates_checked", 0)),
        parity_groups=int(payload["trace"].get("parity", {}).get("s_groups_checked", 0)))


def aggregate(records, all_payloads):
    rollout_rows = []
    per_run_orders = {}
    traces = []
    for record in records:
        for variant in VARIANTS:
            payload, orders = all_payloads[(record["case"], variant)]
            task = make_task(record, variant)
            rollout_rows.append(metric_row(task, payload))
            per_run_orders[(record["case"], variant)] = orders
            traces.append(dict(task=task, trace=payload["trace"]))
    rollout_rows.sort(key=lambda r: (r["instance"], r["seed"], r["method"]))
    by_method = {(r["instance"], r["seed"], r["method"]): r for r in rollout_rows}
    order_rows = []
    paired_rows = []
    new_late = []
    for record in records:
        case = record["case"]
        e0 = by_method[(record["instance"], record["seed"], "E0")]
        e4 = by_method[(record["instance"], record["seed"], "E4")]
        for field in ("hash_s", "hash_r", "orders_sha256", "initial_locations_sha256", "simulator_seed"):
            if e0[field] != e4[field]:
                raise ValueError((case, "E0/E4 inputs differ", field, e0[field], e4[field]))
        o0 = {r["order_id"]: r for r in per_run_orders[(case, "E0")]}
        o4 = {r["order_id"]: r for r in per_run_orders[(case, "E4")]}
        if set(o0) != set(o4):
            raise ValueError((case, "original-order set differs"))
        newly_late = resolved = 0
        for order in sorted(o0):
            d0, d4 = D(o0[order]["delay_s"]), D(o4[order]["delay_s"])
            status = "new_late" if d0 == 0 and d4 > 0 else "resolved" if d0 > 0 and d4 == 0 else "persistent" if d0 > 0 else "on_time_both"
            newly_late += status == "new_late"
            resolved += status == "resolved"
            row = dict(instance=record["instance"], seed=record["seed"], case=case, order_id=order,
                deadline_s=o4[order]["deadline_s"], e0_arrival_s=o0[order]["arrival_s"],
                e4_arrival_s=o4[order]["arrival_s"], e0_delay_s=str(d0), e4_delay_s=str(d4),
                delta_delay_s=str(d4-d0), status=status, e0_vehicles=o0[order]["vehicles"],
                e4_vehicles=o4[order]["vehicles"])
            order_rows.append(row)
            if status == "new_late":
                new_late.append(row)
        paired_rows.append(dict(instance=record["instance"], seed=record["seed"], run_id=case,
            E0_J=e0["J"], E4_J=e4["J"], delta_J=str(D(e4["J"])-D(e0["J"])),
            E0_late_orders=e0["late_orders"], E4_late_orders=e4["late_orders"],
            E0_delay_s=e0["total_delay_s"], E4_delay_s=e4["total_delay_s"],
            E0_distance_km=e0["distance_km"], E4_distance_km=e4["distance_km"],
            E0_zero_delay=e0["zero_delay"], E4_zero_delay=e4["zero_delay"],
            new_late_orders=newly_late, resolved_orders=resolved,
            E0_runtime_s=e0["scorer_runtime_s"], E4_runtime_s=e4["scorer_runtime_s"],
            hash_s=e0["hash_s"], hash_r=e0["hash_r"],
            orders_sha256=e0["orders_sha256"], initial_locations_sha256=e0["initial_locations_sha256"]))
    summary = []
    groups = [("all", rollout_rows)] + [(f"I{inst:02d}", [r for r in rollout_rows if int(r["instance"]) == inst]) for inst in INSTANCES]
    for group, rows in groups:
        for variant in VARIANTS:
            selected = [r for r in rows if r["method"] == variant]
            js = [D(r["J"]) for r in selected]
            runtimes = [float(r["scorer_runtime_s"]) for r in selected]
            summary.append(dict(group=group, method=variant, n=len(selected),
                mean_J=str(statistics.mean(js)), median_J=str(statistics.median(js)),
                std_J=str(statistics.stdev(float(x) for x in js)) if len(js) > 1 else "0",
                worst_J=str(max(js)), total_late_orders=sum(int(r["late_orders"]) for r in selected),
                total_delay_s=str(sum((D(r["total_delay_s"]) for r in selected), D(0))),
                total_distance_km=str(sum((D(r["distance_km"]) for r in selected), D(0))),
                zero_delay_runs=sum(int(r["zero_delay"]) for r in selected),
                median_runtime_s=str(statistics.median(runtimes)), total_runtime_s=str(sum(runtimes))))
    r13_checks = 0
    for record in records:
        reference = record.get("r13_e0_reference")
        if reference is None:
            continue
        e0 = by_method[(record["instance"], record["seed"], "E0")]
        for field, key in (("J", "J"), ("delay_seconds", "total_delay_s"),
                           ("distance_km", "distance_km"), ("late_original_orders", "late_orders")):
            if D(str(reference[field])) != D(str(e0[key])):
                raise ValueError((record["case"], "saved R13 E0 reference mismatch", field, reference[field], e0[key]))
        if reference["initial_locations_sha256"] != e0["initial_locations_sha256"]:
            raise ValueError((record["case"], "saved R13 location hash mismatch"))
        r13_checks += 1
    audit = dict(status="PASS", rollout_count=len(rollout_rows), expected_rollouts=50,
        audit_pass=sum(r["audit"] == "PASS" for r in rollout_rows),
        unique_champions=len({(r["hash_s"], r["hash_r"]) for r in rollout_rows}),
        paired_input_hash_match=25, native_python_parity_candidates=sum(r["parity_candidates"] for r in rollout_rows if r["method"] == "E4"),
        native_python_parity_groups=sum(r["parity_groups"] for r in rollout_rows if r["method"] == "E4"),
        new_late_order_count=len(new_late), paired_run_count=len(paired_rows),
        r13_e0_reference_checks=r13_checks,
        variants={v: sum(r["method"] == v for r in rollout_rows) for v in VARIANTS})
    if audit["audit_pass"] != 50 or audit["paired_run_count"] != 25:
        raise ValueError(f"Audit incomplete: {audit}")
    return rollout_rows, paired_rows, order_rows, new_late, summary, traces, audit


def report_text(summary, paired, audit, new_late):
    def frow(group, method):
        return next(r for r in summary if r["group"] == group and r["method"] == method)
    overall = []
    for variant in VARIANTS:
        r = frow("all", variant)
        overall.append(f"| {variant} | {float(r['mean_J']):,.2f} | {float(r['median_J']):,.2f} | {float(r['std_J']):,.2f} | {float(r['worst_J']):,.2f} | {r['total_late_orders']} | {float(r['total_delay_s']):,.0f} | {float(r['total_distance_km']):,.1f} | {r['zero_delay_runs']}/25 | {float(r['median_runtime_s']):.3f} | {float(r['total_runtime_s']):.2f} |")
    instances = []
    for inst in INSTANCES:
        for variant in VARIANTS:
            r = frow(f"I{inst:02d}", variant)
            instances.append(f"| I{inst:02d} | {variant} | {float(r['mean_J']):,.2f} | {float(r['median_J']):,.2f} | {float(r['std_J']):,.2f} | {float(r['worst_J']):,.2f} | {r['total_late_orders']} | {float(r['total_delay_s']):,.0f} | {float(r['total_distance_km']):,.1f} | {r['zero_delay_runs']}/5 | {float(r['median_runtime_s']):.3f} |")
    e4_late_better = sum(int(r["E4_late_orders"]) < int(r["E0_late_orders"]) for r in paired)
    e4_late_equal = sum(int(r["E4_late_orders"]) == int(r["E0_late_orders"]) for r in paired)
    e4_late_worse = sum(int(r["E4_late_orders"]) > int(r["E0_late_orders"]) for r in paired)
    e4_delay_lower = sum(D(r["E4_delay_s"]) < D(r["E0_delay_s"]) for r in paired)
    e4_delay_equal = sum(D(r["E4_delay_s"]) == D(r["E0_delay_s"]) for r in paired)
    e4_delay_higher = sum(D(r["E4_delay_s"]) > D(r["E0_delay_s"]) for r in paired)
    e4_j_better = sum(D(r["E4_J"]) < D(r["E0_J"]) for r in paired)
    e4_j_equal = sum(D(r["E4_J"]) == D(r["E0_J"]) for r in paired)
    e4_j_worse = sum(D(r["E4_J"]) > D(r["E0_J"]) for r in paired)
    new_lines = "\n".join(f"- I{r['instance']:02d}, seed {r['seed']}: order {r['order_id']}; E0 delay {r['e0_delay_s']} s, E4 delay {r['e4_delay_s']} s." for r in new_late) or "- None."
    template = (ROOT / "REPORT_TEMPLATE.md").read_text(encoding="utf-8-sig")
    values = {
        "{{OVERALL_TABLE}}": "\n".join(overall), "{{INSTANCE_TABLE}}": "\n".join(instances),
        "{{AUDIT_PASS}}": str(audit["audit_pass"]), "{{ROLLOUTS}}": str(audit["rollout_count"]),
        "{{PARITY_CANDIDATES}}": f"{audit['native_python_parity_candidates']:,}",
        "{{PARITY_GROUPS}}": f"{audit['native_python_parity_groups']:,}",
        "{{R13_REFERENCE_CHECKS}}": str(audit.get("r13_e0_reference_checks", 0)),
        "{{LATE_FEWER}}": str(e4_late_better), "{{LATE_EQUAL}}": str(e4_late_equal), "{{LATE_MORE}}": str(e4_late_worse),
        "{{DELAY_LOWER}}": str(e4_delay_lower), "{{DELAY_EQUAL}}": str(e4_delay_equal), "{{DELAY_HIGHER}}": str(e4_delay_higher),
        "{{J_BETTER}}": str(e4_j_better), "{{J_EQUAL}}": str(e4_j_equal), "{{J_WORSE}}": str(e4_j_worse),
        "{{NEW_LATE_COUNT}}": str(len(new_late)), "{{NEW_LATE_LIST}}": new_lines,
    }
    for marker, value in values.items():
        template = template.replace(marker, value)
    return template.rstrip() + "\n"


def write_final_artifacts(rollout_rows, paired_rows, order_rows, new_late, summary, traces, audit):
    report = report_text(summary, paired_rows, audit, new_late)
    payloads = {
        "rollouts.csv": rollout_rows,
        "paired_results.csv": paired_rows,
        "order_results.csv": order_rows,
        "summary.csv": summary,
    }
    staging = Path(tempfile.mkdtemp(prefix=".f4_e4_aggregate_", dir=str(ROOT)))
    try:
        for name, rows in payloads.items():
            write_csv(staging / name, rows)
        if new_late:
            write_csv(staging / "new_late_orders.csv", new_late)
        else:
            (staging / "new_late_orders.csv").write_text(
                "instance,seed,case,order_id,deadline_s,e0_arrival_s,e4_arrival_s,e0_delay_s,e4_delay_s,delta_delay_s,status,e0_vehicles,e4_vehicles\n",
                encoding="utf-8")
        with (staging / "decision_trace.jsonl").open("w", encoding="utf-8") as f:
            for item in traces:
                f.write(json.dumps(item, separators=(",", ":")) + "\n")
        (staging / "audit_summary.json").write_text(json.dumps(audit, indent=2), encoding="utf-8")
        (staging / "REPORT.md").write_text(report, encoding="utf-8-sig")
        for name in AGGREGATE_NAMES:
            target = ROOT / name
            if target.exists():
                raise FileExistsError(f"Refusing to overwrite existing result: {target}")
        for name in AGGREGATE_NAMES:
            os.replace(staging / name, ROOT / name)
    finally:
        try:
            staging.rmdir()
        except OSError:
            pass


def append_progress(row):
    path = ROOT / "progress.jsonl"
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, separators=(",", ":")) + "\n")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument("--resume", action="store_true", help="reuse only individually audited existing rollout JSONs")
    parser.add_argument("--preflight-only", action="store_true", help="validate sources and champion manifests without simulation")
    args = parser.parse_args()
    if not 1 <= args.workers <= 64:
        raise SystemExit("--workers must be between 1 and 64")
    if any((ROOT / name).exists() for name in AGGREGATE_NAMES):
        raise SystemExit("Final results already exist; refusing to overwrite them.")
    checked = preflight()
    preflight_path = ROOT / "preflight.json"
    if preflight_path.exists():
        existing = read_json(preflight_path)
        if existing != checked:
            raise SystemExit("Preflight inputs changed since preparation; refusing to reuse this output directory.")
    else:
        write_json_once(preflight_path, checked)
    print(f"Preflight PASS: {checked['champions']} champions, {checked['expected_rollouts']} expected replays; E4 pinned at {BASE_COMMIT[:7]}")
    if args.preflight_only:
        print("No simulator replay was started.")
        return 0
    run_manifest = dict(experiment="f4_e4_generalization", base_commit=BASE_COMMIT,
        instances=list(INSTANCES), gp_seeds=list(SEEDS), variants=list(VARIANTS),
        simulator_seed=0, workers=args.workers, expected_rollouts=50,
        champion_campaign=str(CAMPAIGN), e4_pin_sha256=digest(PINNED / "PINNED_E4.json"))
    write_json_once(ROOT / "run_manifest.json", run_manifest)
    tasks = [make_task(record, variant) for record in checked["champions_manifest"] for variant in VARIANTS]
    existing_results = 0
    for task in tasks:
        p = task_path(task["variant"], task["case"])
        if p.exists():
            if not args.resume:
                raise SystemExit(f"Existing partial run results found; rerun with --resume: {p}")
            existing_results += 1
    print(f"Starting/resuming {len(tasks)-existing_results} replays with {args.workers} workers; already saved: {existing_results}.")
    results = {}
    failures = []
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        future_map = {pool.submit(run_one, task, args.resume): task for task in tasks if not task_path(task["variant"], task["case"]).exists()}
        for future in as_completed(future_map):
            task = future_map[future]
            try:
                payload, _, status = future.result()
                results[(task["case"], task["variant"])] = payload
                append_progress(dict(task=task, status=status, completed_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())))
                print(f"{status}: {task['variant']} {task['case']}")
            except Exception as exc:
                failures.append(dict(task=task, error=str(exc)))
                append_progress(dict(task=task, status="FAIL", error=str(exc), completed_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())))
                print(f"FAIL: {task['variant']} {task['case']}: {exc}", file=sys.stderr)
    if failures:
        state = dict(status="INCOMPLETE", completed_existing=existing_results,
            completed_this_attempt=len(results), failures=failures, expected=len(tasks))
        (ROOT / "run_status.json").write_text(json.dumps(state, indent=2), encoding="utf-8")
        raise SystemExit(f"{len(failures)} replay(s) failed. Results are preserved; rerun the same command with --resume.")
    for task in tasks:
        key = (task["case"], task["variant"])
        if key not in results:
            payload, _ = load_and_validate(next(r for r in checked["champions_manifest"] if r["case"] == task["case"]), task["variant"])
            results[key] = payload
    all_payloads = {}
    for (case, variant), payload in results.items():
        all_payloads[(case, variant)] = (payload, validate_trace(payload["task"], payload))
    rollout_rows, paired_rows, order_rows, new_late, summary, traces, audit = aggregate(checked["champions_manifest"], all_payloads)
    audit.update(preflight_status="PASS", base_commit=BASE_COMMIT, workers=args.workers,
        new_late_order_records=len(new_late), champion_count=len(checked["champions_manifest"]))
    write_final_artifacts(rollout_rows, paired_rows, order_rows, new_late, summary, traces, audit)
    (ROOT / "run_status.json").write_text(json.dumps(dict(status="COMPLETE", completed=50, failed=0), indent=2), encoding="utf-8")
    print("COMPLETE: 50/50 audited rollouts. Summary and report written to", ROOT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
