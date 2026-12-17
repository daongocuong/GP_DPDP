"""Small deterministic, simulator-free checks for the Round A adapter."""
from __future__ import annotations

from types import SimpleNamespace
import json
import random
import tempfile
from pathlib import Path

import gp2t_core as core


def run_tests(e04, gp, adapter_state):
    checks = []
    def check(name, fn):
        fn(); checks.append({"check": name, "status": "PASS"})

    def schemas():
        assert len(set(core.COMMON + core.S_NAMES + core.R_NAMES)) == 40
        assert len(core.schema_for("F0", "S")) == 7
        assert len(core.schema_for("F0", "R")) == 7
        assert core.schema_for("F0", "S") == core.schema_for("F1", "S")
        assert core.schema_for("F0", "R") == core.schema_for("F1", "R")
        assert len(core.schema_for("F6", "S")) == len(core.schema_for("F6", "R")) == 24
        assert core.schema_for("F2", "S")[-6:] == core.S_NAMES[2:8]
        assert core.schema_for("F3", "R")[-6:] == core.R_NAMES[2:8]
        assert core.schema_for("F4", "S")[-6:] == core.S_NAMES[2:8]
        assert core.schema_for("F4", "R")[-6:] == core.R_NAMES[2:8]
    check("40 terminal names and F0-F7 schemas", schemas)

    def scale():
        x = {"delta_distance_km": -20.0, "delta_tardiness_seconds": -1200.0,
             "new_order_slack_seconds": -600.0, "min_residual_capacity": 3.0,
             "old_push_slots": 2.0, "delta_late_order_count": 10.0,
             "pickup_position_ratio": -0.25}
        raw = core.scale_features(x, "S", "F0", 10)
        scaled = core.scale_features(x, "S", "F1", 10)
        assert raw["delta_distance_km"] == -20 and raw["old_push_slots"] == 2
        assert scaled["delta_distance_km"] == -2 and scaled["delta_tardiness_seconds"] == -2
        assert scaled["new_order_slack_seconds"] == -1 and scaled["min_residual_capacity"] == .3
        assert scaled["old_push_slots"] == 2 and scaled["delta_late_order_count"] == 1
        assert scaled["pickup_position_ratio"] == -.25
    check("F0 source units and F1 signed fixed scaling", scale)

    def old_order_dedup_and_exclusion():
        items = {
            "a1": SimpleNamespace(order="old", due=5000, quantity=1),
            "a2": SimpleNamespace(order="old", due=5000, quantity=1),
            "new1": SimpleNamespace(order="new", due=4000, quantity=1),
        }
        snap = SimpleNamespace(items=items, delivered=set())
        got = core._old_orders(snap, SimpleNamespace(order="new"), {"a1", "a2", "new1"})
        assert got == (("old", 5000.0),)
    check("multi-item original order deduplicated and inserted order excluded", old_order_dedup_and_exclusion)

    def admitted_due_map_without_forecast_due_field():
        items = {
            "x1": SimpleNamespace(order="old", due=100.0),
            "x2": SimpleNamespace(order="old", due=100.0),
            "future": SimpleNamespace(order="unreleased", due=50.0),
        }
        snap = SimpleNamespace(items=items)
        due = core._due_by_original_order(snap, {"x1", "x2"}, {"old"})
        assert due == {"old": 100.0}
        # Forecast metrics intentionally have no "due" member; due dates come only
        # from the already admitted item IDs above.
        assert core._late_orders({"latest": {"old": 101.0}}, due) == {"old"}
        try:
            core._due_by_original_order(snap, set(), {"old"})
        except ValueError:
            pass
        else:
            raise AssertionError("Missing admitted due date was silently replaced")
    check("late-order delta uses admitted-item due map, not a nonexistent forecast field", admitted_due_map_without_forecast_due_field)

    def old_order_empty_and_move_timing():
        empty = core._old_order_statistics((), {"latest": {}, "due": {}}, {"latest": {}, "due": {}})
        assert all(empty[k] == 0 for k in ("old_push_slots", "buffer_loss_slots", "max_old_push_slots",
            "min_old_slack_slots", "mean_old_positive_slack_slots", "tight_old_fraction",
            "old_late_order_count", "max_old_tardiness_slots"))
        due = 5000.0
        # Before slack=2100; after slack=900: +1200 sec push and 900 sec buffer loss.
        late = core._old_order_statistics((("o", due),), {"latest": {"o": 2900}}, {"latest": {"o": 4100}})
        assert abs(late["old_push_slots"] - 2.0) < 1e-12
        assert abs(late["buffer_loss_slots"] - 1.5) < 1e-12
        early = core._old_order_statistics((("o", due),), {"latest": {"o": 2900}}, {"latest": {"o": 2000}})
        assert early["old_push_slots"] == 0 and early["buffer_loss_slots"] == 0
    check("empty old set, late push and earlier delivery arithmetic", old_order_empty_and_move_timing)

    def pickup_timeline():
        view_vehicle = SimpleNamespace(id="V", is_at_location=False, current_visit=None)
        snap = SimpleNamespace(
            now=50.0, view=SimpleNamespace(vehicles=[view_vehicle], private_data={"loading_time": 5.0}),
            items={k: SimpleNamespace(quantity=1.0) for k in ("old0", "g1", "g2", "old1")})
        stop = SimpleNamespace(factory="P", pickups=("old0", "g1", "g2", "old1"), deliveries=())
        plan = SimpleNamespace(future=(stop,))
        metrics = {"rows": {"V": [{"start": 100.0, "docking": 10.0, "unloading": 20.0,
                                    "leave": 160.0}]}}
        group = SimpleNamespace(items=("g1", "g2"))
        # Pickup_time is after docking, unload, and the two earlier+group loading operations;
        # the later old1 load must not be included.
        assert core._group_pickup_complete(snap, metrics, plan, group, "V") == 145.0
    check("forecast pickup event follows dock, unload, and item loading order", pickup_timeline)

    def commitment_and_empty_route():
        dest = SimpleNamespace(factory="D")
        state = SimpleNamespace(destination=dest)
        snap = SimpleNamespace(now=400.0, fleet={"V": state},
            view=SimpleNamespace(vehicles=[SimpleNamespace(id="V", is_at_location=False, current_visit=None)]))
        assert core._committed_remaining(snap, {"rows": {"V": [{"leave": 1000.0}]}}, "V") == 600.0
        state.destination = None
        assert core._committed_remaining(snap, {"rows": {"V": []}}, "V") == 0.0
        try:
            state.destination = dest
            core._committed_remaining(snap, {"rows": {"V": []}}, "V")
        except ValueError:
            pass
        else:
            raise AssertionError("Missing committed-prefix timeline was silently replaced by zero")
    check("locked-prefix remaining time and empty route semantics", commitment_and_empty_route)

    def tail_signed_extension():
        before = core._route_tail({"rows": {"V": [{"leave": 1200.0}]}}, "V", 200.0)
        after = core._route_tail({"rows": {"V": [{"leave": 800.0}]}}, "V", 200.0)
        assert before == 1000 and after == 600 and after - before == -400
        assert core._route_tail({"rows": {"V": []}}, "V", 200.0) == 0
    check("no-row vehicle tail and signed route-duration decrease", tail_signed_extension)

    def coalescing():
        visit = e04.insertion.Visit
        a = visit("P", deliveries=("x",))
        b = visit("P", pickups=("y",))
        c = visit("P", deliveries=("z",))
        assert len(e04.coalesce((a, b))) == 1
        assert len(e04.coalesce((b, c))) == 2
    check("same-factory coalescing and pickup-before-delivery guard", coalescing)

    def role_schema_rejection():
        bad = gp.Node("feature", core.S_NAMES[15])
        try:
            core.validate_tree(bad, "R", "F5", gp, e04.LIMITS)
        except gp.TreeError:
            pass
        else:
            raise AssertionError("S-only feature passed Routing tree validation")
    check("role-specific terminal schema rejects wrong role", role_schema_rejection)

    def r16_zero_numerator_is_valid():
        assert core.nonpositive_delay_option_fraction(0, 7) == 0.0
        assert core.nonpositive_delay_option_fraction(3, 7) == 3 / 7
        for n, total in ((0, 0), (8, 7), (-1, 7)):
            try:
                core.nonpositive_delay_option_fraction(n, total)
            except ValueError:
                pass
            else:
                raise AssertionError(f"Invalid R16 counts were accepted: {n}/{total}")
    check("R16 accepts a zero numerator but rejects an empty feasible set", r16_zero_numerator_is_valid)

    def sampling_repeatability():
        a = core.random_tree_for_role(gp, random.Random(91), 5, False, "S", "F7")
        b = core.random_tree_for_role(gp, random.Random(91), 5, False, "S", "F7")
        assert a.data() == b.data()
    check("F7 grouped feature sampling is deterministic for fixed RNG", sampling_repeatability)

    def gp_caps_ranker_and_roundtrip():
        role, feature_set = "S", "F6"
        schema = core.schema_for(feature_set, role)
        def full(d):
            return gp.Node("feature", schema[0]) if d == 0 else gp.Node("+", args=(full(d-1), full(d-1)))
        tree = full(8)
        assert core.validate_tree(tree, role, feature_set, gp, e04.LIMITS) == (511, 8)
        adapter_state["feature_set"] = feature_set
        adapter_state["serial_role"] = role
        with tempfile.TemporaryDirectory() as td:
            f = Path(td) / "tree.json"
            gp.save_tree(f, tree, limits=e04.LIMITS)
            loaded, _ = gp.load_tree(f)
            assert core.tree_hash(loaded, role, feature_set, gp) == core.tree_hash(tree, role, feature_set, gp)
            adapter_state["serial_role"] = "R"
            try: gp.load_tree(f)
            except ValueError: pass
            else: raise AssertionError("Role-mismatched saved AST loaded")
        def full9(d):
            return gp.Node("feature", schema[0]) if d == 0 else gp.Node("+", args=(full9(d-1), full9(d-1)))
        try: core.validate_tree(full9(9), role, feature_set, gp, e04.LIMITS)
        except gp.TreeError: pass
        else: raise AssertionError("Depth 9 tree passed depth-8 cap")
        # A binary tree of depth <=8 cannot exceed 511 nodes. Verify the hard
        # node-cap setting itself rejects 512, while the earlier check covers
        # depth overflow independently.
        try: core.validate_tree(tree, role, feature_set, gp, gp.Limits(8, 512))
        except gp.TreeError: pass
        else: raise AssertionError("512-node cap setting was accepted")
        adapter_state["serial_role"] = "R"
        rank_tree = gp.Node("/", args=(gp.Node("feature", schema[0]), gp.Node("const", 0.0)))
        ranker = gp.TreeRanker(rank_tree, role="S")
        values = {key: 2.5 for key in schema}
        assert ranker(values) == 2.5
    check("511-node/depth cap, schema-aware AST roundtrip, and protected division", gp_caps_ranker_and_roundtrip)

    def operators_change_and_preserve_schema():
        adapter_state["feature_set"] = "F5"
        adapter_state["active_role"] = "S"
        rng = random.Random(713)
        parent = core.random_tree_for_role(gp, rng, 4, True, "S", "F5")
        mut_rng = random.Random(714)
        changed = same = False
        for _ in range(2500):
            stats = {}
            with core.role_scope("F5", "S", gp):
                child = gp.mutate(mut_rng, parent, e04.LIMITS, 4, stats)
            if stats.get("changed") and child != parent: changed = True
            if stats.get("same_depth"): same = True
            if changed and same: break
        assert changed and same
        a = gp.Node("+", args=(gp.Node("feature", core.schema_for("F5", "S")[0]),
                               gp.Node("feature", core.schema_for("F5", "S")[1])))
        b = gp.Node("-", args=(gp.Node("feature", core.schema_for("F5", "S")[0]),
                               gp.Node("feature", core.schema_for("F5", "S")[1])))
        crng = random.Random(912)
        crossover_changed = False
        for _ in range(100):
            st = {}
            with core.role_scope("F5", "S", gp): child = gp.crossover(crng, a, b, e04.LIMITS, st)
            if st.get("changed") and child != a:
                crossover_changed = True; break
        assert crossover_changed
        core.validate_tree(child, "S", "F5", gp, e04.LIMITS)
    check("subtree mutation changes AST including equal-depth replacement; crossover stays in role", operators_change_and_preserve_schema)

    return checks


