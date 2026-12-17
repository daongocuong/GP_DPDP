"""Streaming adapter for existing independent audit, no checks removed."""
import inspect

def install():
    import dpdp_v3_independent_audit as mod
    import e04_support as e04
    src=inspect.getsource(mod.audit)
    def replace(a,b):
        nonlocal src
        assert src.count(a)==1,a
        src=src.replace(a,b)
    replace("    try:\n        receipt", "    handle=None\n    try:\n        receipt")
    replace("        with open_decision_trace(trace) as handle:\n            lines = [json.loads(line) for line in handle]\n        if not lines or lines[0] != dict(kind='header',schema=SCHEMA): raise MissingEvidence('unsupported or missing trace schema')\n        events=lines[1:]; need(bool(events),'NO_DECISIONS')", "        handle=open_decision_trace(trace)\n        header=next(handle,None)\n        if header is None or json.loads(header) != dict(kind='header',schema=SCHEMA): raise MissingEvidence('unsupported or missing trace schema')\n        pending_line=next(handle,None); need(pending_line is not None,'NO_DECISIONS')")
    replace("                need(position<len(events),'MISSING_DECISION_TRACE'); event=events[position]", "                need(pending_line is not None,'MISSING_DECISION_TRACE'); event=json.loads(pending_line)\n                pending_line=next(handle,None)")
    replace("        need(position==len(events),'EXTRA_DECISION_TRACE')","        need(pending_line is None,'EXTRA_DECISION_TRACE')")
    src += "\n    finally:\n        if handle is not None: handle.close()\n"
    exec(compile(src,'<streaming_independent_audit>','exec'),mod.__dict__)
    e04.audit=mod.audit
