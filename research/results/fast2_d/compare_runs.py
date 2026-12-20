"""Archive case provenance and CPU samples for the FAST2-D experiment."""
import argparse
import json
from pathlib import Path
from statistics import median


def lane(directory):
    cases = {}
    for path in sorted(directory.glob("I*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        diagnostics = data.get("diagnostics") or data.get("phase_profile", {}).get("feature_diagnostics", {})
        cases[path.stem] = {
            key: data.get(key) for key in (
                "status", "wall_s", "cpu_s", "dispatch_wait_s", "setup_s", "timeout_s",
                "trees", "partition_sha256", "evaluator", "fast2d_flags",
            )
        }
        cases[path.stem].update(
            binaries={key: value["sha256"] for key, value in data.get("binaries", {}).items()},
            counts={key: diagnostics.get(key) for key in (
                "candidate_count", "sequencing_evaluations", "routing_evaluations",
            )},
        )
    path = directory / "cpu.jsonl"
    samples = [json.loads(line) for line in path.read_text().splitlines()] if path.is_file() else []
    activity = [
        sum(value > previous["worker_cpu_s"].get(pid, value) for pid, value in point["worker_cpu_s"].items())
        for previous, point in zip(samples, samples[1:])
    ]
    return dict(
        cases=cases,
        cpu_samples=len(samples),
        median_cpu_pct=median(s["system_cpu_pct"] for s in samples) if samples else None,
        median_cpu_advancing_processes=median(activity) if activity else None,
        median_dispatch_wait_s=median(
            r["dispatch_wait_s"] for r in cases.values() if r["dispatch_wait_s"] is not None
        ) if cases else None,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("historical", type=Path)
    parser.add_argument("current", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    old, new = args.historical, args.current
    paths = {"historical_A": old / "fast2a_control", "historical_C": old / "fast2c",
             **{path.name: path for path in new.iterdir() if path.is_dir() and path.name not in {"stage", "native_r"}}}
    output = dict(lanes={name: lane(path) for name, path in paths.items()},
                  native_build_manifests={
                      label: json.loads((root / "stage/native_build_manifest.json").read_text(encoding="utf-8-sig"))
                      for label, root in (("historical", old), ("current", new))
                  })
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(output, indent=2) + "\n", encoding="utf-8")