def run_batch_failure_collection_test(runner_module):
    """Verify a failed future does not strand outcomes from other batch tasks."""
    from concurrent.futures import Future
    from time import perf_counter

    class FailedFuturePool:
        def __init__(self):
            self.submitted = 0
        def submit(self, _fn, _task):
            future = Future()
            future.set_exception(ValueError("synthetic simulator-free failure"))
            self.submitted += 1
            return future

    class Monitor:
        @staticmethod
        def stats():
            return {"peak_process_tree_ram_mb": None, "ram_measurement": "synthetic test"}

    class Sampler:
        @staticmethod
        def sample():
            return {"machine_cpu_percent": "NA", "python_tree_cpu_percent": "NA",
                    "live_python_processes": "NA", "reason": "synthetic test"}

    with tempfile.TemporaryDirectory(prefix="gp2t_batch_failure_test_") as td:
        db = runner_module.open_db(Path(td) / "ledger.sqlite")
        pool = FailedFuturePool()
        entries = [{"key": f"synthetic-{i}", "task": {}, "hashes": [], "feature_set": "F0"}
                   for i in range(6)]
        raised = False
        try:
            try:
                runner_module.run_eval_batch(
                    pool, db, entries, {}, "Preflight",
                    {"run_id": "synthetic", "config": "F0", "gp_seed": 51,
                     "generation": 0, "runner_started": perf_counter()},
                    Sampler(), Monitor(), 16, perf_counter(), [], Path(td) / "progress.csv", preflight=True)
            except RuntimeError:
                raised = True
            assert raised
            assert pool.submitted == 6
            assert db.execute("SELECT COUNT(*) FROM failures").fetchone()[0] == 6
            assert db.execute("SELECT COUNT(*) FROM rollout_calls WHERE status='FAIL'").fetchone()[0] == 6
            assert db.execute("SELECT COUNT(*) FROM evaluations").fetchone()[0] == 0
        finally:
            db.close()
    return {"check": "batch collector durably records all terminal failures before abort", "status": "PASS"}


