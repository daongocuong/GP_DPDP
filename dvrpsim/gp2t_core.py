"""Role specific GP feature extraction for the registered Train75 Round A.

The simulator and independent scorer remain in the pinned dvrpsim source. This
module only adapts already available snapshot/forecast values into the 40
registered scalar terminals and applies the GP Sequencing/ Routing pipeline.
"""
from __future__ import annotations

from collections import defaultdict
from contextlib import contextmanager
from dataclasses import replace
import hashlib
import json
import math
import time
from pathlib import Path

COMMON = (
    "delta_distance_km", "delta_tardiness_seconds", "delta_waiting_seconds",
    "new_order_slack_seconds", "min_residual_capacity",
    "new_order_tardiness_slots", "delta_late_order_count",
    "max_admitted_tardiness_slots",
)
S_NAMES = (
    "old_push_slots", "buffer_loss_slots", "max_old_push_slots",
    "min_old_slack_slots", "mean_old_positive_slack_slots",
    "tight_old_fraction", "old_late_order_count",
    "max_old_tardiness_slots", "group_pickup_eta_slots",
    "group_delivery_eta_slots", "group_onboard_slots",
    "group_extra_onboard_slots", "added_stop_count",
    "pickup_position_ratio", "delivery_position_ratio",
    "onboard_order_push_slots",
)
R_NAMES = (
    "remaining_work_slots", "finish_extension_slots",
    "committed_remaining_slots", "route_remaining_distance_km",
    "route_stop_count", "assigned_unfinished_order_count",
    "current_load_fraction", "new_pickup_load_fraction",
    "work_above_fleet_min_slots", "delta_fleet_work_spread_slots",
    "capacity_reserve_loss_fraction", "reachable_origin_to_pickup_slots",
    "distance_over_direct_ratio", "pickup_factory_visit_count",
    "delivery_factory_visit_count", "nonpositive_delay_option_fraction",
)
PRIVATE = {"S": S_NAMES, "R": R_NAMES}
FEATURE_UNITS = {
    "delta_distance_km": "km; evaluator total route distance after minus before",
    "delta_tardiness_seconds": "seconds; original order latest-delivery tardiness after minus before",
    "delta_waiting_seconds": "vehicle-seconds; forecast waiting after minus before",
    "new_order_slack_seconds": "seconds; original due minus latest admitted item delivery forecast",
    "min_residual_capacity": "standard-pallet quantity; minimum residual on candidate vehicle route",
    "new_order_tardiness_slots": "600-second slots; max(0,-new_order_slack_seconds)/600",
    "delta_late_order_count": "original-order count; late after minus late before",
    "max_admitted_tardiness_slots": "600-second slots; largest positive tardiness among admitted original orders after",
    "old_push_slots": "600-second slots; sum positive latest-delivery delay for distinct old orders",
    "buffer_loss_slots": "600-second slots; sum loss of old-order buffer clipped to [0,1800] seconds",
    "max_old_push_slots": "600-second slots; largest positive latest-delivery delay for an old order",
    "min_old_slack_slots": "600-second slots; minimum signed due-minus-latest forecast among old orders",
    "mean_old_positive_slack_slots": "600-second slots; mean max(0,due-latest) among old orders",
    "tight_old_fraction": "fraction; old orders whose after slack is below 1800 seconds, including late orders",
    "old_late_order_count": "distinct old original-order count late after insertion",
    "max_old_tardiness_slots": "600-second slots; maximum positive old-order tardiness after insertion",
    "group_pickup_eta_slots": "600-second slots; forecast completion time of group loading minus now",
    "group_delivery_eta_slots": "600-second slots; final group-item delivery arrival minus now",
    "group_onboard_slots": "600-second slots; final delivery arrival minus completion of group pickup",
    "group_extra_onboard_slots": "600-second slots; max(0,onboard duration-direct travel time)/600",
    "added_stop_count": "future stop count after coalescing minus before on candidate vehicle",
    "pickup_position_ratio": "ratio; zero-based coalesced pickup stop index / max(1, after stop count-1)",
    "delivery_position_ratio": "ratio; zero-based coalesced delivery stop index / max(1, after stop count-1)",
    "onboard_order_push_slots": "600-second slots; positive delay sum for old orders with an item already onboard this vehicle",
    "remaining_work_slots": "600-second slots; forecast vehicle tail from now to last leave event after insertion",
    "finish_extension_slots": "600-second slots; after-minus-before vehicle tail, signed",
    "committed_remaining_slots": "600-second slots; forecast time until current/locked destination prefix completes",
    "route_remaining_distance_km": "km; evaluator route distance for this vehicle after insertion",
    "route_stop_count": "count; future coalesced stops on candidate vehicle after insertion",
    "assigned_unfinished_order_count": "distinct original-order count assigned to/on candidate vehicle and not already delivered",
    "current_load_fraction": "fraction; current onboard quantity divided by vehicle capacity before insertion",
    "new_pickup_load_fraction": "fraction; onboard quantity immediately after new group pickup divided by capacity",
    "work_above_fleet_min_slots": "600-second slots; candidate vehicle after tail minus minimum fleet after tail",
    "delta_fleet_work_spread_slots": "600-second slots; after-minus-before fleet tail range",
    "capacity_reserve_loss_fraction": "fraction; before-minus-after minimum residual capacity / vehicle capacity",
    "reachable_origin_to_pickup_slots": "600-second slots; direct travel time from first editable origin after committed prefix to group pickup",
    "distance_over_direct_ratio": "ratio; signed total delta distance / max(direct pickup-delivery distance,1 km)",
    "pickup_factory_visit_count": "count; before future coalesced stops at group pickup factory",
    "delivery_factory_visit_count": "count; before future coalesced stops at group delivery factory",
    "nonpositive_delay_option_fraction": "fraction; feasible candidate options for this vehicle with delta tardiness <= 1e-9",
}

