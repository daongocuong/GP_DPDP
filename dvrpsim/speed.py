"""Batch F4 insertion scoring. Install only after next_adapter.install('new10')."""
from collections.abc import Mapping
from dataclasses import replace
from time import perf_counter
import math
import os
import f4batch
import gp2t_core as core
import audit_linear

S=core.schema_for('F4','S')
R=core.schema_for('F4','R')

class SelectedMetrics(Mapping):
    """Only the routing winner is queried as the next group's baseline."""
    def __init__(self,snapshot,plans,ids):
        self.args=(snapshot,plans,ids)
        self.values_cache=None
    def materialize(self):
        if self.values_cache is None:
            snapshot,plans,ids=self.args
            self.values_cache=snapshot.metrics(plans,ids)
        return self.values_cache
    def __getitem__(self,k):return self.materialize()[k]
    def __iter__(self):return iter(self.materialize())
    def __len__(self):return len(self.materialize())

def postfix(t):
    if t.op=='const':yield -1,float(t.value)
    elif t.op=='feature':yield S.index(t.value),0.
    else:
        for child in t.args:yield from postfix(child)
        yield {'+':-2,'-':-3,'*':-4,'/':-5}[t.op],0.

def prepare_graph(snap):
    locs=list(snap.view.locations)
    idx={x.id:i for i,x in enumerate(locs)}
    pd=snap.view.private_data
    if (pd['docking_time'],pd['unloading_time'],pd['loading_time'])!=(1800,240,240):
        raise ValueError('F4 benchmark service times required')
    def matrix(key):
        table=pd[key]
        return [0. if a==b else table[a,b] for a in idx for b in idx]
    g=f4batch.Graph([x.resource.capacity for x in locs],matrix('travel_times'),matrix('distances'))
    return g,idx

def encode(snap,plans,group,admitted,before,idx,visit_cache=None):
    items=snap.items
    order=group.order
    snap._opt_old={}
    old=dict(core._old_orders(snap,group,admitted))
    active_cur=set()
    for base in snap.view.vehicles:
        if base.is_at_location and base.current_visit.service_finish_time is None:
            active_cur.update(o.id for o in base.current_visit.delivery_list)
    # NEW10 overwrites delivery_time with current-stop arrival during its accounting.
    due=dict(old)
    for i in active_cur:
        if items[i].order!=order:due[items[i].order]=items[i].due
    due[order]=group.due
    orderids={o:j for j,o in enumerate(due)}
    done={}
    for i in snap.delivered-active_cur:
        o=items[i].order
        if o in orderids:done[o]=max(done.get(o,-1.),snap.objects[i].delivery_time)
    latest=before['latest']
    orders=[(d,latest.get(o,-1.),done.get(o,-1.),float(o in old)) for o,d in due.items()]
    nodes=[];starts=[];routes=[];counts=[];loads=[]
    def total(ids):return sum(items[i].quantity for i in ids)
    def node(z):
        if visit_cache is None:
            encoded = (idx[z.factory],total(z.deliveries),total(z.pickups),[orderids[items[i].order] for i in z.deliveries])
        else:
            key = id(z)
            entry = visit_cache.get(key)
            if entry is None:
                entry = (z, idx[z.factory], total(z.deliveries), total(z.pickups),
                         tuple(items[i].order for i in z.deliveries))
                visit_cache[key] = entry
            _, location, unload, load, delivered_orders = entry
            encoded = (location, unload, load, [orderids[order] for order in delivered_orders])
        nodes.append(encoded)
        return len(nodes)-1
    for base in snap.view.vehicles:
        v=base.id;st=snap.fleet[v];plan=plans[v]
        arr=start=0;depart=snap.now;cur=-1
        if base.is_at_location:
            c=base.current_visit
            if c.service_finish_time is not None:mode=3
            else:
                mode=1 if c.service_start_time is not None else 2
                arr=c.arrival_time;start=c.service_start_time or 0;cur=node(plan.current)
        else:mode=4;depart=base.previous_visit.departure_time
        stack=list(st.carrying)
        load=total(stack);loads.append(load)
        assigned={items[i].order for i in stack}
        current=plan.current
        if current:
            for i in current.deliveries:
                if st.service_started and i in snap.delivered:continue
                if stack.pop()!=i:raise ValueError('LIFO at current')
                load-=items[i].quantity
            for i in current.pickups:
                if st.service_started and (i in st.carrying or i in snap.delivered):continue
                stack.append(i);load+=items[i].quantity;assigned.add(items[i].order)
        starts.append((mode,cur,arr,start,depart,idx[snap.origin[v]],loads[-1],load,max(load,loads[-1]),int(st.destination is not None)))
        route=[]
        for z in plan.future:
            for i in z.deliveries:
                if stack.pop()!=i:raise ValueError('LIFO on base route')
            for i in z.pickups:
                stack.append(i);assigned.add(items[i].order)
            route.append(node(z))
        if stack:raise ValueError('unfinished base route')
        routes.append(route)
        assigned.add(order);counts.append(len(assigned))
    qty=total(group.items)
    nodes.append((idx[group.pickup],0.,qty,[]))
    nodes.append((idx[group.delivery],qty,0.,[orderids[order]]))
    return nodes,starts,routes,orders,counts,loads

