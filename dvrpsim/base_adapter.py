import inspect
from types import SimpleNamespace
from collections import Counter
COUNTS=Counter()
def install(mode, skip_coalesced_check=False):
    import dpdp_insertion as ins, dpdp_schedule as sched, dpdp_feasibility as feas
    if mode=='old': return
    def sub(s,a,b):
        assert s.count(a)==1,a
        return s.replace(a,b)
    s=inspect.getsource(feas._validate)
    s=sub(s,'stack = list(state.carrying)','stack = list(state.carrying)\n        load = sum((quantities[i] for i in stack), Decimal(0))')
    s=sub(s,'stack.pop()\n                        done.add(item)','stack.pop()\n                        load -= quantities[item]\n                        done.add(item)')
    s=sub(s,'load = sum((quantities[i] for i in stack), Decimal(0))\n                            if load > capacity:', 'load += quantities[item]\n                            if load > capacity:')
    exec(compile(s,'<running_load>','exec'),feas.__dict__)
    s=inspect.getsource(sched.predict_fixed_routes)
    s=sub(s,'def predict_fixed_routes(model):','def predict_fixed_routes(model, cache=None):')
    s=sub(s,'ports = {loc.id: [now] * loc.resource.capacity for loc in model.locations}', '''ports = {}
    def port_for(loc):
        p = ports.get(loc.id)
        if p is None:
            p = [now] * loc.resource.capacity
            ports[loc.id] = p
        return p''')
    s=sub(s,"docking = model.private_data['docking_time']\n        unloading = sum(o.quantity * model.private_data['unloading_time'] for o in visit.delivery_list)\n        loading = sum(o.quantity * model.private_data['loading_time'] for o in visit.pickup_list)",'''entry = cache.get(id(visit)) if cache is not None else None
        if entry is None:
            docking = model.private_data['docking_time']
            unloading = sum(o.quantity * model.private_data['unloading_time'] for o in visit.delivery_list)
            loading = sum(o.quantity * model.private_data['loading_time'] for o in visit.pickup_list)
            ids = tuple(o.id for o in visit.delivery_list)
            if cache is not None: cache[id(visit)] = (visit, docking, unloading, loading, ids)
        else:
            _, docking, unloading, loading, ids = entry''')
    s=sub(s,'completion={o.id: arrival for o in visit.delivery_list}', 'completion=dict.fromkeys(ids, arrival)')
    s=sub(s,'port = ports[cur.location.id]', 'port = port_for(cur.location)')
    s=sub(s,'port = ports[visit.location.id]', 'port = port_for(visit.location)')
    exec(compile(s,'<lazy_forecast>','exec'),sched.__dict__)
    ins.predict_fixed_routes=sched.predict_fixed_routes
    def forecast(self,plans):
        if not hasattr(self,'_opt_visits'): self._opt_visits={}; self._opt_service={}
        proxies=[]
        for base in self.view.vehicles:
            visits=[]
            for node in plans[base.id].future:
                visit=self._opt_visits.get(node)
                if visit is None:
                    visit=ins.SimulatorVisit(); visit.location=self.view.location_by_id[node.factory]
                    visit.pickup_list=[self.objects[i] for i in node.pickups]; visit.delivery_list=[self.objects[i] for i in node.deliveries]
                    self._opt_visits[node]=visit
                visits.append(visit)
            proxies.append(SimpleNamespace(**{**vars(base),'next_visits':visits,'has_next_visit':bool(visits)}))
        COUNTS['forecast']+=1
        return sched.predict_fixed_routes(SimpleNamespace(**{**vars(self.view),'vehicles':proxies}),self._opt_service)
    ins.Snapshot.forecast=forecast
    if mode=='safe':return
    oldcheck=ins.Snapshot.check;oldcandidates=ins.candidates
    def candidates(snapshot,plans,group,admitted,before,stats,**options):
        if any(snapshot.items[i].order==group.order for i in admitted) or set(group.items)&set(admitted):
            COUNTS['fallback_group']+=1
            yield from oldcandidates(snapshot,plans,group,admitted,before,stats,**options);return
        oldcheck(snapshot,plans,admitted)
        ctx=(plans,frozenset(admitted|set(group.items)),{},group)
        it=iter(oldcandidates(snapshot,plans,group,admitted,before,stats,**options))
        try:
            while True:
                snapshot._opt_local=ctx
                try:c=next(it)
                except StopIteration:return
                finally:snapshot._opt_local=None
                yield c
        finally:snapshot._opt_local=None;it.close()
    def check(self,plans,admitted,profile=None):
        ctx=getattr(self,'_opt_local',None)
        if ctx is not None and isinstance(admitted,frozenset) and admitted==ctx[1]:
            base,_,batches,group=ctx
            changed=[v for v in base if plans[v] is not base[v]]
            if len(changed)==1:
                v=changed[0]
                if v not in batches:
                    p=base[v];state=self.fleet[v];relevant=set(state.carrying)|set(group.items)
                    for node in ((p.current,) if p.current else ())+p.future:
                        relevant.update(node.pickups);relevant.update(node.deliveries)
                    if not relevant<=admitted:raise AssertionError('unexpected item universe')
                    batches[v]=feas.ValidationBatch({i:self.items[i] for i in relevant},{v:state},self.delivered&relevant,self.demands)
                COUNTS['local_check']+=1
                return batches[v].check({v:plans[v]},profile)
        COUNTS['full_check']+=1
        return oldcheck(self,plans,admitted,profile)
    ins.Snapshot.check=check;ins.candidates=candidates
    if mode not in ('new2','new3'): return
    # Per-group invariant feature cache. The admitted set and expected order
    # sets are fixed within a call to the candidate source. No timing cache.
    import gp2t_core as core
    original_due=core._due_by_original_order;original_old=core._old_orders
    original_raw=core._raw_features
    original_min=ins.min_residual
    def raw(snapshot,before_plans,after_plans,group,vehicle,admitted,before,after,insertion):
        marker=getattr(snapshot,'_opt_feature_marker',None)
        if marker is None or marker[0] is not before or marker[1] is not group:
            snapshot._opt_feature_marker=(before,group)
            snapshot._opt_due={};snapshot._opt_old={};snapshot._opt_residual={}
        return original_raw(snapshot,before_plans,after_plans,group,vehicle,admitted,before,after,insertion)
    def due(snapshot,item_ids,expected_orders):
        key=(frozenset(item_ids),frozenset(expected_orders)); cache=snapshot._opt_due
        if key not in cache:cache[key]=original_due(snapshot,item_ids,expected_orders)
        else:COUNTS['due_cache_hit']+=1
        return cache[key]
    def old_orders(snapshot,group,admitted):
        key=(group.order,frozenset(admitted));cache=snapshot._opt_old
        if key not in cache:cache[key]=original_old(snapshot,group,admitted)
        else:COUNTS['old_orders_cache_hit']+=1
        return cache[key]
    def residual(snapshot,vehicle,plan):
        # Cache only within snapshot/group; plans are frozen dataclasses.
        cache=getattr(snapshot,'_opt_residual',None)
        if cache is None:return original_min(snapshot,vehicle,plan)
        key=(vehicle,plan)
        if key not in cache:cache[key]=original_min(snapshot,vehicle,plan)
        else:COUNTS['residual_cache_hit']+=1
        return cache[key]
    core._raw_features=raw;core._due_by_original_order=due;core._old_orders=old_orders;ins.min_residual=residual
    if mode!='new3':return
    # F4 has C1-C5 + S1-S8 or R1-R8. No C6-C8, S9-S16 or R9-R16.
    # S private features are evaluated on every feasible candidate; R private
    # features only on the per-vehicle S winner, as in the original scoring.
    def sraw(snapshot,plans,candidate,group,admitted,before):
        marker=getattr(snapshot,'_opt_feature_marker',None)
        if marker is None or marker[0] is not before or marker[1] is not group:
            snapshot._opt_feature_marker=(before,group);snapshot._opt_old={};snapshot._opt_residual={};snapshot._opt_due={}
        raw=dict(candidate.features)
        old=core._old_order_statistics(core._old_orders(snapshot,group,admitted),before,candidate.metrics)
        old.pop('_push_by_order');raw.update(old)
        if set(raw)!=set(core.schema_for('F4','S')):raise AssertionError('S schema')
        return raw
    def rraw(snapshot,candidate,group,before):
        v=candidate.vehicle;plan=candidate.plans[v];cap=float(snapshot.fleet[v].capacity)
        if cap<=0:raise ValueError('nonpositive capacity')
        now=snapshot.now;tail=core._route_tail(candidate.metrics,v,now);btail=core._route_tail(before,v,now)
        raw=dict(candidate.features)
        raw.update(remaining_work_slots=tail/600.0,finish_extension_slots=(tail-btail)/600.0,
                   committed_remaining_slots=core._committed_remaining(snapshot,before,v)/600.0,
                   route_remaining_distance_km=core._route_distance(snapshot,v,plan),
                   route_stop_count=float(len(plan.future)),
                   assigned_unfinished_order_count=float(core._assigned_unfinished(snapshot,candidate.plans,v)),
                   current_load_fraction=sum(float(snapshot.items[i].quantity) for i in snapshot.fleet[v].carrying)/cap,
                   new_pickup_load_fraction=core._load_after_group_pickup(snapshot,plan,group,v)/cap)
        if set(raw)!=set(core.schema_for('F4','R')):raise AssertionError('R schema')
        COUNTS['r_only_finalists']+=1
        return raw
    import math
    # Reuse source candidate generator, coalescing, ranking, tie-break and diagnostics.
    s=inspect.getsource(core.make_candidate_source)
    s=sub(s,'    insertion = e04.insertion','    if feature_set != "F4": raise ValueError("new3 requires F4")\n    insertion = e04.insertion')
    s=sub(s,'raw = _raw_features(snapshot, plans, after_plans, group, vehicle, admitted, before, after, insertion)','raw = _opt_sraw(snapshot, plans, candidate, group, admitted, before)')
    s=sub(s,'raw = dict(raw0)','raw = _opt_rraw(snapshot, candidate, group, before)')
    if skip_coalesced_check:
        s=sub(s,'merged = e04.coalesce(route.future)','merged = _opt_merge(snapshot, route)')
        s=sub(s,'                snapshot.check(after_plans, ids)','                # Exact operation-order-preserving coalescence; final whole-fleet check remains.')
        def merge(snapshot,route):
            cached=getattr(snapshot,'_next_merge',None)
            if cached is not None and cached[0] is route:return cached[1]
            return e04_ref.coalesce(route.future)
        import e04_support as e04_ref
        core._opt_merge=merge
    core._opt_sraw=sraw;core._opt_rraw=rraw
    exec(compile(s,'<F4_role_specific_features>','exec'),core.__dict__)
