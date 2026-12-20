"""Compare C++ TreeProgram with the Python TreeRanker on saved S/R trees."""
import hashlib
import json
import math
import random
import struct
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "dvrpsim" / "src"))
sys.path.insert(0, str(ROOT / "dvrpsim"))

import dpdp_gp as gp
import f4batch
import gp2t_core as core
import speed


def bits(value):
    return struct.pack(">d", float(value))


def pairs():
    payload = json.loads((ROOT / "research/results/fast2_a/saved_tree_pairs.json").read_text(
        encoding="utf-8"
    ))
    return payload["cases"]


def check_tree(case_id, role, tree_data):
    schema = core.schema_for("F4", role)
    gp.FEATURES = schema
    tree = gp.parse_node(tree_data)
    python_ranker = gp.TreeRanker(tree)
    native = f4batch.TreeProgram(list(schema), list(speed.postfix(tree, schema)))
    rng = random.Random(f"FAST2-B:{case_id}:{role}")
    rows = []
    edges = (0.0, 1.0, -1.0, 1e-9, math.nextafter(1e-9, 0.0),
             math.nextafter(1e-9, math.inf), -1e-9, 1e12, -1e12)
    for offset in range(9):
        row = {name: edges[(index + offset) % len(edges)] for index, name in enumerate(schema)}
        rows.append(row)
    for _ in range(4096):
        rows.append({name: rng.uniform(-1e5, 1e5) for name in schema})

    native_divisions = native_saturations = 0
    for index, features in enumerate(rows):
        python_score = python_ranker(features)
        native_score, divisions, saturations = native.evaluate(features)
        native_divisions += divisions
        native_saturations += saturations
        if bits(python_score) != bits(native_score):
            raise AssertionError(
                f"{case_id}/{role} native score mismatch at vector {index}: "
                f"{python_score.hex()} != {native_score.hex()}"
            )
    if native_divisions != python_ranker.stats["protected_divisions"]:
        raise AssertionError(f"{case_id}/{role} protected-division counter mismatch")
    if native_saturations != python_ranker.stats["saturations"]:
        raise AssertionError(f"{case_id}/{role} saturation counter mismatch")
    return dict(case=case_id, role=role, vectors=len(rows), exact_score_bits=True,
                protected_divisions=native_divisions, saturations=native_saturations,
                tree_sha256=hashlib.sha256(json.dumps(
                    tree.data(), sort_keys=True, separators=(",", ":")
                ).encode("utf-8")).hexdigest())


def main():
    rows = []
    for case in pairs():
        for role, tree in zip(("S", "R"), case["trees"]):
            rows.append(check_tree(case["id"], role, tree))
    print(json.dumps(rows, indent=2))


if __name__ == "__main__":
    main()