def make_source(e04,gp,feature_set,job):
    ins=e04.insertion
    if feature_set!='F4':raise ValueError('batch adapter requires F4')
    code=list(postfix(job['seq_ranker'].tree))
    graph=None
    reuse_encoding = os.environ.get('GP2T_FAST2D_ENCODING') == '1'
    visit_cache = {} if reuse_encoding else None
    def generate(snap,plans,group,admitted,before,stats,**options):
        nonlocal graph,idx
        t=perf_counter()
        if _deadline is not None and t>_deadline:
            raise TimeoutError('F4_GUARD_600 simulation exceeded its original event budget')
        if options.get('progress_callback') is not None:raise ValueError('progress callback unavailable in batch mode')
        if snapshot_changed(snap):
            if visit_cache is not None:
                visit_cache.clear()
            if any(o.release_date>snap.now for o in snap.objects.values()):raise ValueError('unreleased order')
            if any(x.quantity not in (1,.5,.25) for x in snap.items.values()):raise ValueError('expected Huawei item sizes')
            if graph is None:graph,idx=prepare_graph(snap)
            if tuple(plans)!=tuple(b.id for b in snap.view.vehicles):raise ValueError('fleet order changed')
            snap._f4_ready=True
        vs=list(plans)
        cap=float(snap.fleet[vs[0]].capacity)
        groupids=set(group.items)
        if not groupids or len(groupids)!=len(group.items) or groupids&admitted:raise ValueError('invalid group')
        if any((snap.items[i].order,snap.items[i].pickup,snap.items[i].delivery)!=(group.order,group.pickup,group.delivery) for i in groupids):
            raise ValueError('invalid item in group')
        if group.order in before['latest'] and snap.demands[group.order]<=cap:raise ValueError('ORDER_SPLIT')
        ids=frozenset(admitted|groupids)
        encode_started=perf_counter()
        nodes,starts,routes,orders,counts,loads=encode(snap,plans,group,admitted,before,idx,visit_cache)
        job['s_input_marshal_seconds']=job.get('s_input_marshal_seconds',0.)+perf_counter()-encode_started
        batch_started=perf_counter()
        winners,n,lifo,capacity,lows,highs,zeros,divs,sats=graph.batch(
            snap.now,cap,nodes,starts,routes,orders,code,before['distance'],before['waiting'],len(nodes)-2,len(nodes)-1)
        job['native_s_batch_call_seconds']=job.get('native_s_batch_call_seconds',0.)+perf_counter()-batch_started
        global last_fast_count
        last_fast_count=graph.accelerated
        stats['examined']+=n+lifo+capacity;stats['rejected']+=lifo+capacity
        stats['reasons']['CAPACITY']+=capacity;stats['reasons']['LIFO']+=lifo
        stats['forecasted']+=n;stats['feasible']+=n
        job['candidates']+=n;job['seq_evaluations']+=n
        sstats=job['seq_ranker'].stats
        sstats['evaluations']+=n;sstats['protected_divisions']+=divs;sstats['saturations']+=sats
        if n:
            for key,lo,hi,z in zip(S,lows,highs,zeros):
                row=job['terminal_values'].setdefault('S.'+key,dict(count=0,zero=0,min=lo,max=hi))
                row['count']+=n;row['zero']+=z;row['min']=min(lo,row['min']);row['max']=max(hi,row['max'])
        pickup=ins.Visit(group.pickup,pickups=group.items)
        delivery=ins.Visit(group.delivery,deliveries=group.items[::-1])
        racc=core._new_set_accumulator()
        job['feature_extraction_seconds']+=perf_counter()-t
        for j,p,d,raw,tail,km,stops,newload,nv,lo,hi in sorted(winners,key=lambda r:vs[r[0]]):
            v=vs[j];plan=plans[v];old=plan.future
            merged=e04.coalesce(old[:p]+(pickup,)+old[p:d-1]+(delivery,)+old[d-1:])
            if len(merged)!=stops:raise ValueError('coalescing mismatch')
            trial={**plans,v:replace(plan,future=merged)}
            r_feature_started=perf_counter()
            baseline=core._route_tail(before,v,snap.now)
            # R1-R8 are evaluated on the sequencing winner for this vehicle.
            vals=raw[:5]+[tail/600.,(tail-baseline)/600.,core._committed_remaining(snap,before,v)/600.,
                          km,float(stops),float(counts[j]),loads[j]/cap,newload/cap]
            rr=dict(zip(R,vals))
            projection_done=perf_counter()
            scaled=core.scale_features(rr,'R','F4',cap)
            scaled_done=perf_counter()
            job['r_feature_projection_seconds']=job.get('r_feature_projection_seconds',0.)+projection_done-r_feature_started
            job['r_feature_scale_seconds']=job.get('r_feature_scale_seconds',0.)+scaled_done-projection_done
            if nv>=2:core._record_set_variation(job,'S',dict(n=nv,min=dict(zip(S,lo)),max=dict(zip(S,hi))))
            core._record_terminal_values(job,'R',rr)
            core._add_to_set_accumulator(racc,rr)
            job['routing_evaluations']+=1
            yield ins.Candidate(v,p,d,trial,scaled,SelectedMetrics(snap,trial,ids))
        core._record_set_variation(job,'R',racc)
    idx=None
    return generate

