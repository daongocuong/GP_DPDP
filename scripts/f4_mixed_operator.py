"""Depth-matched crossover and mixed mutation for the F4 experiment."""

CROSSOVER_DESCRIPTION = "Depth-matched subtree; equal subtree heights in recipient and donor"
MUTATION_DESCRIPTION = (
    "Mixed mutation: feature 30%, constant 20%, standard F4 subtree 50%; "
    "weights renormalized over available operators"
)


def crossover(gp, rng, parent, donor, limits, stats):
    donor_by_depth = {}
    for path in gp.paths(donor):
        branch = gp.subtree(donor, path)
        donor_by_depth.setdefault(gp._measure_tree(branch)[1], []).append(branch)
    recipient_paths = list(gp.paths(parent))
    for attempt in range(1, 11):
        stats["attempts"] = attempt
        path = rng.choice(recipient_paths)
        depth = gp._measure_tree(gp.subtree(parent, path))[1]
        matches = donor_by_depth.get(depth)
        if not matches:
            stats["rejected_depth"] = stats.get("rejected_depth", 0) + 1
            continue
        child = gp.replace_subtree(parent, path, rng.choice(matches))
        nodes, child_depth = gp._measure_tree(child)
        if child_depth > limits.max_depth:
            stats["rejected_depth"] = stats.get("rejected_depth", 0) + 1
            continue
        if limits.max_nodes is not None and nodes > limits.max_nodes:
            stats["rejected_nodes"] = stats.get("rejected_nodes", 0) + 1
            continue
        if child == parent:
            stats["rejected_identical"] = stats.get("rejected_identical", 0) + 1
            continue
        gp.validate_tree(child, limits)
        stats.update(accepted=1, changed=1)
        return child
    stats["fallback"] = 1
    return parent


def mutate(gp, rng, parent, limits, stats):
    feature_paths = []
    constant_paths = []
    for path in gp.paths(parent):
        node = gp.subtree(parent, path)
        if node.op == "feature":
            alternatives = tuple(feature for feature in gp.FEATURES if feature != node.value)
            if alternatives:
                feature_paths.append((path, alternatives))
        elif node.op == "const":
            constant_paths.append(path)

    feature_weight = 30 if feature_paths else 0
    constant_weight = 20 if constant_paths else 0
    draw = rng.random() * (feature_weight + constant_weight + 50)
    if draw >= feature_weight + constant_weight:
        stats["kind"] = "subtree"
        return gp.mutate(rng, parent, limits, stats=stats)
    if draw < feature_weight:
        kind = "feature"
        path, alternatives = rng.choice(feature_paths)
        value = rng.choice(alternatives)
        stats.update(kind="feature", attempts=1)
    else:
        kind = "const"
        path = rng.choice(constant_paths)
        old = gp.subtree(parent, path).value
        value = old
        while value == old:
            value = round(rng.uniform(-2, 2), 3)
        stats.update(kind="constant", attempts=1)
    child = gp.replace_subtree(parent, path, gp.Node(kind, value))
    gp.validate_tree(child, limits)
    stats.update(accepted=1, changed=int(child != parent), same_depth=1)
    return child


def self_test(runner):
    import random
    from unittest.mock import patch

    gp, limits = runner._E04.gp, runner._E04.LIMITS
    rng = random.Random(17)
    for role in ("S", "R"):
        with runner.core.role_scope("F4", role, gp):
            parent = gp.Node("feature", gp.FEATURES[0])
            with patch.object(rng, "random", return_value=.5), patch.object(
                gp, "mutate", return_value=parent
            ) as subtree:
                stats = {}
                mutate(gp, rng, parent, limits, stats)
                subtree.assert_called_once_with(rng, parent, limits, stats=stats)
            donor = gp.Node("+", args=(gp.Node("const", 1), gp.Node("const", 2)))
            child = crossover(gp, rng, parent, donor, limits, {})
            if child.op != "const" or child.args:
                raise RuntimeError("Crossover failed to select a depth-zero donor branch")
            stats = {}
            if crossover(gp, rng, parent, parent, limits, stats) != parent or stats.get("rejected_identical") != 10:
                raise RuntimeError("Identical crossover must retry ten times")
            both = gp.Node("+", args=(parent, child))
            for original, draw, expected in (
                (both, .29, "feature"), (both, .30, "constant"), (both, .50, "subtree"),
                (parent, .374, "feature"), (parent, .375, "subtree"),
                (child, .285, "constant"), (child, .286, "subtree"),
            ):
                stats = {}
                with patch.object(rng, "random", return_value=draw), patch.object(
                    gp, "mutate", return_value=original
                ):
                    mutated = mutate(gp, rng, original, limits, stats)
                if stats["kind"] != expected or (expected != "subtree" and mutated == original):
                    raise RuntimeError(f"Mixed mutation selection failed for {expected}")
                runner.core.validate_tree(mutated, role, "F4", gp, limits)
            with patch.object(gp, "FEATURES", (parent.value,)), patch.object(
                rng, "random", return_value=0
            ), patch.object(gp, "mutate", return_value=parent) as subtree:
                mutate(gp, rng, parent, limits, {})
                subtree.assert_called_once()
    return {"check": "F4 depth-matched crossover and mixed mutation", "status": "PASS"}
