"""Measure the existing fitness ledger with completed replay payloads and a fresh DB."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
import time


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", type=Path)
    parser.add_argument("database", type=Path)
    parser.add_argument("payloads", nargs="+", type=Path)
    args = parser.parse_args()
    if args.database.exists():
        parser.error("Supply a new SQLite database path")
    sys.path.insert(0, str(args.stage.resolve()))
    import round_a_runner as runner

    rows = []
    with runner.open_db(args.database) as ledger:
        for path in args.payloads:
            payload = json.loads(path.read_text(encoding="utf-8"))
            if payload["status"] != "PASS":
                continue
            hashes = payload["trees"]
            result = {**payload["result"], "feature_diagnostics": payload["diagnostics"]}
            key = sha256(str(path).encode()).hexdigest()
            entry = dict(key=key, hashes=hashes, pair_hash=sha256("".join(hashes).encode()).hexdigest(),
                         identity=dict(feature_context_sha256=payload["partition_sha256"],
                                       feature_set="F4", gp_seed=42))
            start = time.perf_counter()
            if runner.fetch_eval(ledger, key) is not None:
                raise ValueError("Unexpected fitness cache hit")
            fetched = time.perf_counter()
            runner.save_eval_result(ledger, entry, result, "fast2-a-sqlite-profile")
            saved = time.perf_counter()
            ledger.commit()
            committed = time.perf_counter()
            if runner.fetch_eval(ledger, key) != result:
                raise ValueError("SQLite replay result failed to round-trip")
            rows.append(dict(case=path.stem, cache_miss_s=fetched-start,
                             serialization_and_insert_s=saved-fetched,
                             commit_s=committed-saved, read_and_decode_s=time.perf_counter()-committed))
    print(json.dumps(rows, indent=2))


if __name__ == "__main__":
    main()
