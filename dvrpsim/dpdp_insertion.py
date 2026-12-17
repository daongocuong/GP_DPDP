"""Pair-insertion machinery, groups, candidates and features for GP.

No GP implementation. Never read private_data['orders'] or future requests.
No visit merging: every inserted visit incurs the simulator's full docking time.
Old visits/operations/assignments and the first announced destination stay fixed.
"""
from collections import Counter, defaultdict
from dataclasses import dataclass, field, replace
from decimal import Decimal
from time import perf_counter
from types import SimpleNamespace
import math

from dvrpsim import Visit as SimulatorVisit
from dpdp_feasibility import Item, Visit, VehicleState, Plan, Infeasible, ValidationBatch, validate
from dpdp_schedule import predict_fixed_routes

FEATURE_UNITS = dict(delta_distance_km='km, all vehicles',
                     delta_tardiness_seconds='seconds, original orders, all vehicles',
                     delta_waiting_seconds='vehicle-seconds, all vehicles',
                     new_order_slack_seconds='seconds, due minus latest admitted original-order arrival',
                     min_residual_capacity='standard-pallet quantity, selected vehicle remaining route')


@dataclass(frozen=True)
class Group:
    order: str
    index: int
    items: tuple
    pickup: str
    delivery: str
    due: float
    release: float


# Ghi chú: Nhóm item theo đơn gốc, ưu tiên hạn giao sớm và chia lô vừa sức chứa; không chia nhỏ một item.
def split_observed_orders(orders, capacity):
    """EDD/release/order ID; decreasing quantity then item ID; next-fit groups.

    Fit orders remain a single batch. Items are never divided. This exact
    function is part of the future shared candidate-generation interface.
    """
    by_order = defaultdict(list)
    for o in orders:
        by_order[o.original_id].append(o)
    result = []
    for order, entries in sorted(by_order.items(), key=lambda pair: (
            min(o.due_date for o in pair[1]), min(o.release_date for o in pair[1]), pair[0])):
        entries = sorted(entries, key=lambda o: (-o.quantity, o.id))
        if len({(o.pickup_location.id, o.delivery_location.id, o.due_date, o.release_date) for o in entries}) != 1:
            raise ValueError(f'inconsistent original order {order}')
        groups, current, load = [], [], Decimal(0)
        for o in entries:
            q = Decimal(str(o.quantity))
            if not q.is_finite() or q <= 0 or q > Decimal(str(capacity)):
                raise ValueError(f'indivisible item {o.id}: quantity {q} cannot fit capacity {capacity}')
            if load + q > Decimal(str(capacity)):
                groups.append(tuple(current))
                current, load = [], Decimal(0)
            current.append(o.id)
            load += q
        if current:
            groups.append(tuple(current))
        first = entries[0]
        result.extend(Group(order, i, ids, first.pickup_location.id, first.delivery_location.id,
                            first.due_date, first.release_date) for i, ids in enumerate(groups))
    return result


