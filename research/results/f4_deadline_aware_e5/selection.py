"""E5 lexicographic selectors isolated from the official GP evaluator."""
import math
import sys
from dataclasses import replace
from pathlib import Path
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parent / "native"))


def newly_late(before, after, deadlines, new_order):
    return sum(
        arrival > deadlines[order]
        and (order == new_order or (order in before and before[order] <= deadlines[order]))
        for order, arrival in after.items()
    )


def total_tardiness(after, deadlines):
    # Delivery/deadline values are integral seconds; sorted keys pin addition order.
    return sum(max(0.0, float(after[o]) - float(deadlines[o])) for o in sorted(after))


def install(runner):
    import speed
    import deadline_e5_batch

    e = runner._E04
    core = runner.core
    source = core.make_candidate_source
    original_graph = speed.prepare_graph
    evidence = {
        "s_candidates_checked": 0,
        "s_groups_checked": 0,
        "s_tie_groups": 0,
        "s_tardiness_decisive_groups": 0,
        "r_finalists_checked": 0,
        "r_tie_groups": 0,
        "r_tardiness_decisive_groups": 0,
        "r_finalists_rejected_by_tardiness": 0,
        "parity_seconds": 0.0,
    }
    active = {"priorities": {}, "R_options": []}

    class CheckedGraph:
        def __init__(self, native):
            self.native = native
            self.native.force_full = True

        @property
        def accelerated(self):
            return self.native.accelerated

        def batch(self, *args):
            result = self.native.batch(*args, True, True)
            started = perf_counter()
            snap, plans, group, admitted, before, deadlines, job = active["context"]
            fleet = list(plans)
            accepted = frozenset(admitted | set(group.items))
            python_winners = {}
            observed = {}
            for vi, p, d, raw, native_added, native_score, native_tardiness in result[-1]:
                vehicle = fleet[vi]
                plan = plans[vehicle]
                pickup = e.insertion.Visit(group.pickup, pickups=group.items)
                delivery = e.insertion.Visit(group.delivery, deliveries=group.items[::-1])
                route = plan.future
                merged = e.coalesce(route[:p] + (pickup,) + route[p:d - 1] + (delivery,) + route[d - 1:])
                trial = {**plans, vehicle: replace(plan, future=merged)}
                forecast = snap.metrics(trial, accepted)["latest"]
                added = newly_late(before["latest"], forecast, deadlines, group.order)
                tardiness = total_tardiness(forecast, deadlines)
                features = core.scale_features(dict(zip(speed.S, raw)), "S", "F4", snap.fleet[vehicle].capacity)
                with core.role_scope("F4", "S", e.gp):
                    ranker = e.gp.TreeRanker(job["seq_ranker"].tree, role="S")
                    score = ranker(features, len(fleet))
                if added != native_added:
                    raise ValueError(("S added-late parity", group.order, vehicle, p, d, added, native_added))
                if not math.isclose(tardiness, native_tardiness, rel_tol=0.0, abs_tol=1e-9):
                    raise ValueError(("S tardiness parity", group.order, vehicle, p, d, tardiness, native_tardiness))
                if not math.isclose(score, native_score, rel_tol=1e-12, abs_tol=1e-10):
                    raise ValueError(("S GP score parity", group.order, vehicle, p, d, score, native_score))
                key = (added, tardiness, score, p, d)
                observed.setdefault(vi, []).append((added, tardiness))
                if vi not in python_winners or key < python_winners[vi]:
                    python_winners[vi] = key
                evidence["s_candidates_checked"] += 1
            for options in observed.values():
                min_added = min(x[0] for x in options)
                tied = [x for x in options if x[0] == min_added]
                if len(tied) > 1:
                    evidence["s_tie_groups"] += 1
                    if len({x[1] for x in tied}) > 1:
                        evidence["s_tardiness_decisive_groups"] += 1
            native_winners = {v: (p, d) for v, p, d, *_ in result[0]}
            python_positions = {v: key[3:] for v, key in python_winners.items()}
            if python_positions != native_winners:
                raise ValueError(("Native/Python S finalist mismatch", group.order, python_positions, native_winners))
            evidence["s_groups_checked"] += 1
            evidence["parity_seconds"] += perf_counter() - started
            return result[:-1]

    def prepare(snap):
        class Bridge:
            Graph = deadline_e5_batch.Graph
        old = speed.f4batch
        speed.f4batch = Bridge
        try:
            graph, index = original_graph(snap)
        finally:
            speed.f4batch = old
        return CheckedGraph(graph), index

    speed.prepare_graph = prepare

    def make_source(e04, gp, feature_set, job):
        generate = source(e04, gp, feature_set, job)

        def choose(snap, plans, group, admitted, before, stats, **kwargs):
            deadlines = {item.order: item.due for item in snap.items.values()}
            active["context"] = (snap, plans, group, admitted, before, deadlines, job)
            candidates = list(generate(snap, plans, group, admitted, before, stats, **kwargs))
            if not candidates:
                return
            options = []
            keys = []
            for c in candidates:
                forecast = c.metrics["latest"]
                added = newly_late(before["latest"], forecast, deadlines, group.order)
                tardiness = total_tardiness(forecast, deadlines)
                key = (added, tardiness)
                keys.append(key)
                options.append({
                    "vehicle": c.vehicle,
                    "pickup_index": c.pickup_index,
                    "delivery_index": c.delivery_index,
                    "newly_late_orders": added,
                    "total_tardiness_s": tardiness,
                    "new_order_arrival_s": forecast[group.order],
                })
                evidence["r_finalists_checked"] += 1
                active["priorities"][(snap.now, group.order, group.index, c.vehicle,
                                      c.pickup_index, c.delivery_index)] = key
            active["R_options"].append({
                "time": snap.now,
                "order": group.order,
                "group": group.index,
                "options": options,
                "selected_lexicographic_key": list(min(keys)),
            })
            min_added = min(key[0] for key in keys)
            added_ties = [key for key in keys if key[0] == min_added]
            if len(added_ties) > 1:
                evidence["r_tie_groups"] += 1
                if len({key[1] for key in added_ties}) > 1:
                    evidence["r_tardiness_decisive_groups"] += 1
                    evidence["r_finalists_rejected_by_tardiness"] += len(added_ties) - sum(key == min(added_ties) for key in added_ties)
            best = min(keys)
            # Preserve the ranker and existing deterministic tie-break among exact key ties.
            for c, key in zip(candidates, keys):
                if key == best:
                    yield c

        return choose

    core.make_candidate_source = make_source
    return evidence, active["priorities"], active["R_options"]