def snapshot_changed(snap):
    return not getattr(snap,'_f4_ready',False)

def install():
    core.make_candidate_source=make_source
    audit_linear.install()
    install_epoch()

def fast_trace(self,snapshot,raw,plans):
    """Encode the same v3 fields directly from the frozen dataclasses."""
    import orjson
    items={}
    for item,order in snapshot.objects.items():
        items[item]=dict(original_id=order.original_id,quantity=order.quantity,
            pickup=order.pickup_location.id,delivery=order.delivery_location.id,
            release=order.release_date,due=order.due_date,accepted=order.is_accepted,
            picked=order.is_picked_up,delivered=order.is_delivered,
            pickup_vehicle=order.pickup_vehicle.id if order.pickup_vehicle else None,
            pickup_time=order.pickup_time,delivery_time=order.delivery_time)
    event=dict(kind='decision',time=snapshot.now,items=items,fleet=snapshot.fleet,
               previous_plans=snapshot.plans,published_plans=plans,raw=raw)
    with self.path.open('ab') as out:
        out.write(orjson.dumps(event,option=orjson.OPT_APPEND_NEWLINE))

_deadline=None

def install_epoch():
    from dpdp_v3_trace import TraceWriter
    from dpdp_insertion import InsertionPolicy
    import orjson
    TraceWriter.decision=fast_trace
    original=InsertionPolicy.decide
    def decide(self,model):
        global _deadline
        if hasattr(model,'_speed_guard'):
            started,limit=model._speed_guard
            _deadline=started+limit
        # NEW10 never reoptimizes already-admitted groups. When all requests
        # are accounted for, republish unchanged routes. The original runner
        # guard, commitment validation, independent replay and score still run.
        if (self.progress_callback is not None or not self.decisions or self.decisions[-1]['deferred']
            or any(not o.is_accepted for o in model.orders)):
            return original(self,model)
        t=perf_counter()
        raw={'orders':{},'vehicles':{}}
        seen=set()
        for v in model.vehicles:
            future=[]
            for z in v.next_visits:
                pickups=[o.id for o in z.pickup_list];deliveries=[o.id for o in z.delivery_list]
                seen.update(deliveries)
                future.append(dict(location=z.location.id,pickup_list=pickups,delivery_list=deliveries))
            if v.is_at_location:seen.update(o.id for o in v.current_visit.delivery_list)
            raw['vehicles'][v.id]=dict(current_visit=None,next_visits=future)
        if any(not o.is_delivered and o.id not in seen for o in model.orders):return original(self,model)
        last=self.decisions[-1]
        self.decisions.append(dict(simulation_seconds=model.env.now,examined=0,rejected=0,forecasted=0,feasible=0,scored=0,
            reasons={},examples={},chosen=[],deferred=[],snapshot_wall_seconds=0.,feasibility_profile_enabled=False,
            grouping_seconds=0.,groups_total=last['groups_total'],groups_processed=0,groups_already_admitted=last['groups_total'],
            admitted_items=last['observed_items'],observed_items=last['observed_items'],pending_items=[],
            wall_seconds=perf_counter()-t,route_update_seconds=perf_counter()-t))
        return raw
    InsertionPolicy.decide=decide

last_fast_count=0