@dataclass
class Snapshot:
    now: float
    objects: dict
    items: dict
    demands: dict
    delivered: set
    fleet: dict
    plans: dict
    view: object
    origin: dict
    _candidate_ids: frozenset | None = field(default=None, init=False, repr=False, compare=False)
    _candidate_validation: ValidationBatch | None = field(
        default=None, init=False, repr=False, compare=False)

    # Ghi chú: Chụp các đơn đã release, tải xe và tuyến hiện tại; giữ destination/ETA đã công bố để thử phương án an toàn.
    @classmethod
    def observe(cls, model):
        # model.orders contains only requests actually released by order_provider.
        objects = {o.id: o for o in model.orders}
        items = {o.id: Item(o.original_id, o.quantity, o.pickup_location.id,
                            o.delivery_location.id, o.due_date) for o in objects.values()}
        demands = defaultdict(Decimal)
        for o in objects.values():
            demands[o.original_id] += Decimal(str(o.quantity))
        delivered = {o.id for o in objects.values() if o.is_delivered}
        original_rows = predict_fixed_routes(model)
        fleet, plans, proxies, origins = {}, {}, [], {}
        locations = {loc.id: loc for loc in model.locations}

        # Ghi chú: Đổi visit của simulator sang Visit dùng trong bộ kiểm tra khả thi.
        def convert(v, arrival=None):
            return Visit(v.location.id, tuple(o.id for o in v.delivery_list),
                         tuple(o.id for o in v.pickup_list), arrival)

        for v in model.vehicles:
            current = convert(v.current_visit) if v.is_at_location else None
            future = tuple(convert(node) for node in v.next_visits)
            destination = None
            if future:
                if v.is_at_location:
                    # Announced next-arrival ETA from the verified predictor;
                    # skip the current row when current service is unfinished.
                    index = 1 if v.current_visit.service_finish_time is None else 0
                    arrival = original_rows[v.id][index]['arrival']
                else:
                    a, b = v.previous_location.id, v.next_location.id
                    arrival = v.previous_visit.departure_time + (0 if a == b else model.private_data['travel_times'][a, b])
                future = (replace(future[0], arrival=arrival),) + future[1:]
                destination = future[0]
            fleet[v.id] = VehicleState(v.capacity, tuple(o.id for o in v.carrying_orders), current,
                                       bool(current and v.current_visit.service_start_time is not None), destination)
            plans[v.id] = Plan(current, future)
            origins[v.id] = v.current_location.id if v.is_at_location else v.previous_location.id
            proxies.append(SimpleNamespace(id=v.id, capacity=v.capacity,
                         is_at_location=v.is_at_location, current_visit=v.current_visit,
                         previous_visit=v.previous_visit, has_next_visit=bool(future), next_visits=[]))
        static = {k: model.private_data[k] for k in ('docking_time', 'loading_time', 'unloading_time',
                                                    'travel_times', 'distances')}
        view = SimpleNamespace(env=SimpleNamespace(now=model.env.now), vehicles=proxies,
                               locations=list(locations.values()), private_data=static)
        view.location_by_id = locations
        return cls(model.env.now, objects, items, dict(demands), delivered, fleet, plans, view, origins)

    # Ghi chú: Thu thập item đã giao, đang trên xe hoặc xuất hiện trong kế hoạch để xác định phạm vi phải phục vụ.
    def admitted(self, plans):
        ids = set(self.delivered)
        for state in self.fleet.values():
            ids.update(state.carrying)
        for plan in plans.values():
            for visit in ((plan.current,) if plan.current else ()) + plan.future:
                ids.update(visit.pickups)
                ids.update(visit.deliveries)
        return ids

    # Ghi chú: Kiểm tra toàn đội xe đối với tập item admitted; dùng tổng nhu cầu đơn gốc để kiểm quy tắc chia lô.
    def check(self, plans, admitted, profile=None):
        # Candidate enumeration reuses one immutable item set for a whole batch.
        # Mutable sets used for the baseline and final guard get fresh checks.
        if isinstance(admitted, frozenset):
            if admitted is not self._candidate_ids:
                self._candidate_validation = ValidationBatch(
                    {i: self.items[i] for i in admitted}, self.fleet,
                    self.delivered & admitted, self.demands)
                self._candidate_ids = admitted
            return self._candidate_validation.check(plans, profile)
        validate({i: self.items[i] for i in admitted}, self.fleet, plans,
                 self.delivered & admitted, order_demands=self.demands, profile=profile)

    # Ghi chú: Tạo các xe đại diện với tuyến thử và dự báo lịch; không thực thi tuyến thử trên xe thật.
    def forecast(self, plans):
        proxies = []
        for base in self.view.vehicles:
            visits = []
            for node in plans[base.id].future:
                visit = SimulatorVisit()
                visit.location = self.view.location_by_id[node.factory]
                visit.pickup_list = [self.objects[i] for i in node.pickups]
                visit.delivery_list = [self.objects[i] for i in node.deliveries]
                visits.append(visit)
            proxies.append(SimpleNamespace(**{**vars(base), 'next_visits': visits, 'has_next_visit': bool(visits)}))
        return predict_fixed_routes(SimpleNamespace(**{**vars(self.view), 'vehicles': proxies}))

    # Ghi chú: Tính quãng đường còn lại, thời gian chờ và giao trễ của kế hoạch; giao trễ đơn gốc lấy item đến muộn nhất.
    def metrics(self, plans, admitted, profile=None):
        started = perf_counter()
        rows = self.forecast(plans)
        if profile is not None:
            profile['schedule_prediction_seconds'] = profile.get('schedule_prediction_seconds', 0.0) + perf_counter()-started
        accounting_started = perf_counter()
        completion = {i: self.objects[i].delivery_time for i in self.delivered & admitted}
        waiting = 0
        for schedule in rows.values():
            for row in schedule:
                completion.update(row['completion'])
                waiting += row['waiting']
        missing = admitted - set(completion)
        if missing:
            raise ValueError(f'forecast missing completion: {sorted(missing)}')
        latest, due = {}, {}
        for i in admitted:
            order = self.items[i].order
            latest[order] = max(latest.get(order, float('-inf')), completion[i])
            due[order] = self.items[i].due
        tardiness = sum(max(0, t - due[o]) for o, t in latest.items())
        distance = 0
        for vehicle, plan in plans.items():
            origin = self.origin[vehicle]
            for node in plan.future:
                distance += 0 if origin == node.factory else self.view.private_data['distances'][origin, node.factory]
                origin = node.factory
        if profile is not None:
            profile['metric_accounting_seconds'] = profile.get('metric_accounting_seconds', 0.0) + perf_counter()-accounting_started
        return dict(distance=distance, tardiness=tardiness, waiting=waiting,
                    latest=latest, completion=completion, rows=rows)


