"""Multi-step chain execution engine.

Per D-21-D-29: Sequential step execution with data passing,
retry/timeout, and four trigger/target combinations.
"""

import asyncio
import re
from collections.abc import Callable

import structlog

logger = structlog.get_logger("app.services.step_executor")

# Keys to redact from logged dicts (case-insensitive)
_REDACT_KEYS = frozenset({"accesstoken", "token", "secret", "password", "systemtoken", "x-acs-dingtalk-access-token"})


def _redact(data, max_depth: int = 3) -> any:
    """Redact sensitive fields from a dict/list for safe logging.

    Recursively walks dicts/lists up to max_depth, replacing values whose
    keys match _REDACT_KEYS with '***'.
    """
    if max_depth <= 0:
        return data
    if isinstance(data, dict):
        return {
            k: "***" if isinstance(k, str) and k.lower() in _REDACT_KEYS else _redact(v, max_depth - 1)
            for k, v in data.items()
        }
    if isinstance(data, list):
        return [_redact(item, max_depth - 1) for item in data]
    return data

# Pattern for step data references: ${stepN.fieldName} or ${trigger.fieldName}
_STEP_REF_PATTERN = re.compile(r'\$\{(\w+)\.([^}]+)\}')


def resolve_references(value: str, context: dict) -> str:
    """Resolve ${stepN.fieldName} references in a string value.

    Per D-05 (Phase 9): when a referenced value is a list (1:N mapping),
    the first non-empty element is used. Single-value strings pass through
    unchanged. Empty lists resolve to empty string.
    """
    if not isinstance(value, str) or '${' not in value:
        return value

    def _replace(match):
        source_key = match.group(1)
        field_path = match.group(2)
        source = context.get(source_key)
        if source is None:
            return match.group(0)
        current = source
        for part in field_path.split('.'):
            if isinstance(current, dict):
                current = current.get(part)
            elif isinstance(current, list):
                try:
                    current = current[int(part)]
                except (ValueError, IndexError):
                    return match.group(0)
            else:
                return match.group(0)
        # Phase 9 / D-05: list -> first non-empty element; str -> as-is
        if isinstance(current, list):
            for item in current:
                if item is not None and str(item) != "":
                    return str(item)
            return ""
        return str(current) if current is not None else match.group(0)

    return _STEP_REF_PATTERN.sub(_replace, value)


def resolve_mapping(mapping: dict, context: dict) -> dict:
    """Resolve all ${...} references in a field mapping dict.

    Args:
        mapping: Dict of {target_field: source_value_or_reference}.
        context: Execution context.

    Returns:
        New dict with references resolved.
    """
    resolved = {}
    for key, value in mapping.items():
        if isinstance(value, str) and '${' in value:
            resolved[key] = resolve_references(value, context)
        else:
            resolved[key] = value
    return resolved


def apply_response_mapping(raw_result: dict, response_mapping: dict) -> dict:
    """Apply response_mapping to extract specific fields from a raw step result.

    Per D-24: response_mapping is a dict of {output_name: field_path}.
    Extracts specific fields from the raw API result for data passing.

    Args:
        raw_result: The full result dict from step execution.
        response_mapping: Dict of {output_name: jsonpath_or_field_name}.

    Returns:
        Dict of extracted fields. If response_mapping is empty,
        returns the entire raw_result for maximum flexibility.
    """
    if not response_mapping:
        return raw_result

    extracted = {}
    for output_name, field_path in response_mapping.items():
        current = raw_result
        for part in str(field_path).split('.'):
            if isinstance(current, dict):
                current = current.get(part)
            elif isinstance(current, list):
                try:
                    current = current[int(part)]
                except (ValueError, IndexError):
                    current = None
                    break
            else:
                current = None
                break
        extracted[output_name] = current
    return extracted


def _get_component_type_map(scheme_config: dict) -> dict:
    """Build a mapping of yida_component_id -> component_type from form_components.

    Args:
        scheme_config: Dict containing 'form_components' key with component definitions.

    Returns:
        Dict of {fieldId: componentName}.
    """
    form_components = scheme_config.get("form_components", {})
    if isinstance(form_components, dict):
        components = form_components.get("components", [])
    elif isinstance(form_components, list):
        components = form_components
    else:
        return {}

    type_map = {}
    for comp in (components if isinstance(components, list) else []):
        if isinstance(comp, dict):
            comp_id = comp.get("fieldId", "")
            comp_type = comp.get("componentName", "")
            if comp_id:
                type_map[comp_id] = comp_type
            # Also map subform children
            children = comp.get("children", [])
            if isinstance(children, list):
                for child in children:
                    if isinstance(child, dict):
                        child_id = child.get("fieldId", "")
                        child_type = child.get("componentName", "")
                        if child_id:
                            type_map[child_id] = child_type
    return type_map