def effective_units(feature_set: str, role: str) -> dict[str, str]:
    units = {name: FEATURE_UNITS[name] for name in schema_for(feature_set, role)}
    if feature_set != "F0":
        for name in units:
            if name in ("delta_distance_km", "route_remaining_distance_km"):
                units[name] = "scaled value; kilometres divided by 10"
            elif name in ("delta_tardiness_seconds", "delta_waiting_seconds", "new_order_slack_seconds"):
                units[name] = "scaled value; seconds divided by 600"
            elif name == "min_residual_capacity":
                units[name] = "fraction; standard-pallet residual divided by candidate-vehicle capacity"
            elif _is_scaled_count(name):
                units[name] = "scaled count; count divided by 10"
    return units

S_ROLE_GROUPS = (
    ("C1_C5", tuple(COMMON[:5])),
    ("C6_C8", tuple(COMMON[5:])),
    ("role1_2", ("old_push_slots", "buffer_loss_slots")),
    ("role3_8", ("max_old_push_slots", "min_old_slack_slots", "mean_old_positive_slack_slots",
                  "tight_old_fraction", "old_late_order_count", "max_old_tardiness_slots")),
    ("role9_16", ("group_pickup_eta_slots", "group_delivery_eta_slots", "group_onboard_slots",
                   "group_extra_onboard_slots", "added_stop_count", "pickup_position_ratio",
                   "delivery_position_ratio", "onboard_order_push_slots")),
)
R_ROLE_GROUPS = (
    ("C1_C5", tuple(COMMON[:5])),
    ("C6_C8", tuple(COMMON[5:])),
    ("role1_2", R_NAMES[:2]),
    ("role3_8", R_NAMES[2:8]),
    ("role9_16", R_NAMES[8:]),
)

def schema_for(feature_set: str, role: str) -> tuple[str, ...]:
    if role not in PRIVATE or feature_set not in {f"F{i}" for i in range(8)}:
        raise ValueError(f"Unknown schema {feature_set}/{role}")
    names = list(COMMON[:5])
    if feature_set in ("F0", "F1"):
        names += list(PRIVATE[role][:2])
    elif feature_set == "F2":
        names += list(S_NAMES[:8]) if role == "S" else list(R_NAMES[:2])
    elif feature_set == "F3":
        names += list(R_NAMES[:8]) if role == "R" else list(S_NAMES[:2])
    elif feature_set == "F4":
        names += list(PRIVATE[role][:8])
    elif feature_set == "F5":
        names += list(PRIVATE[role])
    elif feature_set in ("F6", "F7"):
        names = list(COMMON) + list(PRIVATE[role])
    if len(names) != len(set(names)):
        raise AssertionError((feature_set, role, names))
    return tuple(names)

def scaling_name(feature_set: str) -> str:
    return "source_units" if feature_set == "F0" else "fixed_units_v1"

def _context(feature_set, role, gp):
    class Ctx:
        def __enter__(self):
            self.old = gp.FEATURES
            gp.FEATURES = schema_for(feature_set, role)
        def __exit__(self, *_):
            gp.FEATURES = self.old
    return Ctx()

@contextmanager
def role_scope(feature_set, role, gp):
    old = gp.FEATURES
    gp.FEATURES = schema_for(feature_set, role)
    try:
        yield
    finally:
        gp.FEATURES = old

def canonical(tree, role, feature_set, gp):
    with role_scope(feature_set, role, gp):
        return gp.canonical(tree)

