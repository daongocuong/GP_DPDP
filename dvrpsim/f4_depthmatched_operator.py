"""F4 initialization and depth-matched subtree mutation."""
from collections import Counter

DEPTH_COUNTS = {2: 17, 3: 17, 4: 16}
MUTATION_DESCRIPTION = (
    "Depth-matched subtree; replacement has exactly the selected subtree's "
    "depth, including terminals; up to 10 attempts and parent fallback"
)
INITIALIZATION_DESCRIPTION = (
    "Ramped Half-and-Half; per role, 17 Full and 17 Grow at each of "
    "depths 2 and 3, and 16 Full and 16 Grow at depth 4"
)


def ramped_specs():
    return [(depth, full) for depth, count in DEPTH_COUNTS.items()
            for full in (True, False) for _ in range(count)]


def validate_ramp(counts):
    expected = Counter({(depth, method): count
                        for depth, count in DEPTH_COUNTS.items()
                        for method in ("full", "grow")})
    if counts != expected:
        raise RuntimeError("Incorrect DepthMatched-D2-4 initialization counts")


def mutate(gp, rng, parent, limits, stats):
    paths = list(gp.paths(parent))
    for _ in range(10):
        stats["attempts"] = stats.get("attempts", 0) + 1
        path = rng.choice(paths)
        old_depth = gp._measure_tree(gp.subtree(parent, path))[1]
        replacement = gp.random_tree(rng, old_depth, full=bool(rng.getrandbits(1)))
        new_depth = gp._measure_tree(replacement)[1]
        if new_depth != old_depth:
            continue
        child = gp.replace_subtree(parent, path, replacement)
        nodes, depth = gp._measure_tree(child)
        if depth > limits.max_depth:
            stats["rejected_depth"] = stats.get("rejected_depth", 0) + 1
            continue
        if limits.max_nodes is not None and nodes > limits.max_nodes:
            stats["rejected_nodes"] = stats.get("rejected_nodes", 0) + 1
            continue
        gp.validate_tree(child, limits)
        stats.update(accepted=1, changed=int(child != parent), same_depth=1,
                     old_subtree_depth=old_depth, new_subtree_depth=new_depth)
        return child
    stats["fallback"] = 1
    return parent


def self_test(runner):
    import random
    from unittest.mock import patch

    gp = runner._E04.gp
    limits = runner._E04.LIMITS
    state = runner._ADAPTER_STATE
    rng = random.Random(2026)
    for role in ("S", "R"):
        state.update(active_role=role, feature_set="F4")
        with runner.core.role_scope("F4", role, gp):
            for depth in (0, 2, 4, 8):
                parent = runner.core.random_tree_for_role(gp, rng, depth, True, role, "F4")
                with patch.object(gp, "paths", return_value=[()]):
                    stats = {}
                    child = mutate(gp, rng, parent, limits, stats)
                if not stats.get("same_depth") or gp._measure_tree(child)[1] != depth:
                    raise RuntimeError(f"Depth-matched mutation failed at depth {depth}, role {role}")
                runner.core.validate_tree(child, role, "F4", gp, limits)
            terminal = gp.random_tree(rng, 0)
            with patch.object(gp, "paths", return_value=[()]), patch.object(
                gp, "random_tree", return_value=terminal
            ):
                stats = {}
                if mutate(gp, rng, parent, limits, stats) is not parent or stats.get("fallback") != 1:
                    raise RuntimeError("Depth mismatch must exhaust retries and keep the parent")
    return {"check": "F4 depth-matched mutation, terminal and fallback", "status": "PASS"}
