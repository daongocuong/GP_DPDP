"""Verify exact R scores and time Python versus one binary64-array batch call."""
import argparse
from array import array
import hashlib
import json
import math
from pathlib import Path
import random
import statistics
import struct
import sys
from time import perf_counter


ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "dvrpsim"))
sys.path.insert(0, str(ROOT / "dvrpsim" / "src"))

import dpdp_gp as gp
import gp2t_core as core


def bits(value):
    return struct.pack(">d", float(value))


def run_case(case, repeats, batch_size):
    case_id = case["id"]
    tree = gp.parse_node(case["trees"][1])
    schema = core.schema_for("F4", "R")
    gp.FEATURES = schema
    ranker = gp.TreeRanker(tree)
    from fast2c_native import _postfix
    import f4rbatch

    program = f4rbatch.RTreeProgram(
        list(schema), list(_postfix(tree, schema)), float(gp.NUMERIC_POLICY["epsilon"])
    )
    rng = random.Random(f"FAST2-C:{case_id}:R")
    edges = (0.0, 1.0, -1.0, 1e-9, math.nextafter(1e-9, 0.0),
             math.nextafter(1e-9, math.inf), -1e-9, 1e12, -1e12)
    rows = []
    expected = set(schema)
    for offset in range(9):
        rows.append({name: edges[(index + offset) % len(edges)]
                     for index, name in enumerate(schema)})
    for _ in range(4096):
        rows.append({name: rng.uniform(-1e5, 1e5) for name in schema})

    python_scores = [ranker(row) for row in rows]
    expected_divisions = ranker.stats["protected_divisions"]
    expected_saturations = ranker.stats["saturations"]
    scores = []
    divisions = saturations = 0
    native_eval_s = 0.0
    for offset in range(0, len(rows), batch_size):
        chunk = rows[offset:offset + batch_size]
        packed = array("d")
        for row in chunk:
            if set(row) != expected:
                raise AssertionError(f"feature schema mismatch for {case_id}/R")
            for name in schema:
                packed.append(float(row[name]))
        chunk_scores, chunk_divisions, chunk_saturations, chunk_native_s = program.evaluate_batch(
            packed, len(chunk)
        )
        scores.extend(chunk_scores)
        divisions += chunk_divisions
        saturations += chunk_saturations
        native_eval_s += chunk_native_s
    exact = all(bits(left) == bits(right) for left, right in zip(python_scores, scores))
    if not exact or len(scores) != len(rows):
        raise AssertionError(f"binary64 score mismatch for {case_id}/R")
    if divisions != expected_divisions or saturations != expected_saturations:
        raise AssertionError(f"numeric counter mismatch for {case_id}/R")

    python_times = []
    array_total_times = []
    array_pack_times = []
    native_call_times = []
    for _ in range(repeats):
        started = perf_counter()
        for row in rows:
            ranker(row)
        python_times.append(perf_counter() - started)

        started = perf_counter()
        repeat_scores = []
        pack_total = 0.0
        call_total = 0.0
        for offset in range(0, len(rows), batch_size):
            chunk = rows[offset:offset + batch_size]
            pack_started = perf_counter()
            data = array("d")
            for row in chunk:
                if set(row) != expected:
                    raise AssertionError(f"feature schema mismatch for {case_id}/R")
                for name in schema:
                    data.append(float(row[name]))
            pack_total += perf_counter() - pack_started
            call_started = perf_counter()
            result = program.evaluate_batch(data, len(chunk))
            call_total += perf_counter() - call_started
            repeat_scores.extend(result[0])
        finished = perf_counter()
        array_pack_times.append(pack_total)
        native_call_times.append(call_total)
        array_total_times.append(finished - started)
        if any(bits(left) != bits(right) for left, right in zip(python_scores, repeat_scores)):
            raise AssertionError(f"repeat binary64 score mismatch for {case_id}/R")

    return dict(
        case=case_id,
        role="R",
        vectors=len(rows),
        batch_size=batch_size,
        exact_score_bits=exact,
        protected_divisions=divisions,
        saturations=saturations,
        tree_sha256=gp.tree_hash(tree),
        python_eval_median_s=statistics.median(python_times),
        array_pack_median_s=statistics.median(array_pack_times),
        cpp_call_median_s=statistics.median(native_call_times),
        array_end_to_end_median_s=statistics.median(array_total_times),
        batch_speedup=statistics.median(python_times) / statistics.median(array_total_times),
        cpp_internal_eval_s=native_eval_s,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--native-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--repeats", type=int, default=5)
    parser.add_argument("--batch-size", type=int, default=100)
    args = parser.parse_args()
    if args.repeats < 1 or args.batch_size < 1:
        parser.error("--repeats and --batch-size must be positive")
    sys.path.insert(0, str(args.native_dir.resolve()))
    import f4rbatch

    native_path = Path(f4rbatch.__file__).resolve()
    with native_path.open("rb") as stream:
        native_hash = hashlib.file_digest(stream, "sha256").hexdigest()
    payload = json.loads((ROOT / "research/results/fast2_a/saved_tree_pairs.json").read_text(
        encoding="utf-8"
    ))
    rows = [run_case(case, args.repeats, args.batch_size) for case in payload["cases"]]
    result = {"cases": rows, "all_exact": all(row["exact_score_bits"] for row in rows),
              "all_counters_match": True, "repeats": args.repeats,
              "array_batch_speedup_median": statistics.median(row["batch_speedup"] for row in rows),
              "native_backend": {
                  "path": str(native_path),
                  "sha256": native_hash,
              }}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
