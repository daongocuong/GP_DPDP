"""Build the FAST2-C batch-ranking overlay from the pinned source evaluator."""

import hashlib
import os
from pathlib import Path


EXPECTED_INSERTION_SHA256 = "945b5b52329d00c8f2f17cc8b106886a88474b5595e7121f94c15fcd97cf834c"

_PROFILE_SOURCE = '''_FAST2C_PROFILE = {
    "batch_groups": 0,
    "batch_fallback_groups": 0,
    "batch_fallback_reasons": {},
    "batch_calls": 0,
    "batch_candidates": 0,
    "largest_batch": 0,
    "ranking_selection_seconds": 0.0,
    "ranking_candidates": 0,
    "selection_profile_enabled": False,
}


def fast2c_profile_reset(selection_profile_enabled=False):
    _FAST2C_PROFILE.clear()
    _FAST2C_PROFILE.update(
        batch_groups=0,
        batch_fallback_groups=0,
        batch_fallback_reasons={},
        batch_calls=0,
        batch_candidates=0,
        largest_batch=0,
        ranking_selection_seconds=0.0,
        ranking_candidates=0,
        selection_profile_enabled=bool(selection_profile_enabled),
    )


def fast2c_profile_snapshot():
    return dict(_FAST2C_PROFILE, batch_fallback_reasons=dict(
        _FAST2C_PROFILE["batch_fallback_reasons"]
    ))


'''

_RANKING_MARKER = "            iterator = iter(candidates(snap, plans, group, admitted, before, stats,\n"
_BEST_MARKER = "            if best is None:\n"

_RANKING_REPLACEMENT = '''            iterator = iter(candidates(snap, plans, group, admitted, before, stats,
                                       profile_feasibility=self.profile_feasibility))
            rank_many = getattr(self.score_function, "rank_many", None)
            score_role = getattr(self.score_function, "role", None)
            use_batch_rank = callable(rank_many) and score_role == "R"
            if use_batch_rank:
                _FAST2C_PROFILE["batch_groups"] += 1
            elif score_role == "R":
                _FAST2C_PROFILE["batch_fallback_groups"] += 1
                reasons = _FAST2C_PROFILE["batch_fallback_reasons"]
                reasons["missing_rank_many"] = reasons.get("missing_rank_many", 0) + 1
            else:
                _FAST2C_PROFILE["batch_fallback_groups"] += 1
                reasons = _FAST2C_PROFILE["batch_fallback_reasons"]
                reasons["non_r_role"] = reasons.get("non_r_role", 0) + 1

            if use_batch_rank:
                exhausted = False
                while not exhausted:
                    block = []
                    while len(block) < 128:
                        try:
                            candidate = next(iterator)
                        except StopIteration:
                            exhausted = True
                            break
                        block.append(candidate)
                    if not block:
                        break
                    score_started = perf_counter()
                    rankings = rank_many([candidate.features for candidate in block],
                                         len(snap.fleet))
                    stats["gp_scoring_seconds"] = stats.get("gp_scoring_seconds", 0.0) + perf_counter() - score_started
                    if len(rankings) != len(block):
                        raise RuntimeError("batched R ranker returned the wrong number of scores")
                    stats["scored"] += len(block)
                    _FAST2C_PROFILE["batch_calls"] += 1
                    _FAST2C_PROFILE["batch_candidates"] += len(block)
                    _FAST2C_PROFILE["largest_batch"] = max(
                        _FAST2C_PROFILE["largest_batch"], len(block)
                    )
                    for candidate, ranking in zip(block, rankings):
                        if not math.isfinite(ranking):
                            raise ValueError("nonfinite candidate ranking; run invalid")
                        selection_started = (
                            perf_counter() if _FAST2C_PROFILE["selection_profile_enabled"] else None
                        )
                        key = (ranking, *candidate.tie_key)
                        if best is None or key < best[0]:
                            best = key, candidate
                        if selection_started is not None:
                            _FAST2C_PROFILE["ranking_selection_seconds"] += (
                                perf_counter() - selection_started
                            )
                            _FAST2C_PROFILE["ranking_candidates"] += 1
            else:
                while True:
                    try:
                        candidate = next(iterator)
                    except StopIteration:
                        break
                    score_started = perf_counter()
                    ranking = self.score_function(candidate.features, len(snap.fleet))
                    stats["gp_scoring_seconds"] = stats.get("gp_scoring_seconds", 0.0) + perf_counter() - score_started
                    stats["scored"] += 1
                    if not math.isfinite(ranking):
                        raise ValueError("nonfinite candidate ranking; run invalid")
                    selection_started = (
                        perf_counter() if _FAST2C_PROFILE["selection_profile_enabled"] else None
                    )
                    key = (ranking, *candidate.tie_key)
                    if best is None or key < best[0]:
                        best = key, candidate
                    if selection_started is not None:
                        _FAST2C_PROFILE["ranking_selection_seconds"] += (
                            perf_counter() - selection_started
                        )
                        _FAST2C_PROFILE["ranking_candidates"] += 1
'''


def overlay_insertion(source_path, output_path):
    source_path = Path(source_path)
    output_path = Path(output_path)
    raw = source_path.read_bytes()
    actual = hashlib.sha256(raw).hexdigest()
    if actual != EXPECTED_INSERTION_SHA256:
        raise RuntimeError(
            f"Pinned dpdp_insertion.py hash mismatch for FAST2-C overlay: {actual}"
        )
    text = raw.decode("utf-8-sig").replace("\r\n", "\n")
    if text.count(_RANKING_MARKER) != 1:
        raise RuntimeError("Could not locate the pinned InsertionPolicy ranking loop")
    start = text.index(_RANKING_MARKER)
    end = text.index(_BEST_MARKER, start)
    text = text[:start] + _RANKING_REPLACEMENT + text[end:]
    feature_marker = "FEATURE_UNITS = dict("
    if text.count(feature_marker) != 1:
        raise RuntimeError("Could not locate the pinned insertion module profile marker")
    text = text.replace(feature_marker, _PROFILE_SOURCE + feature_marker, 1)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    payload = text.encode("utf-8")
    if output_path.is_file() and output_path.read_bytes() == payload:
        return hashlib.sha256(payload).hexdigest()
    temporary = output_path.with_name(f".{output_path.name}.{os.getpid()}.tmp")
    with temporary.open("wb") as stream:
        stream.write(payload)
    os.replace(temporary, output_path)
    return hashlib.sha256(payload).hexdigest()