# --- Attachment auto-expansion helpers ---


def _is_attachment_data(value) -> bool:
    """Check if a value looks like a YiDa attachment JSON array.

    Handles both parsed lists and JSON strings (YiDa may return either).
    """
    if isinstance(value, list) and value and isinstance(value[0], dict):
        return "downloadUrl" in value[0] or "fileUuid" in value[0]
    # YiDa often returns attachment data as a JSON-encoded string.
    if isinstance(value, str) and '"downloadUrl"' in value:
        import json
        try:
            parsed = json.loads(value)
            if isinstance(parsed, list) and parsed and isinstance(parsed[0], dict):
                return True
        except (json.JSONDecodeError, TypeError):
            pass
    return False


# Naming convention: sub-table field suffix → attachment property.
_ATTACHMENT_SUFFIX_MAP: dict[str, str] = {
    "url": "downloadUrl",
    "name": "name",
    "number": "__count__",
    "id": "fileUuid",
    "size": "size",
    "previewurl": "previewUrl",
}


def _expand_attachment_to_row(
    row: dict,
    table_name: str,
    table_fields: list,
    attachment_value,
    extract_fn: Callable,
) -> None:
    """Auto-expand attachment JSON array into sub-table fields using naming convention.

    Convention: for a sub-table named "fujian1", fields like:
      fujian1_url    → extract downloadUrl
      fujian1_name   → extract name
      fujian1_number → extract __count__ (attachment count)
      fujian1_id     → extract fileUuid
      fujian1_size   → extract size
    """
    prefix = f"{table_name}_"
    for field_name in table_fields:
        if not isinstance(field_name, str) or not field_name.startswith(prefix):
            continue
        suffix = field_name[len(prefix):]
        prop_name = _ATTACHMENT_SUFFIX_MAP.get(suffix)
        if not prop_name:
            continue
        value = extract_fn(attachment_value, prop_name)
        if value != "" and value is not None:
            row[field_name] = value


