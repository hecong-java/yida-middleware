"""migrate field_mapping JSON columns to 1:N list form (Phase 9)

Per D-02 (Phase 9): upgrade WritebackRule, Scheme, SchemeStep
field_mapping JSON columns from 1:1 (string values) to 1:N (list values).

For each of the 3 columns:
  - read the JSON dict
  - wrap each string value in a 1-element list
  - lists pass through unchanged
  - write back as JSON

Idempotent: rows already in list form are skipped.

Downgrade is LOSSY: picks the first element of each list. Documented in
the downgrade docstring. The application-layer ``mode="before"`` Pydantic
validator (in plan 09-01) provides full backward compat, so the lossy
downgrade is only an emergency escape hatch.

Revision ID: c9d8e7f6a5b4
Revises: d8a9c0e1f234
Create Date: 2026-06-08 10:00:00.000000
"""
import json
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy import text


# revision identifiers, used by Alembic.
revision: str = 'c9d8e7f6a5b4'
down_revision: Union[str, None] = 'd8a9c0e1f234'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


# Batch size (Claude's Discretion in CONTEXT.md): process 100 rows at a time.
BATCH_SIZE = 100


def _wrap_value(v):
    """Wrap a single mapping value into 1-element list if not already a list."""
    if isinstance(v, list):
        return v
    if v is None:
        return []
    return [v]


def _wrap_mapping(mapping):
    """Wrap each string value in a 1-element list. Returns new dict."""
    if not isinstance(mapping, dict):
        return {}
    return {k: _wrap_value(v) for k, v in mapping.items()}


def _unwrap_mapping(mapping):
    """Pick first element of each list (lossy downgrade)."""
    if not isinstance(mapping, dict):
        return {}
    result = {}
    for k, v in mapping.items():
        if isinstance(v, list) and v:
            result[k] = v[0]
        elif isinstance(v, list):
            result[k] = ""
        else:
            result[k] = v
    return result


def _migrate_column(bind, table_name: str, column_name: str, id_column: str) -> int:
    """Migrate one JSON column from 1:1 to 1:N form.

    Returns the total number of rows updated.
    """
    # Count total rows with non-null mapping
    count_result = bind.execute(
        text(f"SELECT COUNT(*) FROM {table_name} WHERE {column_name} IS NOT NULL AND {column_name} != ''")
    ).scalar() or 0
    total = int(count_result)
    if total == 0:
        return 0

    updated = 0
    offset = 0
    while offset < total:
        # Read a batch of rows ordered by id_column ASC
        rows = bind.execute(
            text(
                f"SELECT {id_column}, {column_name} FROM {table_name} "
                f"WHERE {column_name} IS NOT NULL AND {column_name} != '' "
                f"ORDER BY {id_column} ASC LIMIT :limit OFFSET :offset"
            ),
            {"limit": BATCH_SIZE, "offset": offset},
        ).fetchall()

        if not rows:
            break

        for row_id, raw_json in rows:
            if not raw_json:
                continue
            try:
                parsed = json.loads(raw_json) if isinstance(raw_json, str) else raw_json
            except (json.JSONDecodeError, TypeError):
                continue
            if not isinstance(parsed, dict):
                continue
            wrapped = _wrap_mapping(parsed)
            # Skip rows already in 1:N form (idempotency)
            already_wrapped = all(isinstance(v, list) for v in parsed.values())
            if already_wrapped:
                continue
            wrapped_json = json.dumps(wrapped, ensure_ascii=False)
            bind.execute(
                text(
                    f"UPDATE {table_name} SET {column_name} = :fm WHERE {id_column} = :id"
                ),
                {"fm": wrapped_json, "id": row_id},
            )
            updated += 1

        offset += BATCH_SIZE

    return updated


def upgrade() -> None:
    """Auto-migrate 1:1 field mapping data to 1:N list form."""
    bind = op.get_bind()

    # Order matters: scheme_steps references schemes (FK) but we don't modify
    # the FK, only the JSON column. All 3 can run in any order.
    writeback_updated = _migrate_column(bind, "writeback_rules", "field_mapping_json", "id")
    scheme_updated = _migrate_column(bind, "schemes", "field_mapping", "id")
    step_updated = _migrate_column(bind, "scheme_steps", "field_mapping", "id")

    # Log via print() so it shows in `alembic upgrade` output
    print(
        f"[Phase 9] field_mapping migration: "
        f"writeback_rules={writeback_updated}, schemes={scheme_updated}, scheme_steps={step_updated}"
    )


def downgrade() -> None:
    """LOSSY downgrade: pick first element of each list.

    This is an emergency rollback path. The application-layer Pydantic
    validator (in plan 09-01) provides full backward compatibility, so
    1:N data can be safely read by code expecting 1:1 — making this
    downgrade rarely needed in practice.

    Multi-element lists will lose elements beyond index 0.
    """
    bind = op.get_bind()

    for table_name, column_name, id_column in [
        ("writeback_rules", "field_mapping_json", "id"),
        ("schemes", "field_mapping", "id"),
        ("scheme_steps", "field_mapping", "id"),
    ]:
        offset = 0
        while True:
            rows = bind.execute(
                text(
                    f"SELECT {id_column}, {column_name} FROM {table_name} "
                    f"WHERE {column_name} IS NOT NULL AND {column_name} != '' "
                    f"ORDER BY {id_column} ASC LIMIT :limit OFFSET :offset"
                ),
                {"limit": BATCH_SIZE, "offset": offset},
            ).fetchall()
            if not rows:
                break
            for row_id, raw_json in rows:
                if not raw_json:
                    continue
                try:
                    parsed = json.loads(raw_json) if isinstance(raw_json, str) else raw_json
                except (json.JSONDecodeError, TypeError):
                    continue
                if not isinstance(parsed, dict):
                    continue
                unwrapped = _unwrap_mapping(parsed)
                unwrapped_json = json.dumps(unwrapped, ensure_ascii=False)
                bind.execute(
                    text(
                        f"UPDATE {table_name} SET {column_name} = :fm WHERE {id_column} = :id"
                    ),
                    {"fm": unwrapped_json, "id": row_id},
                )
            offset += BATCH_SIZE
