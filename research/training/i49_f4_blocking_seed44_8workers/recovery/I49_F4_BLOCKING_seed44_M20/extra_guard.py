"""Progress and stall diagnostics for the long I49 Train75 rollout.

This module only observes worker state. It does not reorder candidates, alter
features, or change simulator decisions. A missing wall limit is represented by
an infinite event guard so a rollout can finish while the monitor records it.
"""
import faulthandler
import json
import math
import os
import sys
import threading
import time
from datetime import datetime, timezone
from math import ceil
from pathlib import Path
from time import perf_counter

_LOCK = threading.RLock()
_ACTIVE = None
_INTERVAL = 30.0
_STALL_TRACE_INTERVAL = 600.0


def _utc():
    return datetime.now(timezone.utc).isoformat()


def _write(path, row):
    with Path(path).open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(row, sort_keys=True, ensure_ascii=False, default=str) + "\n")
        stream.flush()


def _route_summary(snapshot, plans):
    rows = []
    delivered = snapshot.delivered
    for vehicle, plan in plans.items():
        state = snapshot.fleet[vehicle]
        ids = set(state.carrying)
        visits = ((plan.current,) if plan.current else ()) + plan.future
        for visit in visits:
            ids.update(visit.pickups)
            ids.update(visit.deliveries)
        unfinished = {
            snapshot.items[item_id].order for item_id in ids
            if item_id not in delivered
        }
        carrying = sum(float(snapshot.items[i].quantity) for i in state.carrying)
        capacity = float(state.capacity)
        rows.append({
            "vehicle": str(vehicle),
            "stops": len(plan.future),
            "unfinished_orders": len(unfinished),
            "carrying_quantity": carrying,
            "capacity": capacity,
            "load_fraction": carrying / capacity if capacity else None,
        })
    stops = sorted(row["stops"] for row in rows)
    unfinished = sorted(row["unfinished_orders"] for row in rows)
    loads = sorted(row["load_fraction"] for row in rows if row["load_fraction"] is not None)
    p95 = lambda values: values[max(0, ceil(0.95 * len(values)) - 1)] if values else 0
    return {
        "vehicle_count": len(rows),
        "mean_stops_per_vehicle": sum(stops) / len(stops) if stops else 0.0,
        "p95_stops_per_vehicle": p95(stops),
        "max_stops_per_vehicle": max(stops, default=0),
        "mean_unfinished_orders_per_vehicle": sum(unfinished) / len(unfinished) if unfinished else 0.0,
        "p95_unfinished_orders_per_vehicle": p95(unfinished),
        "max_unfinished_orders_per_vehicle": max(unfinished, default=0),
        "mean_load_fraction": sum(loads) / len(loads) if loads else 0.0,
        "p95_load_fraction": p95(loads),
        "max_load_fraction": max(loads, default=0.0),
        "vehicles": rows,
    }


def _order_counts(snapshot):
    by_order = {}
    for item_id, obj in snapshot.objects.items():
        order_id = snapshot.items[item_id].order
        row = by_order.setdefault(order_id, {
            "released": False, "assigned": False, "picked_up": False, "delivered": True,
        })
        row["released"] |= bool(obj.release_date <= snapshot.now)
        row["assigned"] |= bool(obj.is_accepted)
        row["picked_up"] |= bool(obj.is_picked_up)
        row["delivered"] &= bool(obj.is_delivered)
    return {
        "orders_released": sum(v["released"] for v in by_order.values()),
        "orders_assigned": sum(v["assigned"] for v in by_order.values()),
        "orders_picked_up": sum(v["picked_up"] for v in by_order.values()),
        "orders_delivered": sum(v["delivered"] for v in by_order.values()),
        "orders_total_observed": len(by_order),
    }


def _set_active(state):
    global _ACTIVE
    with _LOCK:
        _ACTIVE = state


def _update(state, **changes):
    with _LOCK:
        state.update(changes)
        state["last_progress_monotonic"] = perf_counter()


