"""Rank candidates and remove heavy overlaps."""
from __future__ import annotations
from typing import List
from .candidate import Candidate


def _overlap_ratio(a: Candidate, b: Candidate) -> float:
    inter_start = max(a.start, b.start)
    inter_end = min(a.end, b.end)
    inter = max(0.0, inter_end - inter_start)
    if inter <= 0:
        return 0.0
    shorter = min(a.duration(), b.duration())
    return inter / shorter if shorter > 0 else 0.0


def merge_and_rank(
    candidates: List[Candidate],
    max_results: int = 20,
    overlap_threshold: float = 0.55,
) -> List[Candidate]:
    """
    Sort by entertainment_score × confidence, then drop overlapping lower-scored items.
    """
    if not candidates:
        return []

    ranked = sorted(
        candidates,
        key=lambda c: (c.entertainment_score * c.confidence, c.entertainment_score),
        reverse=True,
    )

    selected: List[Candidate] = []
    for cand in ranked:
        if any(_overlap_ratio(cand, s) >= overlap_threshold for s in selected):
            continue
        selected.append(cand)
        if len(selected) >= max_results:
            break
    return selected
