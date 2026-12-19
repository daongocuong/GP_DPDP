"""Experimental hooks. The canonical runner and its binaries stay on disk unchanged."""
import math
import sys
from dataclasses import replace
from pathlib import Path
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parent/'native'))

def counts(before, after, deadlines, new):
    return sum(arrival > deadlines[order] and
               (order == new or (order in before and before[order] <= deadlines[order]))
               for order, arrival in after.items())

def install(runner, variant):
    import speed
    e = runner._E04
    core = runner.core
    source = core.make_candidate_source
    native_s = variant in ('E3','E4')
    r_mode = variant in ('E1','E2','E4')
    evidence = dict(s_candidates_checked=0,s_groups_checked=0,r_finalists_checked=0,parity_seconds=0.)
    active = {}
    if native_s:
        import deadline_batch
        original_graph = speed.prepare_graph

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
                snap, plans, group, admitted, before, deadlines, job = active['context']
                fleet = list(plans)
                accepted = frozenset(admitted | set(group.items))
                python_winners = {}
                for vi,p,d,raw,added,native_score in result[-1]:
                    vehicle = fleet[vi]
                    plan = plans[vehicle]
                    pickup = e.insertion.Visit(group.pickup,pickups=group.items)
                    delivery = e.insertion.Visit(group.delivery,deliveries=group.items[::-1])
                    route = plan.future
                    merged = e.coalesce(route[:p]+(pickup,)+route[p:d-1]+(delivery,)+route[d-1:])
                    trial = {**plans,vehicle:replace(plan,future=merged)}
                    forecast = snap.metrics(trial,accepted)['latest']
                    priority = counts(before['latest'],forecast,deadlines,group.order)
                    features = core.scale_features(dict(zip(speed.S,raw)), 'S','F4',snap.fleet[vehicle].capacity)
                    with core.role_scope('F4','S',e.gp):
                        # Instantiate an isolated ranker so the parity probe does not affect live statistics.
                        ranker = e.gp.TreeRanker(job['seq_ranker'].tree,role='S')
                        score = ranker(features,len(fleet))
                    if priority != added or not math.isclose(score,native_score,rel_tol=1e-12,abs_tol=1e-10):
                        raise ValueError((group.order, vehicle,p,d,priority,added,score,native_score))
                    key=(priority,score,p,d)
                    if vi not in python_winners or key < python_winners[vi]:
                        python_winners[vi]=key
                    evidence['s_candidates_checked']+=1
                if {v:k[2:] for v,k in python_winners.items()}!={v:(p,d) for v,p,d,*_ in result[0]}:
                    raise ValueError(f'Native and Python S winners differ for {group.order}')
                evidence['s_groups_checked']+=1
                evidence['parity_seconds']+=perf_counter()-started
                return result[:-1]

        def prepare(snap):
            # Reuse the original graph argument construction through a scoped constructor.
            batch_module=speed.f4batch
            class Bridge:
                Graph=deadline_batch.Graph
            speed.f4batch=Bridge
            try:
                graph,index=original_graph(snap)
            finally:
                speed.f4batch=batch_module
            return CheckedGraph(graph),index
        speed.prepare_graph=prepare

    def make_source(e04,gp,feature_set,job):
        generate=source(e04,gp,feature_set,job)
        def choose(snap,plans,group,admitted,before,stats,**kwargs):
            due={item.order:item.due for item in snap.items.values()}
            active['context']=(snap,plans,group,admitted,before,due,job)
            candidates=list(generate(snap,plans,group,admitted,before,stats,**kwargs))
            if not r_mode or not candidates:
                yield from candidates
                return
            ranks=[]
            options=[]
            for c in candidates:
                after=c.metrics['latest']
                added=counts(before['latest'],after,due,group.order)
                priority=int(after[group.order]>due[group.order]) if variant=='E1' else added
                ranks.append(priority)
                options.append(dict(vehicle=c.vehicle,pickup_index=c.pickup_index,
                                    delivery_index=c.delivery_index,priority=priority,
                                    new_arrival_s=after[group.order],added_late=added))
                evidence['r_finalists_checked']+=1
                active['priorities'][(snap.now,group.order,group.index,c.vehicle,c.pickup_index,c.delivery_index)]=priority
            active["R_options"].append(dict(time=snap.now,order=group.order,group=group.index,options=options))
            best=min(ranks)
            for c,p in zip(candidates,ranks):
                if p==best:
                    yield c
        return choose
    active['priorities']={}
    active['R_options']=[]
    core.make_candidate_source=make_source
    return evidence,active['priorities'],active['R_options']