async def execute_single_step(
    step,  # SchemeStep ORM object
    trigger_data: dict,
    context: dict,
    scheme_config: dict | None = None,
    dry_run: bool = False,
) -> dict:
    """Execute a single step in the chain.

    Args:
        step: SchemeStep ORM object with configuration.
        trigger_data: Original trigger payload data.
        context: Shared execution context for data passing.
        scheme_config: Dict with scheme-level config (appType, formUuid, etc.).
        dry_run: If True, build the payload but do not call Kingdee API (no side effects).

    Returns:
        Dict with 'success', 'data'/'error' keys.
    """
    from app.services.transform import (
        build_kingdee_payload, reverse_transform_to_yida, convert_by_type,
        filter_writeback_fields, extract_attachment_property,
        _ENTRY_CONSTANT_FIELDS, _ENTRY_ORG_FIELDS, _convert_timestamp_to_date,
    )
    from app.services.kingdee_service import call_kingdee_api
    from app.services.yida_service import (
        writeback_kingdee_changes, fetch_form_instances, update_form_instance,
    )

    # Read field mappings from scheme_config first (scheme-level), fallback to step-level
    sc = scheme_config or {}

    # Scheme-level field_mapping is always the "canonical" mapping (component IDs).
    # Used for reverse_transform_to_yida() lookups and forward payload building.
    scheme_field_mapping = sc.get("field_mapping") or {}

    # For query parameter resolution, step-level field_mapping takes priority
    # (allows step-specific ${trigger...} references for kingdee_query/webhook steps).
    field_mapping = step.field_mapping if step.field_mapping else scheme_field_mapping

    constant_fields = sc.get("constant_fields") or step.constant_fields or {}
    entry_constant_fields = sc.get("entry_constant_fields") or step.entry_constant_fields or {}
    entry_org_fields = sc.get("entry_org_fields") or step.entry_org_fields or {}
    subform_component_id = sc.get("subform_component_id") or step.subform_component_id or ""
    entry_id_yida_field = sc.get("entry_id_yida_field") or step.entry_id_yida_field or ""

    # Resolve references in field_mapping
    resolved_mapping = resolve_mapping(field_mapping, context)
    resolved_constants = resolve_mapping(constant_fields, context)

    trigger_type = step.trigger_type
    target_type = step.target_type

    # Validate target_api_path for any step that calls Kingdee API (D-02)
    needs_api_path = (
        target_type == "kingdee_api" or
        trigger_type in ("kingdee_query", "kingdee_webhook")
    )
    if needs_api_path and not step.target_api_path:
        return {
            "success": False,
            "error": f"步骤 '{step.name}' 缺少 target_api_path 配置，请在方案管理中设置"
        }

    # Build component type map for type-aware conversion (D-16)
    sc = scheme_config or {}
    type_map = _get_component_type_map(sc)

    # Fallback: infer type from YiDa component ID prefix when form_components
    # doesn't list the field (e.g. after schema edits or stale sync).
    for _yida_sources in resolved_mapping.values():
        _sources = _yida_sources if isinstance(_yida_sources, list) else [_yida_sources]
        for _src in _sources:
            if not isinstance(_src, str) or _src in type_map:
                continue
            if _src.startswith("dateField_"):
                type_map[_src] = "DateField"
            elif _src.startswith("attachmentField_") or _src.startswith("imageField_"):
                type_map[_src] = "AttachmentField"
            elif _src.startswith("associationFormField_") or _src.startswith("associationField_"):
                type_map[_src] = "AssociationFormField"
            elif _src.startswith("multiSelectField_") or _src.startswith("checkboxField_"):
                type_map[_src] = "MultiSelectField"

    # Auto-detect subform_component_id when not explicitly configured:
    # look for the first TableField component in form_components.
    if not subform_component_id and type_map:
        for comp_id, comp_type in type_map.items():
            if comp_type == "TableField":
                subform_component_id = comp_id
                logger.info(
                    "subform_auto_detected",
                    subform_component_id=comp_id,
                    hint="subform_component_id was empty, auto-detected from form_components",
                )
                break

    logger.info(
        "step_execute_start",
        step_name=step.name,
        step_order=step.step_order,
        trigger_type=trigger_type,
        target_type=target_type,
    )

    def _resolve_1n_source(yida_source, data: dict):
        """Handle 1:N field mapping: when yida_source is a list of component IDs,
        return (value, comp_type) from the first source with a non-empty value.
        For single string sources, returns (value, comp_type) directly.

        YiDa associationFormField stores values under {fieldId}_id in formData,
        so we try both the raw fieldId and the _id suffixed key.

        Supports dot notation for attachment property extraction:
        "attachmentField_xxx.downloadUrl" extracts downloadUrl from
        the attachment JSON array. Dot-notation sources skip type conversion
        (comp_type is returned as "").
        """
        def _lookup(src: str) -> tuple:
            """Look up a source ID in data, trying _id suffix for association fields.
            Supports dot notation: componentId.propertyName for attachment fields."""
            # Dot notation: extract specific property from attachment JSON array
            if "." in src:
                base_id, prop_name = src.split(".", 1)
                raw = data.get(base_id, "")
                if raw == "" or raw is None:
                    raw = data.get(f"{base_id}_id", "")
                if raw != "" and raw is not None:
                    raw = extract_attachment_property(raw, prop_name)
                # Return empty comp_type — the property is already a primitive,
                # no further type conversion needed.
                return raw, ""
            raw = data.get(src, "")
            if raw == "" or raw is None:
                raw = data.get(f"{src}_id", "")
            comp = type_map.get(src, "")
            return raw, comp

        if isinstance(yida_source, list):
            for src in yida_source:
                if not isinstance(src, str):
                    continue
                raw, comp = _lookup(src)
                if raw != "" and raw is not None:
                    return raw, comp
            return "", ""
        if isinstance(yida_source, str):
            return _lookup(yida_source)
        return "", ""

    # Derive identifier_field_id from field_mapping for writeback search
    def _get_identifier_field_id(mapping: dict, field_name: str = "billno") -> str:
        """Extract the YiDa component ID for the given identifier field from a field mapping."""
        val = mapping.get(field_name, "")
        if isinstance(val, tuple):
            return val[0]
        return str(val) if val else ""

    # Use step-level webhook_identifier_field if configured, fallback to "billno"
    identifier_field = getattr(step, 'webhook_identifier_field', '') or "billno"
    identifier_field_id = _get_identifier_field_id(scheme_field_mapping, identifier_field)

    try:
        if trigger_type == "yida_trigger" and target_type == "kingdee_api":
            # Apply field mapping to trigger data, build Kingdee payload
            form_data = trigger_data.get("formData", trigger_data)
            mapped_header = {}

            # D-16: Type-aware conversion for each mapped field
            for kingdee_field, yida_source in resolved_mapping.items():
                raw_value, comp_type = _resolve_1n_source(yida_source, form_data)
                if raw_value == "" or raw_value is None:
                    continue
                if comp_type:
                    mapped_header[kingdee_field] = convert_by_type(raw_value, comp_type)
                else:
                    mapped_header[kingdee_field] = raw_value

            # Split out sub-table fields (e.g. entry_bank, entry_linkman) for
            # Kingdee APIs that use named sub-arrays instead of billentry.
            # Supports two formats in subtable_field_groups:
            #   List format: {"entry_bank": ["field1", "field2"]}
            #     → extracts named fields from mapped_header; auto-expands
            #       attachment data using naming convention ({name}_url, etc.)
            #   Dict format: {"fujian1": {"fujian1_url": "downloadUrl", ...}}
            #     → explicit mapping: key=Kingdee field, value=attachment property
            #     → only applies when group name exists in mapped_header as attachment data
            subtable_groups = sc.get("subtable_field_groups") or {}
            subtable_arrays: dict[str, list[dict]] = {}
            for table_name, table_fields in subtable_groups.items():
                row: dict = {}
                group_value = mapped_header.get(table_name)

                if isinstance(table_fields, dict) and table_fields:
                    # Dict format: explicit attachment property mapping.
                    # {"fujian1": {"fujian1_url": "downloadUrl", "fujian1_name": "name"}}
                    if _is_attachment_data(group_value):
                        for kd_field, prop_name in table_fields.items():
                            if not isinstance(prop_name, str) or not isinstance(kd_field, str):
                                continue
                            val = extract_attachment_property(group_value, prop_name)
                            if val != "" and val is not None:
                                row[kd_field] = val
                        mapped_header.pop(table_name, None)
                    # Non-attachment dict: treat values as source field names from mapped_header
                    else:
                        for kd_field, source_field in table_fields.items():
                            if (isinstance(source_field, str) and source_field in mapped_header
                                    and isinstance(kd_field, str)):
                                row[kd_field] = mapped_header.pop(source_field)

                elif isinstance(table_fields, list) and table_fields:
                    # List format: auto-expand attachment via naming convention.
                    if _is_attachment_data(group_value):
                        _expand_attachment_to_row(
                            row, table_name, table_fields,
                            group_value, extract_attachment_property,
                        )
                        mapped_header.pop(table_name, None)

                    # Normal extraction: individual fields from mapped_header.
                    for f in table_fields:
                        if isinstance(f, str) and f in mapped_header:
                            row[f] = mapped_header.pop(f)

                if row and any(v not in (None, "") for v in row.values()):
                    subtable_arrays[table_name] = [row]

            if subtable_arrays:
                payload_item = {**resolved_constants, **mapped_header, **subtable_arrays}
            else:
                payload_item = {**resolved_constants, **mapped_header, "billentry": []}
            payload = {"data": [payload_item]}

            logger.info("step_payload_built", step_name=step.name, payload=_redact(payload))

            # Build subform entries properly (skip when named sub-tables are used).
            billentry = []
            if subform_component_id and not subtable_arrays:
                subform_rows = form_data.get(subform_component_id, [])
                for row in subform_rows:
                    entry = {}
                    for kingdee_field, yida_source in resolved_mapping.items():
                        raw_value, comp_type = _resolve_1n_source(yida_source, row)
                        if raw_value == "" or raw_value is None:
                            continue
                        if comp_type:
                            entry[kingdee_field] = convert_by_type(raw_value, comp_type)
                        else:
                            entry[kingdee_field] = raw_value
                    billentry.append(entry)
                payload["data"][0]["billentry"] = billentry

            # D-19, D-20: Apply entry-level constants and org fields.
            # Merge configured values with hardcoded defaults so required
            # Kingdee fields (ownertype, discounttype, entry*org_number)
            # are always populated even when not explicitly configured.
            effective_entry_constants = {
                **_ENTRY_CONSTANT_FIELDS,
                **(entry_constant_fields if entry_constant_fields else {}),
            }
            resolved_ec = resolve_mapping(effective_entry_constants, context)
            for entry in billentry:
                entry.update(resolved_ec)

            effective_org_fields = entry_org_fields if entry_org_fields else _ENTRY_ORG_FIELDS
            # org_number may be in constants OR in mapped_header (from field_mapping).
            org_number_value = (
                resolved_constants.get("org_number", "")
                or mapped_header.get("org_number", "")
            )
            for entry in billentry:
                if isinstance(effective_org_fields, dict):
                    for org_field in effective_org_fields.keys():
                        if not entry.get(org_field):
                            entry[org_field] = org_number_value
                else:
                    for org_field in effective_org_fields:
                        if not entry.get(org_field):
                            entry[org_field] = org_number_value

            # Copy deliverdate from header biztime if not in subform.
            biztime_value = mapped_header.get("biztime", "")
            if biztime_value and billentry:
                deliverdate = (
                    _convert_timestamp_to_date(biztime_value)
                    if isinstance(biztime_value, (int, float))
                    else str(biztime_value)
                )
                for entry in billentry:
                    if not entry.get("deliverdate"):
                        entry["deliverdate"] = deliverdate

            if dry_run:
                return {"success": True, "data": payload, "dry_run": True}

            # D-24, D-27: Use call_kingdee_api with step.target_api_path
            result = await call_kingdee_api(
                api_path=step.target_api_path,
                payload=payload,
                method=step.http_method or "POST",
                extra_headers=step.extra_headers,
                timeout=step.timeout_seconds or 30,
            )
            logger.info("step_api_result", step_name=step.name, result=_redact(result))
            return {"success": result.get("success", False), "data": result.get("data"), "error": result.get("error")}

        elif trigger_type == "kingdee_webhook" and target_type == "yida_writeback":
            # Per D-28, D-29: webhook trigger -> reverse transform -> writeback
            identifier = trigger_data.get(identifier_field, "")
            order_id = trigger_data.get("id", "")

            logger.info("step_webhook_trigger", step_name=step.name, identifier=identifier, identifierField=identifier_field, orderId=order_id, triggerData=_redact(trigger_data))

            # D-04: Query Kingdee using step.target_api_path
            query_result = None
            if identifier:
                query_payload = {"data": {identifier_field: identifier}, "pageNo": 1, "pageSize": 10}
                logger.info("step_kingdee_query", step_name=step.name, queryPayload=_redact(query_payload))
                query_result_raw = await call_kingdee_api(
                    api_path=step.target_api_path,
                    payload=query_payload,
                    method=step.http_method or "POST",
                    extra_headers=step.extra_headers,
                    timeout=step.timeout_seconds or 30,
                )
                logger.info("step_kingdee_query_result", step_name=step.name, result=_redact(query_result_raw))
                if query_result_raw.get("success"):
                    query_data = query_result_raw.get("data", {}).get("data")
                    query_result = query_data if query_data else None

            if query_result and query_result.get("rows"):
                rows = query_result["rows"]
                form_data = reverse_transform_to_yida(
                    rows[0],
                    field_mapping=scheme_field_mapping,
                    subform_component_id=subform_component_id,
                )
                form_data = filter_writeback_fields(
                    form_data, step.writeback_fields, subform_component_id,
                )
                logger.info("step_writeback_data", step_name=step.name, identifier=identifier, formData=_redact(form_data))
                await writeback_kingdee_changes(
                    billno=identifier,
                    form_data=form_data,
                    appType=sc.get("yida_app_type", ""),
                    formUuid=sc.get("yida_form_uuid", ""),
                    systemToken=sc.get("yida_system_token", ""),
                    userId=sc.get("yida_user_id", ""),
                    billno_field_id=identifier_field_id,
                )
                return {"success": True, "data": {identifier_field: identifier}}
            logger.warning("step_no_kingdee_data", step_name=step.name, identifier=identifier)
            return {"success": False, "error": "No data found in Kingdee query"}

        elif trigger_type == "kingdee_query" and target_type == "yida_writeback":
            # Query Kingdee by target_api_path, then writeback
            query_params = resolved_mapping
            identifier = query_params.get(identifier_field, "")
            if not identifier:
                return {"success": False, "error": f"No {identifier_field} provided for Kingdee query"}

            query_payload = {"data": {identifier_field: identifier}, "pageNo": 1, "pageSize": 10}
            logger.info("step_kingdee_query", step_name=step.name, queryPayload=_redact(query_payload))
            query_result_raw = await call_kingdee_api(
                api_path=step.target_api_path,
                payload=query_payload,
                method=step.http_method or "POST",
                extra_headers=step.extra_headers,
                timeout=step.timeout_seconds or 30,
            )
            logger.info("step_kingdee_query_result", step_name=step.name, result=_redact(query_result_raw))
            query_result = None
            if query_result_raw.get("success"):
                query_data = query_result_raw.get("data", {}).get("data")
                query_result = query_data if query_data else None
            if query_result and query_result.get("rows"):
                rows = query_result["rows"]
                form_data = reverse_transform_to_yida(
                    rows[0],
                    field_mapping=scheme_field_mapping,
                    subform_component_id=subform_component_id,
                )
                form_data = filter_writeback_fields(
                    form_data, step.writeback_fields, subform_component_id,
                )
                logger.info("step_writeback_data", step_name=step.name, identifier=identifier, formData=_redact(form_data))
                await writeback_kingdee_changes(
                    billno=identifier,
                    form_data=form_data,
                    appType=sc.get("yida_app_type", ""),
                    formUuid=sc.get("yida_form_uuid", ""),
                    systemToken=sc.get("yida_system_token", ""),
                    userId=sc.get("yida_user_id", ""),
                    billno_field_id=identifier_field_id,
                )
                return {"success": True, "data": {identifier_field: identifier, "rows": rows}}
            logger.warning("step_no_kingdee_rows", step_name=step.name, identifier=identifier)
            return {"success": False, "error": "No rows returned from Kingdee"}

        elif trigger_type == "yida_query" and target_type == "kingdee_api":
            # Query YiDa for form data, then submit to Kingdee
            form_uuid = sc.get("yida_form_uuid", "")
            if not form_uuid:
                return {"success": False, "error": "No formUuid configured"}

            # Use trigger_data to determine query params (e.g. formInstanceIdList)
            instance_ids = trigger_data.get("formInstanceIdList", [])
            if not instance_ids:
                return {"success": False, "error": "No formInstanceIdList provided"}

            logger.info("step_yida_query", step_name=step.name, formUuid=form_uuid, instanceIds=instance_ids)

            instances = await fetch_form_instances(
                appType=sc.get("yida_app_type", ""),
                formUuid=form_uuid,
                formInstanceIdList=instance_ids,
                systemToken=sc.get("yida_system_token", ""),
                userId=sc.get("yida_user_id", ""),
            )

            # D-16: Apply type-aware conversion to mapped fields before building payload.
            # build_kingdee_payload handles the structure, but the field_mapping values
            # in resolved_mapping are component IDs, not raw values. The payload builder
            # extracts raw values from instances. We pass the type_map via scheme_config
            # so build_kingdee_payload can optionally use it. For now, the payload builder
            # already handles date conversion. For the yida_query path, we use
            # build_kingdee_payload which takes instances + mappings directly.
            payload = build_kingdee_payload(
                instances,
                field_mapping=resolved_mapping,
                constant_fields=resolved_constants,
                subform_component_id=subform_component_id,
                entry_id_yida_field=entry_id_yida_field,
            )

            logger.info("step_payload_built", step_name=step.name, payload=_redact(payload))

            # Apply type-aware conversion to the built payload fields
            if type_map and payload.get("data"):
                for data_item in payload["data"]:
                    for kingdee_field, yida_source in resolved_mapping.items():
                        if kingdee_field in data_item and yida_source in type_map:
                            raw_val = data_item[kingdee_field]
                            comp_type = type_map[yida_source]
                            data_item[kingdee_field] = convert_by_type(raw_val, comp_type)
                    for entry_row in data_item.get("billentry", []):
                        for kingdee_field, yida_source in resolved_mapping.items():
                            if kingdee_field in entry_row and yida_source in type_map:
                                raw_val = entry_row[kingdee_field]
                                comp_type = type_map[yida_source]
                                entry_row[kingdee_field] = convert_by_type(raw_val, comp_type)

            # D-19, D-20: Apply entry-level constants and org fields
            if entry_constant_fields or entry_org_fields:
                org_number_value = resolved_constants.get("org_number", "")
                for data_item in payload.get("data", []):
                    for entry_row in data_item.get("billentry", []):
                        if entry_constant_fields:
                            resolved_ec = resolve_mapping(entry_constant_fields, context)
                            entry_row.update(resolved_ec)
                        if entry_org_fields:
                            for org_field in entry_org_fields.keys():
                                entry_row[org_field] = org_number_value

            if dry_run:
                return {"success": True, "data": payload, "dry_run": True}
            result = await call_kingdee_api(
                api_path=step.target_api_path,
                payload=payload,
                method=step.http_method or "POST",
                extra_headers=step.extra_headers,
                timeout=step.timeout_seconds or 30,
            )
            logger.info("step_api_result", step_name=step.name, result=_redact(result))
            return {"success": result.get("success", False), "data": result.get("data"), "error": result.get("error")}

        else:
            return {"success": False, "error": f"Unsupported trigger/target combo: {trigger_type}/{target_type}"}

    except Exception as exc:
        logger.error("step_execute_error", step_name=step.name, error=str(exc))
        return {"success": False, "error": str(exc)}