def _monitor(state, stop, progress_path, stack_path):
    try:
        import psutil
        proc = psutil.Process(os.getpid())
        proc.cpu_percent(interval=None)
    except Exception:
        proc = None
    last_trace = 0.0
    while not stop.wait(_INTERVAL):
        now = perf_counter()
        with _LOCK:
            row = dict(state)
        last_progress = float(row.get("last_progress_monotonic", state["started_monotonic"]))
        no_progress = max(0.0, now - last_progress)
        cpu = rss = None
        if proc is not None:
            try:
                cpu = proc.cpu_percent(interval=None)
                rss = proc.memory_info().rss
            except Exception:
                pass
        active = row.get("active_decision", False)
        row.update({
            "event": "progress",
            "utc": _utc(),
            "wall_seconds": round(now - state["started_monotonic"], 3),
            "simulation_seconds": row.get("simulation_seconds"),
            "no_group_or_candidate_progress_seconds": round(no_progress, 3),
            "worker_cpu_percent_one_core": cpu,
            "worker_rss_bytes": rss,
            "worker_pid": os.getpid(),
            "active_decision": active,
        })
        row.pop("started_monotonic", None)
        row.pop("last_progress_monotonic", None)
        _write(progress_path, row)
        if active and no_progress >= _STALL_TRACE_INTERVAL and now - last_trace >= _STALL_TRACE_INTERVAL:
            last_trace = now
            with Path(stack_path).open("a", encoding="utf-8") as trace:
                trace.write(f"\n=== {_utc()} no group/candidate counter update for {no_progress:.1f}s; worker {os.getpid()} ===\n")
                trace.flush()
                faulthandler.dump_traceback(file=trace, all_threads=True)
                trace.flush()


def _possible_insertions(plans, fleet):
    total = 0
    for vehicle, plan in plans.items():
        n = len(plan.future)
        first_pickup = 1 if fleet[vehicle].destination is not None else 0
        total += (n + 1) * (n + 2) // 2
        if first_pickup:
            total -= n + 1
    return total


def _candidate_monitor(runner, source_factory):
    def factory(architecture, ranker, counters):
        source = source_factory(architecture, ranker, counters)

        def generate(snapshot, plans, group, admitted, before, stats, **options):
            with _LOCK:
                state = _ACTIVE
            job = runner._ADAPTER_STATE.get("job") or {}
            candidates_before = int(job.get("candidates", 0))
            seq_before = int(job.get("seq_evaluations", 0))
            route_before = int(job.get("routing_evaluations", 0))
            feature_before = float(job.get("feature_extraction_seconds", 0.0))
            stop_counts = [len(plan.future) for plan in plans.values()]
            route = _route_summary(snapshot, plans)
            possible = _possible_insertions(plans, snapshot.fleet)
            fallback_decision_index = len(getattr(snapshot.view, "decision_times", ())) + 1
            group_row = {
                **_order_counts(snapshot),
                "simulation_seconds": snapshot.now,
                "decision_index": int(state.get("decision_index", fallback_decision_index)) if state is not None else fallback_decision_index,
                "groups_total": int(stats.get("groups_total", 0)),
                "groups_processed": int(stats.get("groups_processed", 0)),
                "groups_already_admitted": int(stats.get("groups_already_admitted", 0)),
                "current_group_index": int(group.index),
                "current_order": str(group.order),
                "current_group_items": len(group.items),
                "candidate_positions_before_feasibility": possible,
                "candidate_count_after_feasibility_cumulative": candidates_before,
                "max_route_stops_before_insertion": max(stop_counts, default=0),
                "route_stop_mean": route["mean_stops_per_vehicle"],
                "route_stop_p95": route["p95_stops_per_vehicle"],
                "route_stop_max": route["max_stops_per_vehicle"],
                "route_workload": route,
                "native_batch_active": False,
                "candidate_generation_started_monotonic": perf_counter(),
            }
            if state is not None:
                _update(state, **group_row, active_decision=True)
            started = perf_counter()
            iterator = iter(source(snapshot, plans, group, admitted, before, stats, **options))
            try:
                while True:
                    if state is not None:
                        _update(state, native_batch_active=True)
                    try:
                        candidate = next(iterator)
                    except StopIteration:
                        break
                    finally:
                        if state is not None:
                            _update(state, native_batch_active=False)
                    yield candidate
            finally:
                if hasattr(iterator, "close"):
                    iterator.close()
                elapsed = perf_counter() - started
                candidates_after = int(job.get("candidates", candidates_before))
                seq_after = int(job.get("seq_evaluations", seq_before))
                route_after = int(job.get("routing_evaluations", route_before))
                if state is not None:
                    speed_module = sys.modules.get("speed")
                    accelerated_reported = getattr(speed_module, "last_fast_count", None)
                    _update(
                        state,
                        native_batch_active=False,
                        current_group_complete=True,
                        candidate_positions_before_feasibility=possible,
                        candidate_count_after_feasibility=max(0, candidates_after - candidates_before),
                        candidate_count_after_feasibility_cumulative=candidates_after,
                        sequencing_evaluations=max(0, seq_after - seq_before),
                        routing_evaluations=max(0, route_after - route_before),
                        feature_extraction_seconds=max(0.0, float(job.get("feature_extraction_seconds", 0.0)) - feature_before),
                        native_accelerated_reported_last_completed_group=accelerated_reported,
                        candidate_source_wall_seconds=elapsed,
                        rejected_capacity=int(stats.get("reasons", {}).get("CAPACITY", 0)),
                        rejected_lifo=int(stats.get("reasons", {}).get("LIFO", 0)),
                        candidate_generation_started_monotonic=None,
                    )
        return generate
    return factory


