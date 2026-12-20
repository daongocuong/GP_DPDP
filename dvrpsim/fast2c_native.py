"""Optional batched binary64 R-tree evaluator for the FAST2-C experiment."""
from array import array
from math import isfinite
from time import perf_counter

import f4rbatch


PROGRAM_CACHE = {}
STATS = {}


def reset_stats():
    STATS.clear()
    STATS.update(
        rank_batch_calls=0,
        native_r_evaluations=0,
        protected_divisions=0,
        saturations=0,
        array_pack_seconds=0.0,
        native_eval_seconds=0.0,
        cpp_call_wall_seconds=0.0,
        cpp_binding_seconds=0.0,
        largest_rank_batch=0,
        rank_batch_rows=0,
        program_builds=0,
        program_bind_reuses=0,
    )


def snapshot():
    result = dict(STATS)
    result["native_tree_program_cache_entries"] = len(PROGRAM_CACHE)
    return result


def _postfix(tree, schema):
    columns = {name: index for index, name in enumerate(schema)}

    def visit(node):
        if node.op == "feature":
            if node.value not in columns:
                raise ValueError(f"R tree terminal outside schema: {node.value}")
            yield columns[node.value], 0.0
        elif node.op == "const":
            yield -1, float(node.value)
        else:
            for child in node.args:
                yield from visit(child)
            try:
                yield {"+": -2, "-": -3, "*": -4, "/": -5}[node.op], 0.0
            except KeyError as exc:
                raise ValueError(f"unsupported R tree operator: {node.op}") from exc

    return tuple(visit(tree))


def _program_for(ranker, gp):
    schema = tuple(ranker.schema)
    if (getattr(ranker, "_fast2c_program_tree", None) is ranker.tree and
            getattr(ranker, "_fast2c_program_schema", None) == schema and
            getattr(ranker, "_fast2c_program_role", None) == ranker.role):
        STATS["program_bind_reuses"] = STATS.get("program_bind_reuses", 0) + 1
        return ranker._fast2c_program
    tree_hash = gp.tree_hash(ranker.tree)
    key = (ranker.role, schema, tree_hash)
    program = PROGRAM_CACHE.get(key)
    if program is None:
        program = f4rbatch.RTreeProgram(
            list(schema), list(_postfix(ranker.tree, schema)),
            float(gp.NUMERIC_POLICY["epsilon"]),
        )
        PROGRAM_CACHE[key] = program
        STATS["program_builds"] = STATS.get("program_builds", 0) + 1
    ranker._fast2c_program = program
    ranker._fast2c_program_tree = ranker.tree
    ranker._fast2c_program_schema = schema
    ranker._fast2c_program_role = ranker.role
    return program


def install(e04):
    """Add rank_many to the installed role ranker; leave scalar calls unchanged."""
    gp = e04.gp
    ranker_class = gp.TreeRanker
    if getattr(ranker_class, "_fast2c_batch_installed", False):
        reset_stats()
        return

    def rank_many(ranker, feature_rows, vehicle_num=None):
        if ranker.role != "R":
            raise ValueError("FAST2-C batch evaluator only handles role R")
        rows = feature_rows if isinstance(feature_rows, (list, tuple)) else list(feature_rows)
        if not rows:
            return []

        pack_started = perf_counter()
        packed = array("d")
        expected = set(ranker.schema)
        for features in rows:
            if set(features) != expected:
                raise ValueError("R TreeRanker feature schema mismatch")
            for name in ranker.schema:
                try:
                    value = float(features[name])
                except (ArithmeticError, ValueError, TypeError) as exc:
                    ranker.stats["numeric_errors"] += 1
                    raise gp.NumericTreeError(str(exc)) from exc
                if not isfinite(value):
                    ranker.stats["numeric_errors"] += 1
                    raise gp.NumericTreeError("nonfinite arithmetic/feature")
                packed.append(value)
        pack_seconds = perf_counter() - pack_started

        program = _program_for(ranker, gp)
        call_started = perf_counter()
        scores, divisions, saturations, native_seconds = program.evaluate_batch(packed, len(rows))
        call_wall = perf_counter() - call_started

        ranker.stats["evaluations"] += len(rows)
        ranker.stats["protected_divisions"] += divisions
        ranker.stats["saturations"] += saturations
        STATS["rank_batch_calls"] = STATS.get("rank_batch_calls", 0) + 1
        STATS["native_r_evaluations"] = STATS.get("native_r_evaluations", 0) + len(rows)
        STATS["protected_divisions"] = STATS.get("protected_divisions", 0) + divisions
        STATS["saturations"] = STATS.get("saturations", 0) + saturations
        STATS["array_pack_seconds"] = STATS.get("array_pack_seconds", 0.0) + pack_seconds
        STATS["native_eval_seconds"] = STATS.get("native_eval_seconds", 0.0) + native_seconds
        STATS["cpp_call_wall_seconds"] = STATS.get("cpp_call_wall_seconds", 0.0) + call_wall
        STATS["cpp_binding_seconds"] = STATS.get("cpp_binding_seconds", 0.0) + max(
            0.0, call_wall - native_seconds
        )
        STATS["largest_rank_batch"] = max(STATS.get("largest_rank_batch", 0), len(rows))
        STATS["rank_batch_rows"] = STATS.get("rank_batch_rows", 0) + len(rows)
        return scores

    ranker_class.rank_many = rank_many
    ranker_class._fast2c_batch_installed = True
    reset_stats()


reset_stats()