def tree_hash(tree, role, feature_set, gp):
    with role_scope(feature_set, role, gp):
        return gp.tree_hash(tree)

def validate_tree(tree, role, feature_set, gp, limits):
    with role_scope(feature_set, role, gp):
        return gp.validate_tree(tree, limits)

def pair_info(pair, feature_set, gp, limits):
    if len(pair) != 2:
        raise ValueError("A two-tree individual must be ordered (S,R)")
    info = []
    for role, tree in zip(("S", "R"), pair):
        nodes, depth = validate_tree(tree, role, feature_set, gp, limits)
        info.append({"nodes": nodes, "depth": depth,
                     "canonical": canonical(tree, role, feature_set, gp),
                     "hash": tree_hash(tree, role, feature_set, gp)})
    return {"nodes": (info[0]["nodes"], info[1]["nodes"]),
            "depths": (info[0]["depth"], info[1]["depth"]),
            "total_nodes": info[0]["nodes"] + info[1]["nodes"],
            "canonical": (info[0]["canonical"], info[1]["canonical"]),
            "hashes": (info[0]["hash"], info[1]["hash"])}

def _tree_terminals(tree):
    out = []
    stack = [tree]
    while stack:
        n = stack.pop()
        if n.op == "feature": out.append(str(n.value))
        stack.extend(n.args)
    return out

def _is_scaled_count(name):
    return name in {"delta_late_order_count", "old_late_order_count", "added_stop_count",
                    "route_stop_count", "assigned_unfinished_order_count",
                    "pickup_factory_visit_count", "delivery_factory_visit_count"}

def scale_features(values, role, feature_set, capacity):
    if feature_set == "F0":
        return dict(values)
    out = {}
    for name, value in values.items():
        x = float(value)
        if name in ("delta_distance_km", "route_remaining_distance_km"):
            x /= 10.0
        elif name in ("delta_tardiness_seconds", "delta_waiting_seconds", "new_order_slack_seconds"):
            x /= 600.0
        elif name == "min_residual_capacity":
            if not math.isfinite(float(capacity)) or float(capacity) <= 0:
                raise ValueError("Missing/nonpositive vehicle capacity for C5 scaling")
            x /= float(capacity)
        elif _is_scaled_count(name):
            x /= 10.0
        # All *_slots and dimensionless ratios retain their registered units.
        if not math.isfinite(x):
            raise ValueError(f"Nonfinite feature {role}.{name}")
        out[name] = x
    return out

def _row_offset(snapshot, vehicle):
    base = next(x for x in snapshot.view.vehicles if x.id == vehicle)
    cur = base.current_visit
    # predict_fixed_routes emits the current stop only while its service is
    # pending/in progress; after service completion rows start at future[0].
    return int(bool(base.is_at_location and cur is not None and cur.service_finish_time is None))

def _route_tail(metrics, vehicle, now):
    rows = metrics["rows"].get(vehicle, ())
    return max(0.0, float(rows[-1]["leave"]) - float(now)) if rows else 0.0

def _route_distance(snapshot, vehicle, plan):
    origin = snapshot.origin[vehicle]
    total = 0.0
    for stop in plan.future:
        total += 0.0 if origin == stop.factory else float(snapshot.view.private_data["distances"][(origin, stop.factory)])
        origin = stop.factory
    return total

def _residual(snapshot, vehicle, plan, insertion):
    return float(insertion.min_residual(snapshot, vehicle, plan))

def _old_orders(snapshot, group, admitted):
    due_by_order = {}
    ids = set(admitted) - set(snapshot.delivered)
    for item_id in ids:
        item = snapshot.items[item_id]
        order = str(item.order)
        if order == str(group.order):
            continue
        due = float(item.due)
        if order in due_by_order and abs(due_by_order[order] - due) > 1e-9:
            raise ValueError(f"Inconsistent due date for old original order {order}")
        due_by_order[order] = due
    return tuple(sorted(due_by_order.items()))

def _old_order_statistics(old_orders, before, after):
    rows = []
    for order, due in old_orders:
        if order not in before["latest"] or order not in after["latest"]:
            raise ValueError("Forecast omitted old original order expected in before/after")
        rows.append((order, float(due), float(before["latest"][order]), float(after["latest"][order])))
    n = len(rows)
    pushes = [max(0.0, a - b) for _, _, b, a in rows]
    losses = [max(0.0, min(1800.0, max(0.0, due - b))
                      - min(1800.0, max(0.0, due - a))) for _, due, b, a in rows]
    slacks = [due - a for _, due, _, a in rows]
    tardies = [max(0.0, a - due) for _, due, _, a in rows]
    return {
        "old_push_slots": sum(pushes) / 600.0,
        "buffer_loss_slots": sum(losses) / 600.0,
        "max_old_push_slots": max(pushes, default=0.0) / 600.0,
        "min_old_slack_slots": min(slacks, default=0.0) / 600.0,
        "mean_old_positive_slack_slots": (sum(max(0.0, x) for x in slacks) / n / 600.0) if n else 0.0,
        "tight_old_fraction": (sum(x < 1800.0 for x in slacks) / n) if n else 0.0,
        "old_late_order_count": float(sum(x > 0.0 for x in tardies)),
        "max_old_tardiness_slots": max(tardies, default=0.0) / 600.0,
        "_push_by_order": {row[0]: push for row, push in zip(rows, pushes)},
    }