# Ghi chú: Duyệt dỡ/nạp trên tuyến để tìm sức chứa còn trống nhỏ nhất của xe.
def min_residual(snapshot, vehicle, plan):
    state = snapshot.fleet[vehicle]
    stack = list(state.carrying)
    # Ghi chú: Tính sức chứa trống tại trạng thái tải đang xét.
    def residual():
        return state.capacity - sum(snapshot.items[i].quantity for i in stack)
    result = residual()
    for is_current, visit in ([(True, plan.current)] if plan.current else []) + [(False, n) for n in plan.future]:
        for i in visit.deliveries:
            if is_current and state.service_started and i in snapshot.delivered:
                continue
            stack.remove(i)
            result = min(result, residual())
        for i in visit.pickups:
            if is_current and state.service_started and (i in state.carrying or i in snapshot.delivered):
                continue
            stack.append(i)
            result = min(result, residual())
    return result


@dataclass
class Candidate:
    vehicle: str
    pickup_index: int
    delivery_index: int
    plans: dict
    features: dict
    metrics: dict

    # Ghi chú: Phá hòa điểm bằng ID xe và vị trí chèn để việc chọn candidate có thứ tự ổn định.
    @property
    def tie_key(self):
        return self.vehicle, self.pickup_index, self.delivery_index


# Ghi chú: Tạo năm đầu vào cho cây GP: chênh lệch distance/tardiness/waiting, slack đơn mới và tải trống nhỏ nhất.
def extract_features(snapshot, before, after, group, vehicle, plan):
    return dict(delta_distance_km=after['distance']-before['distance'],
                delta_tardiness_seconds=after['tardiness']-before['tardiness'],
                delta_waiting_seconds=after['waiting']-before['waiting'],
                new_order_slack_seconds=group.due-after['latest'][group.order],
                min_residual_capacity=min_residual(snapshot, vehicle, plan))


