"""Multi-step chain execution engine.

Per D-21-D-29: Sequential step execution with data passing,
retry/timeout, and four trigger/target combinations.
"""

import asyncio
import re

import structlog

logger = structlog.get_logger("app.services.step_executor")

# Pattern for step data references: ${stepN.fieldName} or ${trigger.fieldName}
_STEP_REF_PATTERN = re.compile(r'\$\{(\w+)\.([^}]+)\}')


def resolve_references(value: str, context: dict) -> str:
    """Resolve ${stepN.fieldName} references in a string value.

    Args:
        value: String potentially containing ${...} references.
        context: Execution context with 'trigger' and 'stepN' keys.

    Returns:
        String with references replaced by actual values.
        Unresolvable references are left as-is.
    """
    if not isinstance(value, str) or '${' not in value:
        return value

    def _replace(match):
        source_key = match.group(1)   # e.g. "step1" or "trigger"
        field_path = match.group(2)   # e.g. "billno" or "data.result.0.id"
        source = context.get(source_key)
        if source is None:
            return match.group(0)  # leave unresolved
        # Navigate nested paths like "data.result.0.id"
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
        Dict of {componentId: componentType}.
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
            comp_id = comp.get("componentId", "")
            comp_type = comp.get("componentType", "")
            if comp_id:
                type_map[comp_id] = comp_type
            # Also map subform children
            children = comp.get("children", [])
            if isinstance(children, list):
                for child in children:
                    if isinstance(child, dict):
                        child_id = child.get("componentId", "")
                        child_type = child.get("componentType", "")
                        if child_id:
                            type_map[child_id] = child_type
    return type_map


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
    from app.services.transform import build_kingdee_payload, reverse_transform_to_yida, convert_by_type
    from app.services.kingdee_service import call_kingdee_api
    from app.services.yida_service import (
        writeback_kingdee_changes, fetch_form_instances, update_form_instance,
    )

    # Resolve references in field_mapping
    resolved_mapping = resolve_mapping(step.field_mapping or {}, context)
    resolved_constants = resolve_mapping(step.constant_fields or {}, context)

    trigger_type = step.trigger_type
    target_type = step.target_type

    # Validate target_api_path for Kingdee API calls (D-02)
    needs_api_path = (
        (trigger_type == "yida_trigger" and target_type == "kingdee_api") or
        (trigger_type == "yida_query" and target_type == "kingdee_api") or
        (trigger_type == "kingdee_webhook" and target_type == "kingdee_api") or
        (trigger_type == "kingdee_query" and target_type == "kingdee_api")
    )
    if needs_api_path and not step.target_api_path:
        return {
            "success": False,
            "error": f"步骤 '{step.name}' 缺少 target_api_path 配置，请在方案管理中设置"
        }

    # Build component type map for type-aware conversion (D-16)
    sc = scheme_config or {}
    type_map = _get_component_type_map(sc)

    logger.info(
        "step_execute_start",
        step_name=step.name,
        step_order=step.step_order,
        trigger_type=trigger_type,
        target_type=target_type,
    )

    try:
        if trigger_type == "yida_trigger" and target_type == "kingdee_api":
            # Apply field mapping to trigger data, build Kingdee payload
            form_data = trigger_data.get("formData", trigger_data)
            mapped_header = {}

            # D-16: Type-aware conversion for each mapped field
            for kingdee_field, yida_source in resolved_mapping.items():
                raw_value = form_data.get(yida_source, "")
                comp_type = type_map.get(yida_source, "")
                if comp_type:
                    mapped_header[kingdee_field] = convert_by_type(raw_value, comp_type)
                else:
                    mapped_header[kingdee_field] = raw_value

            payload = {"data": [{**resolved_constants, **mapped_header, "billentry": []}]}

            # Build subform entries properly
            if step.subform_component_id:
                subform_rows = form_data.get(step.subform_component_id, [])
                billentry = []
                for row in subform_rows:
                    entry = {}
                    for kingdee_field, yida_source in resolved_mapping.items():
                        raw_value = row.get(yida_source, "")
                        comp_type = type_map.get(yida_source, "")
                        if comp_type:
                            entry[kingdee_field] = convert_by_type(raw_value, comp_type)
                        else:
                            entry[kingdee_field] = raw_value
                    entry.update(resolved_constants)
                    billentry.append(entry)
                payload["data"][0]["billentry"] = billentry

            # D-19, D-20: Apply entry-level constants and org fields
            if step.entry_constant_fields:
                resolved_entry_constants = resolve_mapping(step.entry_constant_fields or {}, context)
                for entry in billentry:
                    entry.update(resolved_entry_constants)

            if step.entry_org_fields:
                # entry_org_fields maps entry field names to org_number source
                org_number_value = resolved_constants.get("org_number", "")
                for entry in billentry:
                    for org_field in (step.entry_org_fields or {}).keys():
                        entry[org_field] = org_number_value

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
            return {"success": result.get("success", False), "data": result.get("data"), "error": result.get("error")}

        elif trigger_type == "kingdee_webhook" and target_type == "yida_writeback":
            # Per D-28, D-29: webhook trigger -> reverse transform -> writeback
            billno = trigger_data.get("billno", "")
            order_id = trigger_data.get("id", "")

            # D-04: Query Kingdee using step.target_api_path
            query_result = None
            if billno:
                query_payload = {"data": {"billno": billno}, "pageNo": 1, "pageSize": 10}
                query_result_raw = await call_kingdee_api(
                    api_path=step.target_api_path,
                    payload=query_payload,
                    method=step.http_method or "POST",
                    extra_headers=step.extra_headers,
                    timeout=step.timeout_seconds or 30,
                )
                if query_result_raw.get("success"):
                    query_data = query_result_raw.get("data", {}).get("data")
                    query_result = query_data if query_data else None

            if query_result and query_result.get("rows"):
                rows = query_result["rows"]
                form_data = reverse_transform_to_yida(rows[0])
                await writeback_kingdee_changes(
                    billno=billno,
                    form_data=form_data,
                    appType=sc.get("yida_app_type", ""),
                    formUuid=sc.get("yida_form_uuid", ""),
                    systemToken=sc.get("yida_system_token", ""),
                    userId=sc.get("yida_user_id", ""),
                )
                return {"success": True, "data": {"billno": billno}}
            return {"success": False, "error": "No data found in Kingdee query"}

        elif trigger_type == "kingdee_query" and target_type == "yida_writeback":
            # Query Kingdee by target_api_path, then writeback
            query_params = resolved_mapping
            billno = query_params.get("billno", "")
            if not billno:
                return {"success": False, "error": "No billno provided for Kingdee query"}

            query_payload = {"data": {"billno": billno}, "pageNo": 1, "pageSize": 10}
            query_result_raw = await call_kingdee_api(
                api_path=step.target_api_path,
                payload=query_payload,
                method=step.http_method or "POST",
                extra_headers=step.extra_headers,
                timeout=step.timeout_seconds or 30,
            )
            query_result = None
            if query_result_raw.get("success"):
                query_data = query_result_raw.get("data", {}).get("data")
                query_result = query_data if query_data else None
            if query_result and query_result.get("rows"):
                rows = query_result["rows"]
                form_data = reverse_transform_to_yida(rows[0])
                await writeback_kingdee_changes(
                    billno=billno,
                    form_data=form_data,
                    appType=sc.get("yida_app_type", ""),
                    formUuid=sc.get("yida_form_uuid", ""),
                    systemToken=sc.get("yida_system_token", ""),
                    userId=sc.get("yida_user_id", ""),
                )
                return {"success": True, "data": {"billno": billno, "rows": rows}}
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
                subform_component_id=step.subform_component_id,
                entry_id_yida_field=step.entry_id_yida_field,
            )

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
            if step.entry_constant_fields or step.entry_org_fields:
                org_number_value = resolved_constants.get("org_number", "")
                for data_item in payload.get("data", []):
                    for entry_row in data_item.get("billentry", []):
                        if step.entry_constant_fields:
                            resolved_ec = resolve_mapping(step.entry_constant_fields or {}, context)
                            entry_row.update(resolved_ec)
                        if step.entry_org_fields:
                            for org_field in (step.entry_org_fields or {}).keys():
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