def _due_by_original_order(snapshot, item_ids, expected_orders):
    """Read due dates only from item IDs admitted in this decision snapshot."""
    expected = {str(order) for order in expected_orders}
    due_by_order = {}
    for item_id in set(item_ids):
        if item_id not in snapshot.items:
            raise ValueError(f"Missing admitted item while resolving due date: {item_id}")
        item = snapshot.items[item_id]
        order = str(item.order)
        if order not in expected:
            continue
        due = float(item.due)
        if not math.isfinite(due):
            raise ValueError(f"Nonfinite due date for admitted original order {order}")
        if order in due_by_order and abs(due_by_order[order] - due) > 1e-9:
            raise ValueError(f"Inconsistent due dates for admitted original order {order}")
        due_by_order[order] = due
    missing = expected - set(due_by_order)
    if missing:
        raise ValueError(f"Missing due date for forecast original orders: {sorted(missing)}")
    return due_by_order


def _late_orders(metrics, due_by_order):
    missing = {str(o) for o in metrics["latest"]} - set(due_by_order)
    if missing:
        raise ValueError(f"Forecast latest-delivery rows lack admitted due dates: {sorted(missing)}")
    return {str(o) for o, latest in metrics["latest"].items()
            if float(latest) > float(due_by_order[str(o)])}

def _group_stop_index(plan, group, operation):
    wanted = set(group.items)
    for i, stop in enumerate(plan.future):
        actual = set(stop.pickups if operation == "pickup" else stop.deliveries)
        if wanted <= actual:
            return i
    raise ValueError(f"Forecast plan lacks all group items at {operation} stop")

def _group_pickup_complete(snapshot, metrics, plan, group, vehicle):
    stop_i = _group_stop_index(plan, group, "pickup")
    row_i = _row_offset(snapshot, vehicle) + stop_i
    rows = metrics["rows"].get(vehicle, ())
    if row_i >= len(rows):
        raise ValueError("Forecast omitted group pickup stop timeline")
    row, stop = rows[row_i], plan.future[stop_i]
    group_ids = set(group.items)
    cumulative_load = 0.0
    group_positions = [i for i, item_id in enumerate(stop.pickups) if item_id in set(group.items)]
    if not group_positions:
        raise ValueError("No group item in pickup service sequence")
    last_group_position = max(group_positions)
    for index, item_id in enumerate(stop.pickups):
        item = snapshot.items[item_id]
        cumulative_load += float(item.quantity) * float(snapshot.view.private_data["loading_time"])
        if index == last_group_position:
            break
    # Vehicle._service does dock, deliveries/unloading, then pickup items in
    # list order; Order.pickup sets pickup_time after each item's load duration.
    return float(row["start"]) + float(row["docking"]) + float(row["unloading"]) + cumulative_load

def _group_delivery_time(metrics, group):
    missing = set(group.items) - set(metrics["completion"])
    if missing:
        raise ValueError("Forecast missing group delivery completion")
    return max(float(metrics["completion"][i]) for i in group.items)

def _committed_remaining(snapshot, before, vehicle):
    state = snapshot.fleet[vehicle]
    rows = before["rows"].get(vehicle, ())
    if state.destination is not None:
        i = _row_offset(snapshot, vehicle)
        if i >= len(rows):
            raise ValueError("Forecast omitted locked destination timeline")
        return max(0.0, float(rows[i]["leave"]) - float(snapshot.now))
    base = next(x for x in snapshot.view.vehicles if x.id == vehicle)
    cur = base.current_visit
    if cur is not None and cur.service_finish_time is None:
        if not rows:
            raise ValueError("Forecast omitted active current visit timeline")
        return max(0.0, float(rows[0]["leave"]) - float(snapshot.now))
    return 0.0

def _editable_origin(snapshot, vehicle):
    state = snapshot.fleet[vehicle]
    if state.destination is not None:
        return state.destination.factory
    plan = snapshot.plans[vehicle]
    if plan.current is not None:
        base = next(x for x in snapshot.view.vehicles if x.id == vehicle)
        if base.current_visit is not None and base.current_visit.service_finish_time is None:
            return plan.current.factory
    return snapshot.origin[vehicle]

