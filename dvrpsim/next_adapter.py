import time
from dataclasses import replace
from decimal import Decimal
import base_adapter
COUNTS=base_adapter.COUNTS

def install(mode):
    if mode not in ('new4','new5','new6','new7','new8','new9','new10'):
        return base_adapter.install(mode)
    base_adapter.install('new3',skip_coalesced_check=(mode in ('new9','new10')))
    import dpdp_insertion as ins, gp2t_core as core, e04_support as e04
    original=ins.candidates
    def candidates(snapshot,plans,group,admitted,before,stats,profile_feasibility=True,progress_callback=None):
        groupids=set(group.items)
        if (groupids & admitted or len(groupids)!=len(group.items) or not groupids
            or any(snapshot.items[i].order==group.order for i in admitted)
            or any(snapshot.items[i].order!=group.order or snapshot.items[i].pickup!=group.pickup or snapshot.items[i].delivery!=group.delivery for i in group.items)
            or progress_callback is not None
            or (mode != "new4" and max(len(p.future) for p in plans.values()) < 24)):
            COUNTS['prefix_fallback']+=1
            yield from original(snapshot,plans,group,admitted,before,stats,profile_feasibility=profile_feasibility,progress_callback=progress_callback);return
        snapshot.check(plans,admitted)
        quantities={i:Decimal(str(snapshot.items[i].quantity)) for i in admitted|groupids}
        qty=sum((quantities[i] for i in group.items),Decimal(0))
        if any(quantities[i]<=0 or not quantities[i].is_finite() for i in group.items) or qty>snapshot.demands[group.order]:raise AssertionError('noncanonical group')
        ids=frozenset(admitted|groupids)
        pickup=ins.Visit(group.pickup,pickups=group.items); delivery=ins.Visit(group.delivery,deliveries=group.items[::-1])
        group_verified=False
        for v in sorted(plans):
            plan=plans[v]; old=plan.future; state=snapshot.fleet[v]; cap=Decimal(str(state.capacity)); L=len(old)
            stack=list(state.carrying); load=sum((quantities[i] for i in stack),Decimal(0))
            def visit(n,current=False):
                nonlocal load
                mind=len(stack);maxl=load
                for i in n.deliveries:
                    if current and state.service_started and i in snapshot.delivered:continue
                    assert stack.pop()==i;load-=quantities[i];mind=min(mind,len(stack))
                for i in n.pickups:
                    if current and state.service_started and (i in state.carrying or i in snapshot.delivered):continue
                    stack.append(i);load+=quantities[i];maxl=max(maxl,load)
                return mind,maxl
            origmax=load
            if plan.current:
                _,m=visit(plan.current,True);origmax=max(origmax,m)
            depth=[len(stack)];loads=[load];mins=[];maxs=[]
            for n in old:
                m,x=visit(n);mins.append(m);maxs.append(x);depth.append(len(stack));loads.append(load)
            assert not stack
            origmax=max([origmax]+maxs)
            start=int(state.destination is not None); verified=False
            def trial_for(p,d):
                wp=old[:p]+(pickup,)+old[p:]; new=replace(plan,future=wp[:d]+(delivery,)+wp[d:]);return {**plans,v:new},new
            def reject(p,d,n,rule):
                if rule not in stats['examples']:
                    tr,_=trial_for(p,d)
                    try:snapshot.check(tr,ids)
                    except ins.Infeasible as ex:
                        if ex.rule!=rule:raise AssertionError(('prefix rule',ex.rule,rule,p,d))
                        stats['examples'][rule]=str(ex)
                    else:raise AssertionError(('prefix false rejection',v,p,d,rule))
                stats['examined']+=n;stats['rejected']+=n;stats['reasons'][rule]+=n;COUNTS['prefix_rejected']+=n
            for p in range(start,L+1):
                if loads[p]+qty>cap:
                    reject(p,p+1,L-p+1,'CAPACITY');continue
                intervalmax=loads[p]
                for q in range(p,L+1):
                    d=q+1
                    if q>p:
                        if mins[q-1]<depth[p]:
                            reject(p,d,L-q+1,'LIFO');break
                        if maxs[q-1]+qty>cap:
                            reject(p,d,L-q+1,'CAPACITY');break
                        intervalmax=max(intervalmax,maxs[q-1])
                    if depth[q]!=depth[p]:
                        reject(p,d,1,'LIFO');continue
                    stats['examined']+=1
                    t=time.perf_counter();trial,new=trial_for(p,d);stats['route_copy_seconds']=stats.get('route_copy_seconds',0)+time.perf_counter()-t
                    if not verified and (mode == "new4" or not group_verified):
                        snapshot.check(trial,ids);verified=True;group_verified=True;COUNTS['prefix_witness']+=1
                    COUNTS['prefix_feasible']+=1
                    # When core will replace the candidate with a coalesced version, raw metrics are never read.
                    merged=e04.coalesce(new.future) if mode in ('new6','new7','new8','new9','new10') else new.future
                    if mode in ('new9','new10'):
                        snapshot._next_merge=(new,merged)
                        snapshot._next_exact_residual=(v,new,merged,cap-max(origmax,intervalmax+qty))
                    if len(merged)!=len(new.future):
                        after=None;features={};COUNTS['skip_raw_forecast']+=1
                    else:
                        t=time.perf_counter();after=snapshot.metrics(trial,ids,profile=stats);stats['forecast_wall_seconds']=stats.get('forecast_wall_seconds',0)+time.perf_counter()-t
                        t=time.perf_counter();features=ins.extract_features(snapshot,before,after,group,v,new);stats['feature_extraction_seconds']=stats.get('feature_extraction_seconds',0)+time.perf_counter()-t
                    stats['forecasted']+=1;stats['feasible']+=1
                    yield ins.Candidate(v,p,d,trial,features,after)
    ins.candidates=candidates
    if mode=='new4':return
    oldmetrics=ins.Snapshot.metrics
    def metrics(self,plans,admitted,profile=None):
        if not isinstance(admitted,frozenset):return oldmetrics(self,plans,admitted,profile)
        t=time.perf_counter();rows=self.forecast(plans)
        if profile is not None:profile['schedule_prediction_seconds']=profile.get('schedule_prediction_seconds',0)+time.perf_counter()-t
        t=time.perf_counter()
        if getattr(self,'_next_ids',None) is not admitted:
            self._next_ids=admitted
            self._next_completed={i:self.objects[i].delivery_time for i in self.delivered & admitted}
            self._next_meta=tuple((i,self.items[i].order,self.items[i].due) for i in admitted)
        completion=self._next_completed.copy();waiting=0
        for schedule in rows.values():
            for row in schedule:
                completion.update(row['completion']);waiting+=row['waiting']
        if len(completion)!=len(admitted) or not admitted<=completion.keys():raise ValueError('forecast missing or unexpected completion')
        latest={};due={}
        for i,order,d in self._next_meta:
            x=completion[i]
            if order not in latest or x>latest[order]:latest[order]=x
            due[order]=d
        tardiness=sum(max(0,t-due[o]) for o,t in latest.items())
        distance=0;dist=self.view.private_data['distances']
        if not hasattr(self,'_next_edges'):self._next_edges={}
        for vehicle,plan in plans.items():
            key=(vehicle,plan)
            edges=self._next_edges.get(key)
            if edges is None:
                origin=self.origin[vehicle];edges=[]
                for node in plan.future:
                    edges.append(0 if origin==node.factory else dist[origin,node.factory]);origin=node.factory
                if len(self._next_edges)>256:self._next_edges.clear()
                self._next_edges[key]=edges
            for edge in edges:distance+=edge
        if profile is not None:profile['metric_accounting_seconds']=profile.get('metric_accounting_seconds',0)+time.perf_counter()-t
        return dict(distance=distance,tardiness=tardiness,waiting=waiting,latest=latest,completion=completion,rows=rows)
    ins.Snapshot.metrics=metrics

    if mode not in ('new6','new7','new8','new9','new10'):return
    oldres=ins.min_residual
    def residual(snapshot,vehicle,plan):
        if not hasattr(snapshot,'_next_half'):
            vals={i:float(x.quantity)*4 for i,x in snapshot.items.items()}
            snapshot._next_half={i:int(x) for i,x in vals.items()} if all(x.is_integer() and abs(x)<2**40 for x in vals.values()) else None
        q=snapshot._next_half;state=snapshot.fleet[vehicle]
        if mode in ('new9','new10') and q is not None:
            c=getattr(snapshot,'_next_exact_residual',None)
            if c is not None and c[0]==vehicle and (c[1] is plan or c[2] is plan.future):
                COUNTS['prefix_residual']+=1;return float(c[3])
        if q is None or not (float(state.capacity)*4).is_integer():return oldres(snapshot,vehicle,plan)
        load=sum(q[i] for i in state.carrying);maximum=load
        for current,visit in ([(True,plan.current)] if plan.current else [])+[(False,n) for n in plan.future]:
            for i in visit.deliveries:
                if current and state.service_started and i in snapshot.delivered:continue
                load-=q[i]
            for i in visit.pickups:
                if current and state.service_started and (i in state.carrying or i in snapshot.delivered):continue
                load+=q[i];maximum=max(maximum,load)
        return state.capacity-maximum/4
    ins.min_residual=residual

    if mode not in ('new7','new8','new9','new10'):return
    import fast_forecast
    oldforecast=ins.Snapshot.forecast
    def forecast(self,plans,compact=False):
        if not hasattr(self,'_fast_context'):
            locs=list(self.view.locations);idx={l.id:i for i,l in enumerate(locs)}
            caps=[l.resource.capacity for l in locs];private=self.view.private_data
            # This map is cached on the static travel dictionary across snapshots.
            global _TRAVEL_KEY,_TRAVEL_INDEX
            key=(id(private['travel_times']),tuple(idx))
            if globals().get('_TRAVEL_KEY')!=key:
                _TRAVEL_KEY=key;_TRAVEL_INDEX={(idx[a],idx[b]):x for (a,b),x in private['travel_times'].items()}
            travel=_TRAVEL_INDEX
            nodecache={};docking=private['docking_time'];ut=private['unloading_time'];lt=private['loading_time']
            def encode(node):
                return (idx[node.factory],node.factory,docking,sum(self.objects[i].quantity*ut for i in node.deliveries),sum(self.objects[i].quantity*lt for i in node.pickups),node.deliveries)
            initial=[];ids=[]
            for base in self.view.vehicles:
                ids.append(base.id)
                if base.is_at_location:
                    cur=base.current_visit
                    if cur.service_finish_time is not None:initial.append((3,None,0,0,idx[cur.location.id],self.now))
                    else:
                        node=(idx[cur.location.id],cur.location.id,docking,sum(o.quantity*ut for o in cur.delivery_list),sum(o.quantity*lt for o in cur.pickup_list),tuple(o.id for o in cur.delivery_list))
                        initial.append((1 if cur.service_start_time is not None else 2,node,cur.arrival_time,cur.service_start_time or 0,0,0))
                else:
                    prev=base.previous_visit;initial.append((4,None,0,0,idx[prev.location.id],prev.departure_time))
            self._fast_context=(ids,initial,caps,travel,nodecache,encode,{})
        ids,initial,caps,travel,nodecache,encode,routecache=self._fast_context
        routes=[]
        for v in ids:
            plan=plans[v];entry=routecache.get(id(plan))
            if entry is None:
                route=[]
                for node in plan.future:
                    desc=nodecache.get(node)
                    if desc is None:desc=encode(node);nodecache[node]=desc
                    route.append(desc)
                if len(routecache)>256:routecache.clear()
                routecache[id(plan)]=(plan,route)
            else:route=entry[1]
            routes.append(route)
        COUNTS['native_forecast']+=1
        return (fast_forecast.compact if compact else fast_forecast.forecast)(routes,initial,ids,self.now,caps,travel)
    ins.Snapshot.forecast=forecast

    if mode not in ('new8','new9','new10'):return
    import inspect
    # F4 accesses only first/current/locked and final leave times. The full
    # predictor remains available for Snapshot.observe and non-F4 use.
    previous_metrics=ins.Snapshot.metrics
    def compact_metrics(self,plans,admitted,profile=None):
        if not isinstance(admitted,frozenset):return previous_metrics(self,plans,admitted,profile)
        t=time.perf_counter();rows,ids=forecast(self,plans,True)
        if profile is not None:profile['schedule_prediction_seconds']=profile.get('schedule_prediction_seconds',0)+time.perf_counter()-t
        t=time.perf_counter()
        if getattr(self,'_compact_ids',None) is not admitted:
            self._compact_ids=admitted
            self._compact_completed={i:self.objects[i].delivery_time for i in self.delivered & admitted}
            self._compact_meta=tuple((i,self.items[i].order,self.items[i].due) for i in admitted)
        completion,latest,tardiness,waiting,brief=fast_forecast.account(rows,ids,self._compact_completed,self._compact_meta)
        if len(completion)!=len(admitted) or not admitted<=completion.keys():raise ValueError('forecast missing or unexpected completion')
        distance=0;dist=self.view.private_data['distances']
        if not hasattr(self,'_compact_edges'):self._compact_edges={}
        for vehicle,plan in plans.items():
            key=(vehicle,id(plan));entry=self._compact_edges.get(key)
            if entry is None:
                origin=self.origin[vehicle];edges=[]
                for node in plan.future:
                    edges.append(0 if origin==node.factory else dist[origin,node.factory]);origin=node.factory
                if len(self._compact_edges)>256:self._compact_edges.clear()
                self._compact_edges[key]=(plan,edges)
            else:edges=entry[1]
            for edge in edges:distance+=edge
        if profile is not None:profile['metric_accounting_seconds']=profile.get('metric_accounting_seconds',0)+time.perf_counter()-t
        return dict(distance=distance,tardiness=tardiness,waiting=waiting,latest=latest,completion=completion,rows=brief)
    ins.Snapshot.metrics=compact_metrics
    core._old_order_statistics=fast_forecast.old_stats
    # Coalescing preserves full operation order (it never merges if the
    # preceding stop has pickups and following stop has deliveries), cannot
    # change item ownership or introduce pickup batches, and preserves the
    # first locked destination's factory and ETA. Final whole-fleet guard stays.
    # A source-level patch is required because NEW3 builds a nested generator.
    # Its synthetic filename cannot be read with inspect; register original
    # function source through a temporary linecache entry instead (below).

    if mode=='new10':
        import streaming_audit
        streaming_audit.install()
