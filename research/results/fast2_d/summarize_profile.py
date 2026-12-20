"""Summarize native and Python measurements from full FAST2-C rollouts."""
import argparse
import json
from pathlib import Path
import pstats


def summarize(directory):
    rows = []
    for path in sorted(directory.glob("I*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        if data["status"] == "RUNNING":
            continue
        functions = []
        profile = path.with_suffix(".prof")
        if profile.is_file():
            for (file, _, name), (_, calls, own, inclusive, _) in pstats.Stats(str(profile)).stats.items():
                filename = Path(file).name
                if filename in {"speed.py", "next_adapter.py", "gp2t_core.py"}:
                    functions.append(dict(file=filename, name=name, calls=calls,
                                          own_s=own, inclusive_s=inclusive))
        phases = data.get("native_profile", {})
        rows.append(dict(
            instance=data["instance"], case=data["case"], status=data["status"],
            full_rollout=data["status"] == "PASS", wall_s=data.get("wall_s"),
            binaries=data.get("binaries"), phase_profile=data.get("phase_profile"),
            native_profile=phases,
            S_binding_estimate_s=phases["python_native_call_s"] - phases["native_batch_s"]
            if {"python_native_call_s", "native_batch_s"} <= phases.keys() else None,
            python_functions=sorted(functions, key=lambda row: row["own_s"], reverse=True),
        ))
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.write_text(json.dumps(summarize(args.directory), indent=2) + "\n", encoding="utf-8")