def _load_after_group_pickup(snapshot, plan, group, vehicle):
    state = snapshot.fleet[vehicle]
    stack = list(state.carrying)
    delivered = set(snapshot.delivered)
    carrying_now = set(state.carrying)
    saw_all = False
    group_ids = set(group.items)
    visits = ([(True, plan.current)] if plan.current else []) + [(False, x) for x in plan.future]
    for is_current, stop in visits:
        for item_id in stop.deliveries:
            if item_id in delivered:
                continue
            if is_current and state.service_started and item_id in carrying_now:
                # It is still onboard until this already-started unload ends.
                if item_id in stack: stack.remove(item_id)
            elif item_id in stack:
                stack.remove(item_id)
        for item_id in stop.pickups:
            if item_id in delivered or item_id in carrying_now:
                continue
            if item_id not in stack:
                stack.append(item_id)
            if group_ids <= set(stack):
                saw_all = True
                return sum(float(snapshot.items[i].quantity) for i in stack)
    if not saw_all:
        raise ValueError("Forecast did not show the complete new group onboard")

def _assigned_unfinished(snapshot, plans, vehicle):
    ids = set(snapshot.fleet[vehicle].carrying)
    plan = plans[vehicle]
    if plan.current:
        ids.update(plan.current.pickups); ids.update(plan.current.deliveries)
    for stop in plan.future:
        ids.update(stop.pickups); ids.update(stop.deliveries)
    ids -= set(snapshot.delivered)
    return len({str(snapshot.items[i].order) for i in ids})