# Ghi chú: Liệt kê cặp vị trí pickup rồi delivery trong phần tuyến được sửa; chỉ dự báo và tạo feature sau khi qua kiểm tra khả thi.
def candidates(snapshot, plans, group, admitted, before, stats, profile_feasibility=True,
              progress_callback=None):
    """Enumerate every pair of separate pickup/delivery visits in mutable suffix.

    Only feasible plans reach forecast/scoring. A witnessed prefix violation
    also rejects later deliveries with exactly the same failing prefix.
    Rejection counters/examples refer to whole-fleet feasibility, not soft lateness.
    """
    # Freeze the item set so candidate checks can share its metadata.
    new_ids = frozenset(admitted | set(group.items))
    pickup = Visit(group.pickup, pickups=group.items)
    # Ghi chú: Đảo thứ tự dỡ so với nạp để nhóm hàng mới tuân thủ LIFO.
    delivery = Visit(group.delivery, deliveries=group.items[::-1])
    for vehicle in sorted(plans):
        old = plans[vehicle].future
        # Ghi chú: Giữ visit đầu đã công bố làm destination; chỉ chèn phía sau vị trí bị khóa.
        start = 1 if snapshot.fleet[vehicle].destination is not None else 0
        for p in range(start, len(old)+1):
            with_pickup = old[:p] + (pickup,) + old[p:]
            prefix_violation = None
            for d in range(p+1, len(old)+2):
                stats['examined'] += 1
                if progress_callback is not None and stats['examined'] % 5000 == 0:
                    progress_callback(stats)
                if prefix_violation is not None:
                    stats['rejected'] += 1
                    stats['reasons'][prefix_violation] += 1
                    continue
                started = perf_counter()
                new = replace(plans[vehicle], future=with_pickup[:d]+(delivery,)+with_pickup[d:])
                trial = {**plans, vehicle: new}
                stats['route_copy_seconds'] = stats.get('route_copy_seconds', 0.0) + perf_counter()-started
                try:
                    started = perf_counter()
                    snapshot.check(trial, new_ids,
                                   profile=stats if profile_feasibility else None)
                except Infeasible as exc:
                    stats['rejected'] += 1
                    stats['reasons'][exc.rule] += 1
                    stats['examples'].setdefault(exc.rule, str(exc))
                    # Only d moves. All vehicles scanned earlier and visits
                    # strictly before d on this vehicle stay identical. A
                    # failure AT delivery may disappear when delivery moves.
                    if exc.vehicle == vehicle and exc.future_index is not None and exc.future_index < d:
                        prefix_violation = exc.rule
                    continue
                finally:
                    stats['feasibility_wall_seconds'] = stats.get('feasibility_wall_seconds', 0) + perf_counter()-started
                started = perf_counter()
                after = snapshot.metrics(trial, new_ids, profile=stats)
                stats['forecast_wall_seconds'] = stats.get('forecast_wall_seconds', 0) + perf_counter()-started
                stats['forecasted'] += 1
                stats['feasible'] = stats.get('feasible', 0) + 1
                started = perf_counter()
                features = extract_features(snapshot, before, after, group, vehicle, new)
                stats['feature_extraction_seconds'] = stats.get('feature_extraction_seconds', 0.0) + perf_counter()-started
                yield Candidate(vehicle, p, d, trial,
                                features, after)


