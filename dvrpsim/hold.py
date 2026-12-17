"""Experimental fixed-route tail. Never used in strict speed or NEW10 mode."""
import inspect, time
from collections import deque
import orjson

def replay_extension(e04):
    # Start from the pinned independent audit and keep its physical event checks.
    import dpdp_v3_independent_audit as mod
    src=inspect.getsource(mod)
    src=src[src.index("def audit("):]
    def edit(old,new):
        nonlocal src
        if src.count(old)!=1:raise RuntimeError("Unsupported replay source: "+old)
        src=src.replace(old,new)
    edit("    try:\n        receipt","    handle=None\n    hold_count=0\n    held=None\n    try:\n        receipt")
    start=src.index('        with open_decision_trace')
    end=src.index('        items,demands',start)
    src=src[:start]+"""        handle=open_decision_trace(trace)
        header=next(handle,None)
        if header is None or json.loads(header)!=dict(kind='header',schema=SCHEMA): raise MissingEvidence('trace schema')
        pending_line=next(handle,None)
        need(pending_line is not None,'NO_DECISIONS')
"""+src[end:]
    edit("                need(position<len(events),'MISSING_DECISION_TRACE'); event=events[position]", """                need(pending_line is not None,'MISSING_DECISION_TRACE')
                event=orjson.loads(pending_line)
                pending_line=next(handle,None)
                if event.get('kind')=='hold':
                    need(policy=='gp' and event==dict(kind='hold',time=now),'INVALID_HOLD')
                    if held is None:
                        need(position>0 and not pending_prior and requested==accepted==set(items),'UNCOMMITTED_HOLD')
                        held={}
                        for v in vehicles:
                            ops=deque()
                            for z in ([current_ops[v]] if current_ops[v] is not None else [])+expected_routes[v]:
                                ops.extend((i,'delivered') for i in z['deliveries'] if i not in delivered)
                                ops.extend((i,'picked up') for i in z['pickups'] if i not in picked)
                            held[v]=ops
                    position+=1
                    hold_count+=1
                    continue
                need(held is None,'CHANGE_AFTER_HOLD')""")
    edit("                spec=items[item]\n                if op=='picked up':","""                if held is not None:
                    need(held[vehicle] and held[vehicle].popleft()==(item,op),'HELD_OPERATION_MISMATCH')
                    need(current_ops[vehicle] and item in current_ops[vehicle]['pickups' if op=='picked up' else 'deliveries'],'HELD_STOP_MISMATCH')
                spec=items[item]
                if op=='picked up':""")
    edit("        need(position==len(events),'EXTRA_DECISION_TRACE')","""        need(pending_line is None,'EXTRA_DECISION_TRACE')
        if held is not None:need(not any(held.values()) and not any(expected_routes.values()),'INCOMPLETE_HOLD')""")
    edit("return dict(status='PASS',decisions=position","return dict(status='PASS',hold_count=hold_count,decisions=position")
    env=dict(vars(mod),orjson=orjson,deque=deque)
    exec(compile(src+"\n    finally:\n        if handle is not None:handle.close()\n",'<hold-replay>','exec'),env)
    e04.audit=env['audit']

def install(e04,enabled=None):
    replay_extension(e04)
    cls=e04.runner.RunModel
    normal=cls.routing_callback
    def routing(self):
        if enabled is not None and not enabled():return normal(self)
        if not getattr(self,'_frozen',False):
            raw=normal(self)
            ledger=self.commitment_contract
            if (self.mode=='gp' and self.all_orders_are_requested.processed and
                not self.policy.decisions[-1]['deferred'] and not ledger.history[-1]['states']['pending']
                and len(ledger.promised)==len(self.orders)):
                self._frozen=True
                self._hold_size=len(self.orders)
            return raw
        t=time.perf_counter()
        if len(self.orders)!=self._hold_size or not self.all_orders_are_requested.processed:
            raise RuntimeError('new request after final allocation')
        # No new decision: retain exact Visit objects and restart idle vehicles
        # with work, just as normal enforcement would after predeparture interruption.
        vehicles={v.id:dict(current_visit=None,next_visits=None) for v in self.vehicles if v.is_idle and v.has_next_visit}
        now=self.env.now
        self.policy.decisions.append(dict(simulation_seconds=now,chosen=[],deferred=[]))
        with self.audit_trace_writer.path.open('ab') as f:
            f.write(orjson.dumps(dict(kind='hold',time=now),option=orjson.OPT_APPEND_NEWLINE))
        self.decision_times.append(dict(simulation_seconds=now,wall_seconds=time.perf_counter()-t,hold=True))
        return dict(orders={},vehicles=vehicles)
    cls.routing_callback=routing
