"""Find the first value-level difference between captured native batch calls."""
import argparse
from collections import defaultdict, deque
import pickle
from pathlib import Path


def first_difference(left, right, location="root"):
    if type(left) is not type(right):
        return location, repr(left), repr(right)
    if isinstance(left, (tuple, list)):
        if len(left) != len(right):
            return f"{location}.length", str(len(left)), str(len(right))
        for index, (a, b) in enumerate(zip(left, right)):
            result = first_difference(a, b, f"{location}[{index}]")
            if result:
                return result
        return None
    if isinstance(left, dict):
        if left.keys() != right.keys():
            return f"{location}.keys", repr(left.keys()), repr(right.keys())
        for key in sorted(left, key=repr):
            result = first_difference(left[key], right[key], f"{location}[{key!r}]")
            if result:
                return result
        return None
    if left != right:
        return location, repr(left)[:300], repr(right)[:300]
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("experiment", type=Path)
    args = parser.parse_args()
    with args.baseline.open("rb") as stream:
        baseline = pickle.load(stream)
    with args.experiment.open("rb") as stream:
        experiment = pickle.load(stream)
    print("arguments", first_difference(baseline[0], experiment[0], "args"))
    print("result", first_difference(baseline[1], experiment[1], "result"))
    left, right = baseline[0], experiment[0]
    print("different_top_level_args", [i for i, (a, b) in enumerate(zip(left, right)) if a != b])
    old_orders, new_orders = left[5], right[5]
    print("order_rows_same_multiset", sorted(old_orders) == sorted(new_orders))
    if sorted(old_orders) == sorted(new_orders):
        positions = defaultdict(deque)
        for index, row in enumerate(new_orders):
            positions[row].append(index)
        remap = [positions[row].popleft() for row in old_orders]
        references_match = True
        for old_node, new_node in zip(left[2], right[2]):
            mapped_orders = [remap[index] for index in old_node[3]]
            references_match &= old_node[:3] == new_node[:3] and mapped_orders == new_node[3]
        print("node_order_references_match_after_permutation", references_match)
        print("example_order_index_map", [(i, remap[i]) for i in range(min(8, len(remap)))])
    other_args_match = all(left[i] == right[i] for i in (0, 1, 3, 4, 6, 7, 8, 9, 10))
    print("other_args_exact", other_args_match)


if __name__ == "__main__":
    main()
