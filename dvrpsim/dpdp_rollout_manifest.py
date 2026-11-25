"""Read inline or content-addressed Git provenance from rollout manifests."""
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile


def git_snapshot_path(manifest_path, digest, field):
    path = Path(manifest_path).resolve()
    if (len(path.parents) < 5 or path.parent.name != 'runner'
            or path.parents[3].name != 'rollouts'):
        raise ValueError(f'invalid rollout manifest location for Git reference: {path}')
    if not isinstance(digest, str) or not re.fullmatch(r'[0-9a-f]{64}', digest):
        raise ValueError(f'invalid {field} SHA-256 in {path}')
    directory, suffix = {'tracked_diff': ('git_diffs', 'diff'),
                         'git_status': ('git_statuses', 'status')}[field]
    return path.parents[4] / directory / f'{digest}.{suffix}'


def checked_snapshot(path, digest):
    try:
        content = path.read_bytes()
    except OSError as exc:
        raise ValueError(f'cannot read referenced Git snapshot: {path}: {exc}') from exc
    if hashlib.sha256(content).hexdigest() != digest:
        raise ValueError(f'Git snapshot SHA-256 mismatch: {path}')
    return content.decode('utf-8')


def store_snapshot(manifest_path, field, value):
    content = value.encode('utf-8')
    digest = hashlib.sha256(content).hexdigest()
    target = git_snapshot_path(manifest_path, digest, field)
    target.parent.mkdir(exist_ok=True)
    if not target.exists():
        # Publish only after the full content is flushed. A concurrent writer
        # of the same hash publishes the same bytes.
        with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as handle:
            temp = Path(handle.name)
        try:
            with temp.open('wb') as handle:
                handle.write(content)
                handle.flush()
                os.fsync(handle.fileno())
            try:
                os.link(temp, target)
            except FileExistsError:
                pass
        finally:
            temp.unlink(missing_ok=True)
    checked_snapshot(target, digest)
    return {'sha256': digest}


def store_git_metadata(manifest_path, metadata):
    for field in ('tracked_diff', 'git_status'):
        metadata[f'{field}_ref'] = store_snapshot(manifest_path, field, metadata[field])
        del metadata[field]


def read_manifest(path, *, inline_git=False):
    path = Path(path)
    metadata = json.loads(path.read_text(encoding='utf-8'))
    for field in ('tracked_diff', 'git_status'):
        key = f'{field}_ref'
        if key not in metadata:
            continue
        ref = metadata[key]
        if not isinstance(ref, dict) or set(ref) != {'sha256'} or field in metadata:
            raise ValueError(f'invalid {field} reference: {path}')
        content = checked_snapshot(git_snapshot_path(path, ref['sha256'], field), ref['sha256'])
        if inline_git:
            metadata[field] = content
    return metadata