class InsertionPolicy:
    # Ghi chú: Nhận hàm xếp hạng candidate từ bên ngoài và chuẩn bị lịch sử quyết định.
    def __init__(self, score_function, profile_feasibility=True, progress_callback=None):
        if not callable(score_function):
            raise TypeError('GP insertion requires an explicit candidate ranker')
        self.decisions = []
        self.score_function = score_function
        self.profile_feasibility = bool(profile_feasibility)
        self.progress_callback = progress_callback

    # Ghi chú: Lần lượt chèn nhóm hàng vào tuyến, chọn điểm GP nhỏ nhất; nhóm chưa có cách chèn hợp lệ được để lại cho kỳ sau.
    def decide(self, model):
        start_time = perf_counter()
        snapshot_started = perf_counter()
        snap = Snapshot.observe(model)
        plans = snap.plans
        admitted = snap.admitted(plans)
        snap.check(plans, admitted)
        before = snap.metrics(plans, admitted)
        snapshot_wall = perf_counter()-snapshot_started
        stats = dict(simulation_seconds=snap.now, examined=0, rejected=0, forecasted=0,
                     feasible=0, scored=0, reasons=Counter(), examples={}, chosen=[], deferred=[],
                     snapshot_wall_seconds=snapshot_wall,
                     feasibility_profile_enabled=self.profile_feasibility)
        grouping_started = perf_counter()
        groups = split_observed_orders(snap.objects.values(), next(iter(snap.fleet.values())).capacity)
        stats['grouping_seconds'] = perf_counter()-grouping_started
        stats['groups_total'] = len(groups)
        stats['groups_processed'] = 0
        stats['groups_already_admitted'] = 0
        if self.progress_callback is not None:
            self.progress_callback(stats)
        for group in groups:
            intersection = admitted & set(group.items)
            if intersection == set(group.items):
                stats['groups_already_admitted'] += 1
                continue
            if intersection:
                raise ValueError(f'partially assigned canonical group: {group}')
            stats['groups_processed'] += 1
            if self.progress_callback is not None and stats['groups_processed'] % 10 == 0:
                self.progress_callback(stats)
            best = None
            iterator = iter(candidates(snap, plans, group, admitted, before, stats,
                                       profile_feasibility=self.profile_feasibility))
            while True:
                generation_started = perf_counter()
                before_nested = {key: stats.get(key, 0.0) for key in (
                    'feasibility_wall_seconds', 'forecast_wall_seconds', 'route_copy_seconds',
                    'feature_extraction_seconds')}
                try:
                    candidate = next(iterator)
                except StopIteration:
                    elapsed = perf_counter()-generation_started
                    nested = sum(stats.get(key, 0.0)-value for key, value in before_nested.items())
                    stats['candidate_enumeration_seconds'] = stats.get('candidate_enumeration_seconds', 0.0) + max(0.0, elapsed-nested)
                    break
                elapsed = perf_counter()-generation_started
                nested = sum(stats.get(key, 0.0)-value for key, value in before_nested.items())
                stats['candidate_enumeration_seconds'] = stats.get('candidate_enumeration_seconds', 0.0) + max(0.0, elapsed-nested)
                # Ghi chú: Cây GP chỉ nhìn feature của candidate; điểm này dùng xếp hạng, chưa phải J cuối rollout.
                score_started = perf_counter()
                ranking = self.score_function(candidate.features, len(snap.fleet))
                stats['gp_scoring_seconds'] = stats.get('gp_scoring_seconds', 0.0) + perf_counter()-score_started
                stats['scored'] += 1
                if not math.isfinite(ranking):
                    raise ValueError('nonfinite candidate ranking; run invalid')
                key = (ranking, *candidate.tie_key)
                if best is None or key < best[0]:
                    best = key, candidate
            # Ghi chú: Không có phương án khả thi thì trì hoãn nhóm, giữ yêu cầu để xử lý ở kỳ định tuyến sau.
            if best is None:
                reason = dict(order=group.order, group=group.index, items=group.items,
                              message='no feasible insertion; retain request open for next periodic routing',
                              rejection_reasons=dict(stats['reasons']))
                stats['deferred'].append(reason)
                model.log.info(f'GP_DEFER {reason}')
                continue
            key, selected = best
            # Ghi chú: Cập nhật tuyến và mốc metrics sau mỗi nhóm; nhóm kế tiếp được thử trên kế hoạch đã cập nhật.
            plans, before = selected.plans, selected.metrics
            admitted |= set(group.items)
            stats['chosen'].append(dict(order=group.order, group=group.index,
                                        items=group.items, vehicle=selected.vehicle,
                                        pickup_index=selected.pickup_index, delivery_index=selected.delivery_index,
                                        ranking_score=key[0], features=selected.features))
        if self.progress_callback is not None:
            self.progress_callback(stats)
        # Final gate before handing any route to Model._enforce_decision.
        snap.check(plans, admitted, profile=stats if self.profile_feasibility else None)
        decision = {'vehicles': {}, 'orders': {}}
        for vehicle, plan in plans.items():
            decision['vehicles'][vehicle] = dict(current_visit=None, next_visits=[
                dict(location=node.factory, pickup_list=list(node.pickups), delivery_list=list(node.deliveries))
                for node in plan.future])
        for i in sorted(admitted-snap.delivered):
            if not snap.objects[i].is_accepted:
                decision['orders'][i] = {'status': 'accepted'}
        stats.update(wall_seconds=perf_counter()-start_time, admitted_items=len(admitted),
                     observed_items=len(snap.objects), pending_items=sorted(set(snap.items)-admitted))
        stats['route_update_seconds'] = max(0.0, stats['wall_seconds']-stats['snapshot_wall_seconds']
            -stats['grouping_seconds']-stats.get('candidate_enumeration_seconds', 0.0)
            -stats.get('feasibility_wall_seconds', 0.0)-stats.get('forecast_wall_seconds', 0.0)
            -stats.get('route_copy_seconds', 0.0)-stats.get('feature_extraction_seconds', 0.0)
            -stats.get('gp_scoring_seconds', 0.0))
        self.decisions.append(stats)
        return decision