def _raw_features(snapshot, before_plans, after_plans, group, vehicle,
                  admitted, before, after, insertion):
    c = insertion.extract_features(snapshot, before, after, group, vehicle, after_plans[vehicle])
    if set(c) != {"delta_distance_km", "delta_tardiness_seconds", "delta_waiting_seconds",
                  "new_order_slack_seconds", "min_residual_capacity"}:
        raise ValueError("Pinned common evaluator feature schema changed")
    raw = dict(c)
    slack = float(raw["new_order_slack_seconds"])
    raw["new_order_tardiness_slots"] = max(0.0, -slack) / 600.0
    before_orders = {str(o) for o in before["latest"]}
    after_orders = {str(o) for o in after["latest"]}
    before_due = _due_by_original_order(snapshot, admitted, before_orders)
    after_due = _due_by_original_order(snapshot, set(admitted) | set(group.items), after_orders)
    before_late = _late_orders(before, before_due)
    after_late = _late_orders(after, after_due)
    raw["delta_late_order_count"] = float(len(after_late) - len(before_late))
    admitted_tardy = [max(0.0, float(after["latest"][o]) - float(after_due[str(o)]))
                      for o in after["latest"]]
    raw["max_admitted_tardiness_slots"] = max(admitted_tardy, default=0.0) / 600.0

    old_orders = _old_orders(snapshot, group, admitted)
    old_stats = _old_order_statistics(old_orders, before, after)
    pushes_by_order = old_stats.pop("_push_by_order")
    raw.update(old_stats)
    pickup_done = _group_pickup_complete(snapshot, after, after_plans[vehicle], group, vehicle)
    delivery_done = _group_delivery_time(after, group)
    onboard = delivery_done - pickup_done
    direct_time = (0.0 if group.pickup == group.delivery else
                   float(snapshot.view.private_data["travel_times"][(group.pickup, group.delivery)]))
    raw.update({
        "group_pickup_eta_slots": (pickup_done - float(snapshot.now)) / 600.0,
        "group_delivery_eta_slots": (delivery_done - float(snapshot.now)) / 600.0,
        "group_onboard_slots": onboard / 600.0,
        "group_extra_onboard_slots": max(0.0, onboard - direct_time) / 600.0,
        "added_stop_count": float(len(after_plans[vehicle].future) - len(before_plans[vehicle].future)),
    })
    nstops = len(after_plans[vehicle].future)
    denom = max(1, nstops - 1)
    pi = _group_stop_index(after_plans[vehicle], group, "pickup")
    di = _group_stop_index(after_plans[vehicle], group, "delivery")
    raw["pickup_position_ratio"] = pi / denom
    raw["delivery_position_ratio"] = di / denom
    onboard_orders = {str(snapshot.items[i].order) for i in snapshot.fleet[vehicle].carrying
                      if i not in snapshot.delivered}
    raw["onboard_order_push_slots"] = sum(push for order, push in pushes_by_order.items()
                                          if order in onboard_orders)

    tails_b = {v: _route_tail(before, v, snapshot.now) for v in before_plans}
    tails_a = {v: _route_tail(after, v, snapshot.now) for v in after_plans}
    cap = float(snapshot.fleet[vehicle].capacity)
    if cap <= 0:
        raise ValueError("Nonpositive vehicle capacity")
    before_res = _residual(snapshot, vehicle, before_plans[vehicle], insertion)
    after_res = _residual(snapshot, vehicle, after_plans[vehicle], insertion)
    direct_distance = (0.0 if group.pickup == group.delivery else
                       float(snapshot.view.private_data["distances"][(group.pickup, group.delivery)]))
    route_distance = _route_distance(snapshot, vehicle, after_plans[vehicle])
    old_factory_stops = before_plans[vehicle].future
    editable_origin = _editable_origin(snapshot, vehicle)
    reachable = (0.0 if editable_origin == group.pickup else
                 float(snapshot.view.private_data["travel_times"][(editable_origin, group.pickup)]))
    current_load = sum(float(snapshot.items[i].quantity) for i in snapshot.fleet[vehicle].carrying)
    pickup_load = _load_after_group_pickup(snapshot, after_plans[vehicle], group, vehicle)
    raw.update({
        "remaining_work_slots": tails_a[vehicle] / 600.0,
        "finish_extension_slots": (tails_a[vehicle] - tails_b[vehicle]) / 600.0,
        "committed_remaining_slots": _committed_remaining(snapshot, before, vehicle) / 600.0,
        "route_remaining_distance_km": route_distance,
        "route_stop_count": float(len(after_plans[vehicle].future)),
        "assigned_unfinished_order_count": float(_assigned_unfinished(snapshot, after_plans, vehicle)),
        "current_load_fraction": current_load / cap,
        "new_pickup_load_fraction": pickup_load / cap,
        "work_above_fleet_min_slots": (tails_a[vehicle] - min(tails_a.values())) / 600.0,
        "delta_fleet_work_spread_slots": ((max(tails_a.values()) - min(tails_a.values()))
                                           - (max(tails_b.values()) - min(tails_b.values()))) / 600.0,
        "capacity_reserve_loss_fraction": (before_res - after_res) / cap,
        "reachable_origin_to_pickup_slots": reachable / 600.0,
        "distance_over_direct_ratio": float(raw["delta_distance_km"]) / max(direct_distance, 1.0),
        "pickup_factory_visit_count": float(sum(x.factory == group.pickup for x in old_factory_stops)),
        "delivery_factory_visit_count": float(sum(x.factory == group.delivery for x in old_factory_stops)),
    })
    expected = (set(COMMON) | set(S_NAMES) | set(R_NAMES)) - {"nonpositive_delay_option_fraction"}
    if set(raw) != expected:
        raise ValueError(f"40-terminal extractor returned {len(raw)} keys, expected 40; missing={expected-set(raw)}, extra={set(raw)-expected}")
    for key, value in raw.items():
        if isinstance(value, bool) or not math.isfinite(float(value)):
            raise ValueError(f"Missing/nonfinite observed terminal {key}")
    return raw

def _record_terminal_values(job, role, raw):
    for name, value in raw.items():
        key = f"{role}.{name}"
        x = float(value)
        row = job["terminal_values"].setdefault(key, {"count": 0, "zero": 0, "min": None, "max": None})
        row["count"] += 1
        row["zero"] += int(abs(x) <= 1e-12)
        row["min"] = x if row["min"] is None else min(row["min"], x)
        row["max"] = x if row["max"] is None else max(row["max"], x)

def _new_set_accumulator():
    return {"n": 0, "min": {}, "max": {}}

def nonpositive_delay_option_fraction(nonpositive_count, feasible_count):
    """R16: a zero numerator is valid; only an empty feasible set is invalid."""
    numerator = int(nonpositive_count)
    denominator = int(feasible_count)
    if denominator <= 0:
        raise ValueError("R16 requires at least one feasible insertion candidate")
    if numerator < 0 or numerator > denominator:
        raise ValueError("R16 nonpositive-option count is outside the feasible candidate count")
    return numerator / denominator

def _add_to_set_accumulator(acc, values):
    acc["n"] += 1
    for name, value in values.items():
        x = float(value)
        acc["min"][name] = x if name not in acc["min"] else min(acc["min"][name], x)
        acc["max"][name] = x if name not in acc["max"] else max(acc["max"][name], x)