async def execute_step_chain(
    steps: list,  # list of SchemeStep ORM objects, ordered by step_order
    trigger_data: dict,
    scheme_config: dict | None = None,
    dry_run: bool = False,
) -> dict:
    """Execute a chain of steps sequentially.

    Per D-22: Fixed order, no conditional branching.
    Per D-26: Sequential + stop on failure. Per-step retry/timeout.

    Args:
        steps: List of SchemeStep ORM objects, ordered by step_order.
        trigger_data: Original trigger payload.
        scheme_config: Dict with scheme-level config (appType, formUuid, etc.).
        dry_run: If True, build payloads but do not call Kingdee API (no side effects).

    Returns:
        Dict with 'success', 'steps' (list of per-step results), 'error'.
    """
    context = {"trigger": trigger_data}
    step_results = []

    for idx, step in enumerate(steps):
        step_key = f"step{idx + 1}"
        retry_count = step.retry_count or 3
        timeout_seconds = step.timeout_seconds or 30

        last_result = None
        for attempt in range(retry_count):
            try:
                result = await asyncio.wait_for(
                    execute_single_step(step, trigger_data, context, scheme_config, dry_run=dry_run),
                    timeout=timeout_seconds,
                )
                last_result = result
                if result.get("success"):
                    break
                # Business logic failure -- do not retry, only transient errors warrant retry
                if attempt < retry_count - 1:
                    logger.warning(
                        "step_business_failure_no_retry",
                        step_name=step.name,
                        error=result.get("error"),
                    )
                break
            except asyncio.TimeoutError:
                last_result = {"success": False, "error": f"Step timed out after {timeout_seconds}s"}
                logger.warning(
                    "step_timeout",
                    step_name=step.name,
                    attempt=attempt + 1,
                    timeout=timeout_seconds,
                )
            except Exception as exc:
                last_result = {"success": False, "error": str(exc)}
                logger.warning(
                    "step_exception",
                    step_name=step.name,
                    attempt=attempt + 1,
                    error=str(exc),
                )

        if last_result is None:
            last_result = {"success": False, "error": "No result from step execution"}

        # D-24: Apply response_mapping to extract specific fields from the result.
        # Store the extracted fields (not the entire raw response) in context
        # so that ${stepN.fieldName} references resolve to the extracted fields.
        response_mapping = step.response_mapping or {}
        if response_mapping and last_result.get("success"):
            # Extract specific fields from the result data
            source_data = last_result.get("data", last_result)
            extracted = apply_response_mapping(source_data, response_mapping)
            logger.info(
                "step_response_mapping",
                step_name=step.name,
                responseMapping=response_mapping,
                extractedFields=_redact(extracted),
            )
            context[step_key] = extracted
        else:
            # No response_mapping or step failed -- store full result for debugging
            context[step_key] = last_result

        step_results.append({
            "step_name": step.name,
            "step_order": step.step_order,
            "step_key": step_key,
            **last_result,
        })

        logger.info(
            "step_chain_step_done",
            step_name=step.name,
            step_order=step.step_order,
            success=last_result.get("success"),
        )

        # D-26: Stop chain on failure
        if not last_result.get("success"):
            return {
                "success": False,
                "steps": step_results,
                "error": f"Step '{step.name}' failed: {last_result.get('error', 'Unknown error')}",
                "context": context,
            }

    return {
        "success": True,
        "steps": step_results,
        "context": context,
    }
