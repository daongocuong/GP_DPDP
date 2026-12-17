"""Run the pinned Pop100 trainer with retryable Windows checkpoint writes."""

import json
import os
from pathlib import Path
import sys
import time

import gp_dpdp_100_feasibility as evaluation
import gp_dpdp_100_pop100_runner as trainer


def write_replace(path, value):
    """Publish the flushed JSON atomically once both paths are available."""
    path = Path(path)
    temporary = path.with_name(path.name + '.tmp')
    with temporary.open('w', encoding='utf-8', newline='\n') as handle:
        json.dump(value, handle, indent=2, sort_keys=True, ensure_ascii=False,
                  allow_nan=False, default=str)
        handle.write('\n')
        handle.flush()
        os.fsync(handle.fileno())

    deadline = time.monotonic() + 10
    delay = 0.05
    while True:
        try:
            os.replace(temporary, path)
            return
        except PermissionError as exc:
            remaining = deadline - time.monotonic()
            if getattr(exc, 'winerror', None) not in (5, 32, 33) or remaining <= 0:
                raise
            print(f'Windows is holding {path.name}. Retrying the atomic write.',
                  file=sys.stderr, flush=True)
            time.sleep(min(delay, remaining))
            delay = min(0.5, delay * 2)


def main():
    # The trainer and evaluator must retain their on-disk hashes for resume.
    original_write_replace = evaluation.write_replace
    evaluation.write_replace = write_replace
    try:
        return trainer.main()
    finally:
        evaluation.write_replace = original_write_replace


if __name__ == '__main__':
    main()