def _record_set_variation(job, role, acc):
    # Keep only streaming min/max values for one local choice set.
    if acc["n"] < 2:
        return
    active = set(COMMON) | (set(S_NAMES) if role == "S" else set(R_NAMES))
    for name in active & set(acc["min"]):
        key = f"{role}.{name}"
        stat = job["candidate_sets"].setdefault(key, {"sets_ge2": 0, "different": 0, "range_sum": 0.0})
        stat["sets_ge2"] += 1
        spread = acc["max"][name] - acc["min"][name]
        stat["different"] += int(spread > 1e-8)
        stat["range_sum"] += spread

def _scaled_role(raw, role, feature_set, capacity):
    full = scale_features(raw, role, feature_set, capacity)
    schema = schema_for(feature_set, role)
    result = {key: full[key] for key in schema}
    if set(result) != set(schema):
        raise ValueError(f"Wrong role schema at score: {role}/{feature_set}")
    return result

def make_candidate_source(e04, gp, feature_set, job):
    insertion = e04.insertion
    original_candidates = insertion.candidates

    def generate(snapshot, plans, group, admitted, before, stats, **options):
        if any(float(o.release_date) > float(snapshot.now) for o in snapshot.objects.values()):
            raise ValueError("Unreleased order visible in decision snapshot")
        ids = frozenset(admitted | set(group.items))
        finalists, s_sets, r16_counts = {}, defaultdict(_new_set_accumulator), defaultdict(lambda: [0, 0])
        r_rows = []
        before_tails = {v: _route_tail(before, v, snapshot.now) for v in plans}
        for candidate in original_candidates(snapshot, plans, group, admitted, before, stats, **options):
            started = time.perf_counter()
            vehicle = candidate.vehicle
            route = candidate.plans[vehicle]
            merged = e04.coalesce(route.future)
            after_plans, after = candidate.plans, candidate.metrics
            if len(merged) != len(route.future):
                route = replace(route, future=merged)
                after_plans = {**candidate.plans, vehicle: route}
                snapshot.check(after_plans, ids)
                after = snapshot.metrics(after_plans, ids, profile=stats)
                candidate = replace(candidate, plans=after_plans, features=insertion.extract_features(
                    snapshot, before, after, group, vehicle, route), metrics=after)
            raw = _raw_features(snapshot, plans, after_plans, group, vehicle, admitted, before, after, insertion)
            r16_counts[vehicle][1] += 1
            if float(raw["delta_tardiness_seconds"]) <= 1e-9:
                r16_counts[vehicle][0] += 1
            svalues = _scaled_role(raw, "S", feature_set, snapshot.fleet[vehicle].capacity)
            with role_scope(feature_set, "S", gp):
                score = job["seq_ranker"](svalues, len(snapshot.fleet))
            if not math.isfinite(float(score)):
                raise ValueError("Nonfinite Sequencing score")
            job["seq_evaluations"] += 1
            job["candidates"] += 1
            sraw = {name: raw[name] for name in schema_for(feature_set, "S")}
            _record_terminal_values(job, "S", sraw)
            _add_to_set_accumulator(s_sets[vehicle], sraw)
            tie = (score, *candidate.tie_key)
            if vehicle not in finalists or tie < finalists[vehicle][0]:
                finalists[vehicle] = (tie, candidate, raw)
            job["feature_extraction_seconds"] += time.perf_counter() - started
        for vehicle, (_, candidate, raw0) in finalists.items():
            raw = dict(raw0)
            nonpositive_count, feasible_count = r16_counts[vehicle]
            raw["nonpositive_delay_option_fraction"] = nonpositive_delay_option_fraction(
                nonpositive_count, feasible_count)
            rvalues = _scaled_role(raw, "R", feature_set, snapshot.fleet[vehicle].capacity)
            scored = replace(candidate, features=rvalues)
            job["routing_evaluations"] += 1
            rraw = {name: raw[name] for name in schema_for(feature_set, "R")}
            _record_terminal_values(job, "R", rraw)
            r_rows.append(rraw)
            yield scored
        for vehicle, acc in s_sets.items():
            _record_set_variation(job, "S", acc)
        r_acc = _new_set_accumulator()
        for row in r_rows:
            _add_to_set_accumulator(r_acc, row)
        _record_set_variation(job, "R", r_acc)

    return generate

def new_job(feature_set, gp, seq_ranker):
    return {"feature_set": feature_set, "seq_ranker": seq_ranker,
            "seq_evaluations": 0, "routing_evaluations": 0, "candidates": 0,
            "feature_extraction_seconds": 0.0, "terminal_values": {},
            "candidate_sets": {}, "s_input_marshal_seconds": 0.0,
            "native_s_batch_call_seconds": 0.0, "r_feature_projection_seconds": 0.0,
            "r_feature_scale_seconds": 0.0}

