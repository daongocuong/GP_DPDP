"""Resume the locked Instance 10 run with a corrected archive path check.

The rollout, scoring, protocol, worker count and monitor settings are unchanged.
"""
import argparse
import json
from pathlib import Path
import time

import gp_dpdp_100_pop100_fast_runner as fast
import gp_dpdp_100_pop100_instance10_fast_runner as instance10


def archive_attempt(run_dir, digest):
    root = Path(run_dir).resolve(strict=True)
    if len(digest) != 64 or any(c not in '0123456789abcdef' for c in digest):
        raise ValueError('invalid tree hash for archive')
    rollouts = root/'rollouts'
    output = rollouts/'train'/digest
    archive = rollouts/'parallel_attempts'
    if not output.is_dir() or output.is_symlink() or archive.is_symlink():
        raise ValueError('rollout archive source or destination is redirected')
    if output.parent.resolve(strict=True) != (rollouts/'train').resolve(strict=True):
        raise ValueError('rollout archive source parent changed')
    archive.mkdir(exist_ok=True)
    if archive.resolve(strict=True).parent != rollouts.resolve(strict=True):
        raise ValueError('rollout archive destination escapes run')
    destination = archive/f'{digest}-{time.time_ns()}'
    if destination.exists():
        raise FileExistsError(destination)
    output.rename(destination)


# Spawned Windows workers import this module as __mp_main__, so both parent
# and workers use the corrected path check without editing pinned source files.
fast.archive_attempt = archive_attempt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run-dir', type=Path, default=instance10.RUN)
    parser.add_argument('--max-train-members', type=int)
    args = parser.parse_args()
    if args.max_train_members is not None and args.max_train_members < 1:
        parser.error('--max-train-members must be positive')
    instance10.verify_run(args.run_dir)
    result = instance10.resume_run(args.run_dir, args.max_train_members)
    print(json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False))


if __name__ == '__main__':
    main()