def record_runtime(runner, limit):
    rollout = runner._E04.run_rollout
    directory = runner.OUT / "runtime"
    directory.mkdir(exist_ok=True)
    log = directory / f"worker_{os.getpid()}.jsonl"

    def measured(task):
        global _ACTIVE
        start = perf_counter()
        stem = f"rollout_{os.getpid()}_{task['eval_key'][:12]}"
        progress_path = directory / f"{stem}_progress.jsonl"
        stack_path = directory / f"{stem}_stacks.txt"
        state = {
            "eval_key": task["eval_key"],
            "worker_pid": os.getpid(),
            "started_utc": _utc(),
            "timeout_seconds": None if not math.isfinite(limit) else limit,
            "timeout_policy": "progress monitoring and stall diagnostics; no hard rollout timeout",
            "started_monotonic": start,
            "last_progress_monotonic": start,
            "active_decision": False,
            "native_batch_active": False,
        }
        with log.open("a", encoding="utf-8") as stream:
            print(json.dumps(dict(state, status="START"), default=str), file=stream, flush=True)
        _set_active(state)
        stop = threading.Event()
        monitor = threading.Thread(target=_monitor, args=(state, stop, progress_path, stack_path), daemon=True)
        monitor.start()
        try:
            result = rollout(task)
            diagnostics = result["feature_diagnostics"]
            accelerated = state.get("native_accelerated_reported_last_completed_group")
            candidate_count = int(diagnostics.get("candidate_count", 0))
            record = dict(
                status="PASS",
                candidates=diagnostics["candidate_count"],
                sequencing=diagnostics["sequencing_evaluations"],
                routing=diagnostics["routing_evaluations"],
            )
            if accelerated is not None:
                record.update(
                    native_accelerated_reported=int(accelerated),
                    native_candidate_total_for_comparison=candidate_count,
                    native_counter_within_candidate_total=(0 <= int(accelerated) <= candidate_count),
                    native_fallback_reason_counts="not exposed by the F4_BLOCKING native ABI",
                )
            with _LOCK:
                state.update(record)
            return result
        except Exception as exc:
            with _LOCK:
                state.update(status="FAIL", error_type=type(exc).__name__, error=str(exc), trees=task["trees"])
            raise
        finally:
            stop.set()
            monitor.join(timeout=2.0)
            with _LOCK:
                final = dict(state)
                _ACTIVE = None
            final.update(runtime_seconds=round(perf_counter() - start, 3), ended_utc=_utc())
            final.pop("started_monotonic", None)
            final.pop("last_progress_monotonic", None)
            with log.open("a", encoding="utf-8") as stream:
                print(json.dumps(final, sort_keys=True, ensure_ascii=False, default=str), file=stream)

    runner._E04.run_rollout = measured


def bind(runner):
    settings_path = runner.OUT / "run_config.json"
    settings = json.loads(settings_path.read_text(encoding="utf-8"))
    configured_limit = settings.get("rollout_timeout_seconds")
    limit = math.inf if configured_limit is None else float(configured_limit)
    module = runner._E04.runner
    original_step = module.step_simulation_event

    def instrument(model, started, wall_seconds, max_simulation_seconds):
        if wall_seconds != 600:
            raise RuntimeError("Unexpected source event timeout parameter")
        if not hasattr(model, "_speed_guard"):
            model._speed_guard = (started, limit)
        return original_step(model, started, limit, max_simulation_seconds)

    module.step_simulation_event = instrument
    runner.install_worker_adapters()
    insertion_policy = runner._E04.insertion.InsertionPolicy
    original_decide = insertion_policy.decide

    def watched_decide(self, model):
        with _LOCK:
            state = _ACTIVE
        if state is not None:
            _update(
                state,
                active_decision=True,
                decision_index=len(model.decision_times) + 1,
                simulation_seconds=model.env.now,
                decision_started_utc=_utc(),
                completed_decisions=len(model.decision_times),
            )
        try:
            return original_decide(self, model)
        finally:
            if state is not None:
                _update(state, active_decision=False, native_batch_active=False)

    insertion_policy.decide = watched_decide
    runner._E04.make_candidate_source = _candidate_monitor(
        runner, runner._E04.make_candidate_source
    )
    if 49 <= runner.INSTANCE <= 64:
        record_runtime(runner, limit)