def random_tree_for_role(gp, rng, depth, full, role, feature_set):
    schema = schema_for(feature_set, role)
    groups = S_ROLE_GROUPS if role == "S" else R_ROLE_GROUPS
    def leaf_feature():
        if feature_set != "F7":
            return rng.choice(schema)
        valid = [(name, tuple(x for x in values if x in schema))
                 for name, values in groups]
        valid = [(name, values) for name, values in valid if values]
        group_name, values = rng.choice(valid)
        return rng.choice(values)
    if depth == 0 or (not full and rng.random() < .35):
        if rng.random() < .8:
            return gp.Node("feature", leaf_feature())
        return gp.Node("const", round(rng.uniform(-2, 2), 3))
    return gp.Node(rng.choice(gp.PRIMITIVES), args=(
        random_tree_for_role(gp, rng, depth-1, full, role, feature_set),
        random_tree_for_role(gp, rng, depth-1, full, role, feature_set)))

def install_gp_adapter(e04, feature_set):
    gp = e04.gp
    original_ranker = gp.TreeRanker
    base_save, base_load, base_random_tree = gp.save_tree, gp.load_tree, gp.random_tree
    gp.FEATURE_UNITS.update(FEATURE_UNITS)
    gp.FEATURES = tuple(dict.fromkeys((*COMMON, *S_NAMES, *R_NAMES)))
    gp.NUMERIC_POLICY = dict(gp.NUMERIC_POLICY)
    e04.insertion.FEATURE_UNITS.update(FEATURE_UNITS)
    e04.LIMITS = gp.Limits(8, 511)
    state = {"feature_set": feature_set, "role_queue": [], "serial_role": "R", "active_role": "S"}

    class RoleTreeRanker(original_ranker):
        def __init__(self, tree, role=None):
            if role is None:
                if not state["role_queue"]:
                    raise RuntimeError("Role ranker queue exhausted")
                role = state["role_queue"].pop(0)
            self.role = role
            self.schema = schema_for(state["feature_set"], role)
            with role_scope(state["feature_set"], role, gp):
                super().__init__(tree)
        def __call__(self, features, vehicle_num=None):
            if set(features) != set(self.schema):
                raise ValueError(f"{self.role} TreeRanker feature schema mismatch")
            with role_scope(state["feature_set"], self.role, gp):
                return super().__call__(features, vehicle_num)

    def save_role(path, tree, training=None, limits=None):
        role = state["serial_role"]
        lim = limits or e04.LIMITS
        nodes, depth = validate_tree(tree, role, state["feature_set"], gp, lim)
        value = dict(format=gp.FORMAT, role=role, tree=tree.data(), expression=tree.text(),
                     tree_sha256=tree_hash(tree, role, state["feature_set"], gp),
                     primitives=list(gp.PRIMITIVES),
                     features=[{"name": f, "unit": effective_units(state["feature_set"], role)[f]}
                               for f in schema_for(state["feature_set"], role)],
                     numeric_policy=gp.NUMERIC_POLICY, limits=vars(lim), nodes=nodes, depth=depth,
                     training=training or {})
        with Path(path).open("x", encoding="utf-8", newline="") as h:
            json.dump(value, h, ensure_ascii=False, indent=2, allow_nan=False)
        return value

    def load_role(path):
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
        role = state["serial_role"]
        schema = schema_for(state["feature_set"], role)
        if payload.get("role") != role or payload.get("format") != gp.FORMAT:
            raise ValueError("Saved tree role/format mismatch")
        if payload.get("primitives") != list(gp.PRIMITIVES) or payload.get("numeric_policy") != gp.NUMERIC_POLICY:
            raise ValueError("Saved tree primitive/numeric policy mismatch")
        units = effective_units(state["feature_set"], role)
        if payload.get("features") != [{"name": f, "unit": units[f]} for f in schema]:
            raise ValueError("Saved tree feature schema mismatch")
        lim = gp.Limits(**payload["limits"])
        tree = gp.parse_node(payload["tree"])
        nodes, depth = validate_tree(tree, role, state["feature_set"], gp, lim)
        if (nodes, depth, tree_hash(tree, role, state["feature_set"], gp)) != (
                payload.get("nodes"), payload.get("depth"), payload.get("tree_sha256")):
            raise ValueError("Saved tree AST/hash/shape mismatch")
        return tree, payload

    def random_tree(rng, depth=3, full=False):
        return random_tree_for_role(gp, rng, depth, full, state["active_role"], state["feature_set"])

    gp.TreeRanker = RoleTreeRanker
    gp.save_tree = save_role
    gp.load_tree = load_role
    gp.random_tree = random_tree
    return state, {"ranker": original_ranker, "save": base_save, "load": base_load,
                   "random_tree": base_random_tree}

