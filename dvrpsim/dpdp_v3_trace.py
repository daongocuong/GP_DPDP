"""Append-only execution evidence for v3, without influencing decisions."""
from dataclasses import asdict
import gzip
import hashlib
import json
import os
from pathlib import Path
import shutil
from tempfile import NamedTemporaryFile

SCHEMA = 'dpdp-independent-replay-v1'


def decision_trace_path(runner_dir):
    path = Path(runner_dir)/'decision_trace.jsonl'
    return path if path.is_file() else path.with_suffix('.jsonl.gz')


def open_decision_trace(path):
    path = Path(path)
    if path.suffix == '.gz':
        return gzip.open(path, 'rt', encoding='utf-8')
    return path.open(encoding='utf-8')


def compress_decision_trace(runner_dir):
    """Atomically archive a trace after audit and verify the round trip."""
    original = Path(runner_dir)/'decision_trace.jsonl'
    archived = original.with_suffix('.jsonl.gz')
    if not original.is_file() and archived.is_file():
        return
    with NamedTemporaryFile(dir=original.parent, prefix='.decision_trace-',
                            suffix='.tmp', delete=False) as handle:
        temporary = Path(handle.name)
    try:
        with original.open('rb') as source:
            digest = hashlib.file_digest(source, 'sha256').hexdigest()
            source.seek(0)
            with temporary.open('wb') as destination:
                with gzip.GzipFile(fileobj=destination, mode='wb', filename='',
                                   compresslevel=1, mtime=0) as compressed:
                    shutil.copyfileobj(source, compressed, length=1024 * 1024)
                destination.flush()
                os.fsync(destination.fileno())
        with gzip.open(temporary, 'rb') as reopened:
            if hashlib.file_digest(reopened, 'sha256').hexdigest() != digest:
                raise ValueError(f'compressed decision trace hash mismatch: {original}')
        os.replace(temporary, archived)
        original.unlink()
    finally:
        temporary.unlink(missing_ok=True)


class TraceWriter:
    def __init__(self, path):
        self.path=Path(path)
        with self.path.open('x',encoding='utf-8') as out:
            out.write(json.dumps(dict(kind='header',schema=SCHEMA),sort_keys=True)+'\n')

    def decision(self,snapshot,raw,plans):
        items={}
        for item,order in snapshot.objects.items():
            items[item]=dict(original_id=order.original_id,quantity=order.quantity,
                pickup=order.pickup_location.id,delivery=order.delivery_location.id,
                release=order.release_date,due=order.due_date,accepted=order.is_accepted,
                picked=order.is_picked_up,delivered=order.is_delivered,
                pickup_vehicle=order.pickup_vehicle.id if order.pickup_vehicle else None,
                pickup_time=order.pickup_time,delivery_time=order.delivery_time)
        event=dict(kind='decision',time=snapshot.now,items=items,
            fleet={key:asdict(value) for key,value in snapshot.fleet.items()},
            previous_plans={key:asdict(value) for key,value in snapshot.plans.items()},
            published_plans={key:asdict(value) for key,value in plans.items()},raw=raw)
        with self.path.open('a',encoding='utf-8') as out:
            out.write(json.dumps(event,sort_keys=True,allow_nan=False)+'\n')
