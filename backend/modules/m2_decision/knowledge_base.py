"""
M2/M3 · FOL-style predicate store (Unit 3: first-order facts as records).
Persisted in SQLite via memory_store; used to hydrate Experta working memory.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any


@dataclass
class FolPredicate:
    """Single ground predicate instance: P(subject, object, value)."""

    predicate: str
    subject: str
    object: str | None
    value: str
    timestamp: datetime | None = None


def facts_to_tuples(facts: list[FolPredicate]) -> list[tuple[str, str, str | None, str]]:
    return [(f.predicate, f.subject, f.object, f.value) for f in facts]


def tuples_to_facts(rows: list[dict[str, Any]]) -> list[FolPredicate]:
    out = []
    for r in rows:
        out.append(
            FolPredicate(
                predicate=r.get("predicate", ""),
                subject=r.get("subject", "user"),
                object=r.get("object"),
                value=str(r.get("value", "")),
            )
        )
    return out
