"""Read-only completeness checks for a derived GP2T ledger."""

def check(db, run_id, context_hash, generations=10, population=100):
    row = db.execute("SELECT status,next_generation FROM runs WHERE run_id=?", (run_id,)).fetchone()
    if row != ("COMPLETE", generations):
        raise RuntimeError("Generation checkpoint incomplete")
    positions = db.execute("""SELECT p.generation,p.position,p.eval_key,e.context_hash,e.result_z
        FROM positions p LEFT JOIN evaluations e ON e.eval_key=p.eval_key
        WHERE p.run_id=?""", (run_id,)).fetchall()
    expected = {(g, i) for g in range(generations) for i in range(population)}
    if {(g, i) for g, i, *_ in positions} != expected or len(positions) != len(expected):
        raise RuntimeError("Position ledger incomplete")
    if any(not key or context != context_hash or result is None for _, _, key, context, result in positions):
        raise RuntimeError("Evaluation missing or wrong context")
    unresolved = db.execute("""SELECT COUNT(DISTINCT c.eval_key) FROM rollout_calls c
        LEFT JOIN evaluations e ON e.eval_key=c.eval_key AND e.context_hash=?
        WHERE c.run_id=? AND c.status='FAIL' AND e.eval_key IS NULL""",
        (context_hash, run_id)).fetchone()[0]
    if unresolved:
        raise RuntimeError(f"{unresolved} failed rollout evaluation(s) remain unresolved")
    historical = db.execute("SELECT COUNT(*) FROM rollout_calls WHERE run_id=? AND status='FAIL'", (run_id,)).fetchone()[0]
    return {"positions": len(positions), "historical_failures": historical, "unresolved_failures": 0}