def run_preflight_wiring_test(runner_module, gp, adapter_state):
    """Exercise six task shapes without starting a simulator rollout."""
    from collections import Counter
    import time

    original = runner_module.run_eval_batch
    seen = []
    def fake_batch(_pool, _db, entries, _partition, _kind, _state, _sampler, _ram,
                   _workers, _wall_start, _progress_rows, _progress_path,
                   retry_counts=None, preflight=False):
        assert preflight and len(entries) == 1
        feature_set = entries[0]["task"]["feature_set"]
        seen.append(feature_set)
        result = {"eval_key": entries[0]["key"], "tree_hashes_ordered": entries[0]["hashes"],
            "audit_status": "PASS", "orders": 75, "items": 141,
            "initial_locations_sha256": "synthetic-initial-location-hash",
            "J_recalculated": "1", "total_distance_km": "5", "total_delay_seconds": "0",
            "late_original_orders": 0, "feature_diagnostics": {}}
        return [result], 1, 0, Counter(), [], 0.001
    runner_module.run_eval_batch = fake_batch
    try:
        contexts = {feature_set: {"sha256": f"synthetic-{feature_set}"}
                    for feature_set in runner_module.FEATURE_SETS}
        rows, account, check = runner_module.run_preflight(
            object(), None, None, contexts, {"run_id": "synthetic", "runner_started": time.perf_counter()},
            None, None, 16, time.perf_counter(), [], Path("synthetic-progress.csv"),
            gp, adapter_state, runner_module._E04.LIMITS)
    finally:
        runner_module.run_eval_batch = original
    assert seen == ["F0", "F1", "F2", "F3", "F4", "F5"]
    assert len(rows) == account["requests"] == check["preflight_rollouts"] == 6
    return {"check": "preflight creates and labels six sequential registered G0 task shapes", "status": "PASS"}

