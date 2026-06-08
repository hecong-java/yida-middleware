"""Shared helpers for 1:N field mapping Pydantic schemas.

Per D-01, D-02 (Phase 9): backend stores field_mapping JSON as
``dict[str, list[str]]`` so a single YiDa component can map to multiple
Kingdee fields. The validator accepts both the legacy ``dict[str, str]``
shape and the new list shape for backward compatibility.
"""
from __future__ import annotations

from typing import Any

# Maximum targets per source field (Claude's Discretion; UI-SPEC recommends 50).
MAX_TARGETS_PER_SOURCE = 50

# Type aliases used by WritebackRule / Scheme / SchemeStep Pydantic models.
FieldMappingValue = str | list[str]
FieldMappingDict = dict[str, list[str]]


def _coerce_value(v: Any) -> list[str]:
    """Coerce a single mapping value to a ``list[str]`` (D-01, D-02)."""
    if isinstance(v, list):
        return [str(item) for item in v if item is not None and str(item) != ""]
    if v is None:
        return []
    s = str(v).strip()
    return [s] if s else []


def normalize_field_mapping(value: Any) -> FieldMappingDict:
    """Normalize any input shape to ``dict[str, list[str]]``.

    Accepts:
        - ``None`` -> ``{}``
        - ``dict[str, str]`` (legacy 1:1) -> ``dict[str, list[str]]``
        - ``dict[str, list[str]]`` (1:N) -> passed through after dedup
        - ``dict[str, mixed]`` -> coerce each value

    Empty lists are dropped to keep storage compact.

    Raises ``ValueError`` when the number of targets for a single source
    exceeds ``MAX_TARGETS_PER_SOURCE`` (50).
    """
    if value is None:
        return {}
    if not isinstance(value, dict):
        raise ValueError("field_mapping must be a dict, got " + type(value).__name__)

    result: FieldMappingDict = {}
    for source_key, raw_value in value.items():
        if not isinstance(source_key, str) or not source_key:
            continue  # skip non-string / empty keys
        targets = _coerce_value(raw_value)
        if not targets:
            continue
        # Dedup while preserving order
        seen: set[str] = set()
        deduped: list[str] = []
        for t in targets:
            if t not in seen:
                seen.add(t)
                deduped.append(t)
        if len(deduped) > MAX_TARGETS_PER_SOURCE:
            raise ValueError(
                f"源字段 '{source_key}' 的目标字段数量 {len(deduped)} 超过上限 {MAX_TARGETS_PER_SOURCE}"
            )
        result[source_key] = deduped
    return result


__all__ = [
    "normalize_field_mapping",
    "FieldMappingValue",
    "FieldMappingDict",
    "MAX_TARGETS_PER_SOURCE",
]
