"""Field mapping and Kingdee payload assembly.

Maps YiDa formData component IDs to Kingdee purchase order fields.
Builds the full nested JSON payload including the billentry array.
Supports subform-based entry extraction where one form instance
contains multiple entry rows inside a subform component.
"""

import json
from collections.abc import Callable

import structlog
from datetime import datetime, timezone

logger = structlog.get_logger("app.services.transform")


# Maps Kingdee field names to (YiDa component ID, required) tuples.
YIDA_TO_KINGDEE_HEADER_MAP: dict[str, tuple[str, bool]] = {
    "supplier_number": ("textField_mn79ji9x", True),         # 供应商编码
    "biztime": ("dateField_mn79ji9u", True),                  # 订单日期
    "lyw8_mulcombofield": ("textField_moautct9", False),      # 下单部门编码
    "operator_operatornumber": ("textField_moautcta", False),  # 采购专员编码
    "paycondition_number": ("textField_moautctb", False),      # 付款条件编码
    "billno": ("serialNumberField_mn79ji9t", False),           # 采购单号
    "trdbillno": ("serialNumberField_mn79ji9t", False),        # 来源单号（同 billno）
}

# Header fields that need date conversion (timestamp → date string).
_HEADER_DATE_FIELDS = {"biztime"}

# Maps Kingdee billentry field names to (YiDa component ID, required) tuples.
YIDA_TO_KINGDEE_ENTRY_MAP: dict[str, tuple[str, bool]] = {
    "id": ("textField_mo9hoklh", False),          # 明细行ID（正向不传，反向回写）
    "material_number": ("textField_mn79jia7", True),     # 物料编码
    "qty": ("numberField_mnsipge1", True),               # 数量
    "unit_number": ("textField_mnrcr1m4", True),         # 采购单位
    "priceandtax": ("textField_mniltlsb", False),        # 价税合计
    "warehouse_number": ("textField_mnrcr1m5", False),   # 仓库编码
    "taxrateid_number": ("textField_mnd0alup", False),   # 税率编码
}

# Entry fields that need date conversion (timestamp → date string).
_ENTRY_DATE_FIELDS = {"deliverdate"}


def _yida_id(value) -> str:
    """Extract YiDa component ID from mapping value (str, tuple, or list)."""
    if isinstance(value, tuple):
        return value[0]
    if isinstance(value, list) and value:
        return value[0]
    return value


def _is_required(value) -> bool:
    """Extract required flag from mapping value. Defaults to True for old str format."""
    if isinstance(value, tuple):
        return value[1]
    return True

# Constant fields for Kingdee purchase order payload.
_CONSTANT_FIELDS: dict = {
    "org_number": "hnnl8888",
    "billtype_number": "pm_PurOrderBill_STD_BT_S",
    "biztype_number": "110",
    "settlecurrency_number": "CNY",
    "istax": True,
    "paymode": "CREDIT",
    "exratetable_number": "ERT-01",
    "exchangerate": "1",
}

# Entry-level constant fields.
_ENTRY_CONSTANT_FIELDS: dict = {
    "ownertype": "bos_org",
    "linetype_number": "010",
    "discounttype": "NULL",
}

# Entry-level constant fields that copy from header org_number.
_ENTRY_ORG_FIELDS: list[str] = [
    "entryreqorg_number",
    "entryrecorg_number",
    "entrysettleorg_number",
    "owner_number",
]

# Default subform component ID (订单明细).
SUBFORM_COMPONENT_ID: str = "tableField_mn79jia6"
ENTRY_ID_YIDA_FIELD: str = ""


# --- Type Conversion Registry (D-16, D-17) ---


def _convert_timestamp_to_date(value) -> str:
    """Convert timestamp (milliseconds) or ISO date string to YYYY-MM-DD.

    Accepts numeric or string-wrapped numeric timestamps. YiDa dateField
    values are returned as JSON strings (e.g., "1780243200000"), which
    must be coerced to float before division.
    """
    if value is None or value == "":
        return ""
    if isinstance(value, (int, float)):
        return datetime.fromtimestamp(value / 1000, tz=timezone.utc).strftime("%Y-%m-%d")
    if isinstance(value, str):
        stripped = value.strip()
        try:
            ts = float(stripped)
            return datetime.fromtimestamp(ts / 1000, tz=timezone.utc).strftime("%Y-%m-%d")
        except (ValueError, TypeError):
            return value
    return str(value)


def _convert_text(value) -> str:
    """Passthrough converter for text-like fields."""
    return str(value) if value is not None else ""


def _convert_number(value):
    """Convert numberField value to float. Handles string-wrapped numbers."""
    if value is None or value == "":
        return 0
    try:
        return float(value)
    except (ValueError, TypeError):
        return 0


def _convert_integer(value):
    """Convert rateField (Integer) value."""
    if value is None or value == "":
        return 0
    try:
        return int(value)
    except (ValueError, TypeError):
        return 0


def _convert_date(value):
    """Convert dateField value (timestamp ms or string) to YYYY-MM-DD."""
    return _convert_timestamp_to_date(value)


def _convert_multiselect(value):
    """Convert checkboxField/multiSelectField (String[]) to comma-separated string."""
    if isinstance(value, list):
        return ",".join(str(v) for v in value if v)
    if value is None or value == "":
        return ""
    return str(value)


def _convert_employee(value):
    """Convert employeeField (String[] of userIds) -- extract first userId."""
    if isinstance(value, list) and value:
        return str(value[0])
    if value is None or value == "":
        return ""
    return str(value)


def _convert_department(value):
    """Convert departmentField (String[] of dept IDs) -- extract first dept ID."""
    if isinstance(value, list) and value:
        return str(value[0])
    if value is None or value == "":
        return ""
    return str(value)


def _convert_subform(value):
    """Convert tableField (JSONArray) -- pass through for recursive handling."""
    return value if isinstance(value, list) else []


def _convert_json_array(value):
    """Convert imageField/attachmentField (JSONArray) -- passthrough.

    YiDa may return attachment data as a JSON string; parse it into a list.
    """
    if isinstance(value, list):
        return value
    if isinstance(value, str):
        try:
            parsed = json.loads(value)
            if isinstance(parsed, list):
                return parsed
        except (json.JSONDecodeError, TypeError):
            pass
    return []


def extract_attachment_property(value, property_name: str):
    """Extract a specific property from the first item in a YiDa attachment JSON array.

    YiDa attachment fields return a JSON array of file objects:
    [{"downloadUrl": "...", "name": "...", "size": 123, "fileUuid": "...", ...}]

    Supported property names:
    - Any key from the attachment object: downloadUrl, name, size, fileUuid, url, previewUrl
    - "__count__": returns the number of attachments (int)

    Args:
        value: Raw attachment data (JSON string or parsed list).
        property_name: Property to extract from the first attachment object.

    Returns:
        Extracted property value, or "" if extraction fails.
    """
    if value is None or value == "":
        return ""
    # Parse JSON string if needed
    if isinstance(value, str):
        try:
            parsed = json.loads(value)
        except (json.JSONDecodeError, TypeError):
            return ""
    else:
        parsed = value
    if not isinstance(parsed, list):
        return ""
    # Special pseudo-property: attachment count
    if property_name == "__count__":
        return len(parsed)
    # Extract from first attachment object
    if not parsed:
        return ""
    first = parsed[0] if isinstance(parsed[0], dict) else {}
    result = first.get(property_name, "")
    return result if result is not None else ""


def _convert_address(value):
    """Convert addressField (JSONObject) -- extract address text."""
    if isinstance(value, dict):
        return value.get("address", str(value))
    return str(value) if value is not None else ""


def _convert_hyperlink(value):
    """Convert hyperlinkField (JSONArray of {link, text}) -- extract first URL."""
    if isinstance(value, list) and value:
        first = value[0] if isinstance(value[0], dict) else {}
        return first.get("link", str(value[0]))
    return str(value) if value is not None else ""


def _convert_association_form(value):
    """Convert AssociationFormField -- extract title from associated form data.

    YiDa returns associationFormField values as a JSON-encoded string containing
    an array of associated form records.  Each record has fields like:
    formType, formUuid, instanceId, subTitle, appType, title.

    The value may be double-encoded (a JSON string inside a JSON string),
    so we try parsing up to two levels deep.

    Returns the ``title`` field from the first associated record (e.g. "供应商"),
    falling back to the raw string when parsing fails.
    """
    if value is None or value == "":
        return ""
    # Pre-parsed list (rare, but handle gracefully).
    if isinstance(value, list):
        if value and isinstance(value[0], dict):
            return value[0].get("title", str(value[0]))
        return str(value[0]) if value else ""
    # Common case: JSON string (possibly double-encoded).
    if isinstance(value, str):
        try:
            parsed = json.loads(value)
            # Handle double-encoding: first parse returned a string, parse again.
            if isinstance(parsed, str):
                parsed = json.loads(parsed)
            if isinstance(parsed, list) and parsed:
                first = parsed[0]
                if isinstance(first, dict):
                    return first.get("title", str(first))
                return str(first)
            return str(parsed) if parsed else ""
        except (json.JSONDecodeError, TypeError):
            return value
    return str(value)


def apply_field_mapping(
    data: dict,
    mapping: dict[str, list[str] | str],
    component_type: str = "text",
) -> dict:
    """Apply a 1:N field mapping to a flat data dict.

    Per D-01, D-04 (Phase 9): each source field maps to a list of target
    field names. The same source value is propagated to every target.

    Supports dot notation for attachment property extraction:
    source_key "attachmentField_xxx.downloadUrl" extracts the downloadUrl
    property from the attachment JSON array stored in data[attachmentField_xxx].
    """
    result: dict = {}
    for source_key, targets in mapping.items():
        # Handle dot notation: componentId.propertyName for attachments
        if "." in source_key and isinstance(source_key, str):
            parts = source_key.split(".", 1)
            base_key, prop_name = parts[0], parts[1]
            if base_key not in data:
                continue
            raw_value = extract_attachment_property(data[base_key], prop_name)
        elif source_key in data:
            raw_value = data[source_key]
        else:
            continue
        if raw_value == "" or raw_value is None:
            continue
        if isinstance(targets, str):
            target_list = [targets] if targets.strip() else []
        elif isinstance(targets, list):
            target_list = [t for t in targets if isinstance(t, str) and t.strip()]
        else:
            continue
        for target in target_list:
            result[target] = raw_value
    return result


# D-17: Registry mapping YiDa component type to conversion function.
# D-18: Full support for all 22 YiDa component types.
TYPE_CONVERTERS: dict[str, Callable] = {
    "textField": _convert_text,
    "textareaField": _convert_text,
    "numberField": _convert_number,
    "radioField": _convert_text,
    "checkboxField": _convert_multiselect,
    "rateField": _convert_integer,
    "selectField": _convert_text,
    "multiSelectField": _convert_multiselect,
    "cascaderField": _convert_multiselect,
    "dateField": _convert_date,
    "dateRangeField": _convert_multiselect,  # returns array of timestamps
    "imageField": _convert_json_array,
    "attachmentField": _convert_json_array,
    "employeeField": _convert_employee,
    "departmentField": _convert_department,
    "tableField": _convert_subform,
    "countryRegionField": _convert_json_array,
    "addressField": _convert_address,
    "citySelectField": _convert_multiselect,
    "richTextField": _convert_text,
    "hyperlinkField": _convert_hyperlink,
    "associationField": _convert_association_form,
    "AssociationFormField": _convert_association_form,
}


def convert_by_type(value, component_type: str):
    """Convert a YiDa field value based on its component type.

    D-20: Unknown types fall back to text passthrough (no error).
    """
    converter = TYPE_CONVERTERS.get(component_type, _convert_text)
    try:
        return converter(value)
    except Exception:
        return _convert_text(value)


def _mapping_to_apply_form(mapping: dict) -> dict:
    """Convert tuple/str/list mapping values to str/list[str] for apply_field_mapping."""
    out: dict = {}
    for k, v in mapping.items():
        if isinstance(v, tuple):
            out[k] = _yida_id(v)
        else:
            out[k] = v
    return out


def build_kingdee_payload(
    instances: list[dict],
    field_mapping: dict[str, str | list[str]] | None = None,
    constant_fields: dict | None = None,
    entry_constant_fields: dict | None = None,
    entry_org_fields: list[str] | dict | None = None,
    subform_component_id: str | None = None,
    entry_id_yida_field: str | None = None,
    org_number: str | None = None,
) -> dict:
    """Build the Kingdee purchase order payload from YiDa form instances.

    Supports two modes:
    1. **Subform mode** (default): First instance provides header fields,
       entries are extracted from the subform component inside formData.
    2. **Multi-instance mode**: Each instance provides one entry row
       (backward compat when subform_component_id is empty).
    """
    if not instances:
        raise ValueError("No form instances provided")

    # Resolve parameters to module-level constants as defaults.
    _field_map = field_mapping if field_mapping is not None else YIDA_TO_KINGDEE_HEADER_MAP
    _constants = constant_fields if constant_fields is not None else _CONSTANT_FIELDS
    _entry_constants = entry_constant_fields if entry_constant_fields is not None else _ENTRY_CONSTANT_FIELDS
    _entry_orgs = entry_org_fields if entry_org_fields is not None else _ENTRY_ORG_FIELDS
    _subform_id = subform_component_id if subform_component_id is not None else SUBFORM_COMPONENT_ID
    _entry_id_field = entry_id_yida_field if entry_id_yida_field is not None else ENTRY_ID_YIDA_FIELD

    # Validate required fields.
    _validate_required_fields(
        instances,
        field_mapping=_field_map,
        subform_component_id=_subform_id,
    )

    # Extract header from first instance.
    first_form_data = instances[0].get("formData", {})
    _apply_map = _mapping_to_apply_form(_field_map)
    header_raw = apply_field_mapping(first_form_data, _apply_map)
    header: dict = {}
    for kd_field, raw_value in header_raw.items():
        if kd_field in _HEADER_DATE_FIELDS:
            header[kd_field] = _convert_timestamp_to_date(raw_value)
        else:
            header[kd_field] = raw_value

    # Add constant fields.
    header.update(_constants)

    # Resolve org_number: from constants or param.
    org_number_value = header.get("org_number") or org_number or "hnnl8888"

    # Build billentry list.
    billentry: list[dict] = []

    if _subform_id:
        # Subform mode: extract entries from subform rows in first instance.
        subform_data = first_form_data.get(_subform_id, [])
        if isinstance(subform_data, list):
            for row_idx, subform_row in enumerate(subform_data):
                # Skip rows where all required entry fields are empty.
                has_any_data = any(
                    subform_row.get(_yida_id(mv))
                    for _, mv in _field_map.items()
                    if _is_required(mv)
                )
                if not has_any_data:
                    continue
                entry = _build_entry(
                    subform_row, _field_map, _entry_constants, _entry_orgs, org_number_value
                )
                # Phase 9 / D-01: 1:N fan-out for entry fields.
                for kd_field, raw_value in apply_field_mapping(subform_row, _apply_map).items():
                    if kd_field not in entry and kd_field not in _ENTRY_DATE_FIELDS:
                        entry[kd_field] = raw_value
                # Copy deliverdate from header biztime if not in subform.
                deliverdate = entry.get("deliverdate", "")
                if not deliverdate:
                    entry["deliverdate"] = header.get("biztime", "")
                billentry.append(entry)
    else:
        # Multi-instance mode: each instance is one entry row (backward compat).
        for instance in instances:
            form_data = instance.get("formData", {})
            entry = _build_entry(
                form_data, _field_map, _entry_constants, _entry_orgs, org_number_value
            )
            # Phase 9 / D-01: 1:N fan-out for entry fields (multi-instance mode).
            for kd_field, raw_value in apply_field_mapping(form_data, _apply_map).items():
                if kd_field not in entry and kd_field not in _ENTRY_DATE_FIELDS:
                    entry[kd_field] = raw_value
            billentry.append(entry)

    header["billentry"] = billentry

    logger.info(
        "kingdee_payload_built",
        headerFields=list(_field_map.keys()),
        entryCount=len(billentry),
        subformMode=bool(_subform_id),
        header=header,
        billentry=billentry,
    )

    return {"data": [header]}


def _build_entry(
    form_data: dict,
    entry_map: dict,
    entry_constants: dict,
    entry_org_fields: list[str] | dict,
    org_number_value: str,
) -> dict:
    """Build a single billentry row from form data."""
    entry: dict = {}

    # Map entry fields from YiDa.
    for kingdee_field, mapping_value in entry_map.items():
        yida_component_id = _yida_id(mapping_value)
        # Handle dot notation for attachment property extraction:
        # e.g. "attachmentField_xxx.downloadUrl" extracts downloadUrl
        # from the first item of the attachment JSON array.
        if "." in yida_component_id and isinstance(yida_component_id, str):
            base_id, prop_name = yida_component_id.split(".", 1)
            raw_value = form_data.get(base_id, "")
            if raw_value:
                raw_value = extract_attachment_property(raw_value, prop_name)
        else:
            raw_value = form_data.get(yida_component_id, "")
        # Skip optional fields when empty (e.g. id for new orders).
        if not raw_value and not _is_required(mapping_value):
            continue
        if kingdee_field in _ENTRY_DATE_FIELDS:
            entry[kingdee_field] = _convert_timestamp_to_date(raw_value)
        else:
            entry[kingdee_field] = raw_value

    # Add entry-level constant fields.
    entry.update(entry_constants)

    # Set entry org fields from org_number.
    # Supports both list format (old) and dict format (new step-level config).
    if isinstance(entry_org_fields, dict):
        for org_field in entry_org_fields.keys():
            entry[org_field] = org_number_value
    else:
        for org_field in entry_org_fields:
            entry[org_field] = org_number_value

    return entry


def _validate_required_fields(
    instances: list[dict],
    field_mapping: dict | None = None,
    subform_component_id: str | None = None,
) -> None:
    """Validate that required mapped fields exist and are non-empty.

    Supports both mapping formats:
    - 1:1 (tuple or str): ``{kd_field: (yida_id, required)}`` or ``{kd_field: yida_id}``
    - 1:N (list): ``{yida_id: [kd_target1, kd_target2, ...]}`` — required=True
    """
    _field_map = field_mapping if field_mapping is not None else YIDA_TO_KINGDEE_HEADER_MAP
    _subform_id = subform_component_id if subform_component_id is not None else SUBFORM_COMPONENT_ID
    errors: list[str] = []

    # Normalize to a list of (component_id, required) pairs covering both formats.
    # Dot-notation values (e.g. "fujian1.downloadUrl") are split so that
    # validation checks the base component ID only, not the full dotted key.
    _validation_pairs: list[tuple[str, bool]] = []
    _has_1to1 = False
    for kingdee_field, mapping_value in _field_map.items():
        if isinstance(mapping_value, list):
            # 1:N format: key is yida source component id, value is list of kd targets.
            _validation_pairs.append((kingdee_field, True))
        else:
            _has_1to1 = True
            if not _is_required(mapping_value):
                continue
            comp_id = _yida_id(mapping_value)
            # For dot-notation, validate only the base component ID.
            if "." in comp_id and isinstance(comp_id, str):
                comp_id = comp_id.split(".", 1)[0]
            _validation_pairs.append((comp_id, True))

    for idx, instance in enumerate(instances):
        form_data = instance.get("formData", {})

        # Validate required header fields.
        for component_id, _ in _validation_pairs:
            value = form_data.get(component_id)
            if value is None or (isinstance(value, str) and value.strip() == ""):
                errors.append(
                    f"Instance {idx}: missing or empty header field '{component_id}'"
                )

        # Validate required entry fields. Subform is only required when the
        # mapping has 1:1 entries (legacy mode). For 1:N-only mappings the
        # subform is not used — header fields live in formData.
        if _subform_id and _has_1to1:
            subform_data = form_data.get(_subform_id, [])
            if isinstance(subform_data, list):
                if not subform_data:
                    errors.append(
                        f"Instance {idx}: subform '{_subform_id}' is empty"
                    )
                for row_idx, subform_row in enumerate(subform_data):
                    has_any_data = any(
                        subform_row.get(cid) for cid, _ in _validation_pairs
                    )
                    if not has_any_data:
                        continue
                    for component_id, _ in _validation_pairs:
                        value = subform_row.get(component_id)
                        if value is None or (isinstance(value, str) and value.strip() == ""):
                            errors.append(
                                f"Instance {idx} subform row {row_idx}: missing or empty field '{component_id}'"
                            )
        elif not _subform_id:
            for component_id, _ in _validation_pairs:
                value = form_data.get(component_id)
                if value is None or (isinstance(value, str) and value.strip() == ""):
                    errors.append(
                        f"Instance {idx}: missing or empty field '{component_id}'"
                    )

    if errors:
        error_msg = "Required fields missing: " + "; ".join(errors)
        logger.error("payload_validation_failed", errors=errors)
        raise ValueError(error_msg)


# ---------------------------------------------------------------------------
# Reverse transform: Kingdee → YiDa (for writeback after order creation)
# ---------------------------------------------------------------------------

def _convert_date_to_timestamp_ms(value) -> int | str:
    """Convert a date/datetime string from Kingdee to millisecond timestamp for YiDa.

    Kingdee returns dates like '2026-04-23 00:00:00' or '2026-04-23'.
    YiDa date components expect millisecond timestamps.
    """
    if isinstance(value, (int, float)):
        return int(value)
    if isinstance(value, str) and value:
        for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
            try:
                dt = datetime.strptime(value, fmt).replace(tzinfo=timezone.utc)
                return int(dt.timestamp() * 1000)
            except ValueError:
                continue
    return value


# Aliases: Kingdee query API returns different field names than the add API.
# e.g. add API uses "material_number" but query returns "materialnumber".
_KINGDEE_QUERY_HEADER_ALIASES: dict[str, str] = {
    "providersuppliernumber": "supplier_number",
    "operatornumber": "operator_operatornumber",
}
_KINGDEE_QUERY_ENTRY_ALIASES: dict[str, str] = {
    "materialnumber": "material_number",
    "warehousenumber": "warehouse_number",
}


def reverse_transform_to_yida(
    kingdee_row: dict,
    field_mapping: dict[str, str | list[str]] | None = None,
    subform_component_id: str | None = None,
) -> dict:
    """Transform a Kingdee query result row back to YiDa formData format.

    Reverse-maps Kingdee field names to YiDa component IDs using
    the inverse of the forward mapping tables.

    When ``field_mapping`` is provided, it is used for both header and entry
    field lookups (single mapping table, bidirectional).  When omitted, the
    hardcoded ``YIDA_TO_KINGDEE_HEADER_MAP`` / ``ENTRY_MAP`` are used for
    backward compatibility.

    Args:
        kingdee_row: A single row from Kingdee query result (contains
            header fields and a ``billentry`` list).
        field_mapping: User-configured mapping ``{kingdee_field: yida_component_id}``.
            If provided, overrides both header and entry hardcoded maps.
        subform_component_id: YiDa subform component ID for entry rows.
            If omitted, falls back to ``SUBFORM_COMPONENT_ID`` constant.

    Returns:
        Dict of YiDa formData suitable for the upsert API, including
        the subform component populated with entry rows.
    """
    # When user-configured field_mapping is provided, use it for both header
    # and entry lookups (the same dict covers both — Kingdee responses
    # naturally separate header fields from billentry).
    if field_mapping is not None:
        _header_map = field_mapping
        _entry_map = field_mapping
    else:
        _header_map = YIDA_TO_KINGDEE_HEADER_MAP
        _entry_map = YIDA_TO_KINGDEE_ENTRY_MAP

    _subform_id = subform_component_id if subform_component_id is not None else SUBFORM_COMPONENT_ID

    form_data: dict = {}

    # Map header fields (kingdee_row top-level keys → yida component IDs).
    for kingdee_field, value in kingdee_row.items():
        if kingdee_field in ("billentry",):
            continue
        # Normalize Kingdee query field name to mapping key.
        lookup = _KINGDEE_QUERY_HEADER_ALIASES.get(kingdee_field, kingdee_field)
        if lookup in _header_map:
            mapping_value = _header_map[lookup]
            if isinstance(mapping_value, list):
                yida_ids = [y for y in mapping_value if y]
            else:
                yida_id = _yida_id(mapping_value)
                yida_ids = [yida_id] if yida_id else []
            for yida_id in yida_ids:
                if yida_id.startswith("dateField_"):
                    value = _convert_date_to_timestamp_ms(value)
                form_data[yida_id] = value

    # Map billentry rows → YiDa subform format.
    billentry = kingdee_row.get("billentry") or []
    subform_rows: list[dict] = []
    for entry_row in billentry:
        subform_row: dict = {}
        for kingdee_field, value in entry_row.items():
            # Normalize Kingdee query field name to mapping key.
            lookup = _KINGDEE_QUERY_ENTRY_ALIASES.get(kingdee_field, kingdee_field)
            if lookup in _entry_map:
                mapping_value = _entry_map[lookup]
                if isinstance(mapping_value, list):
                    yida_ids = [y for y in mapping_value if y]
                else:
                    yida_id = _yida_id(mapping_value)
                    yida_ids = [yida_id] if yida_id else []
                for yida_id in yida_ids:
                    if yida_id.startswith("dateField_"):
                        value = _convert_date_to_timestamp_ms(value)
                    subform_row[yida_id] = value
        subform_rows.append(subform_row)

    if subform_rows:
        form_data[_subform_id] = subform_rows

    logger.info(
        "reverse_transform_complete",
        headerFields=len(form_data) - (1 if _subform_id in form_data else 0),
        entryCount=len(subform_rows),
        customMapping=field_mapping is not None,
        formData=form_data,
    )
    return form_data


def filter_writeback_fields(
    form_data: dict,
    writeback_fields: list[str] | None,
    subform_component_id: str = "",
) -> dict:
    """Filter form_data to only include specified Yida component IDs.

    When writeback_fields is empty/None, returns form_data unchanged (backward compat).
    For subform entries (list of dicts), filters each row's keys.
    """
    if not writeback_fields:
        return form_data

    allowed = set(writeback_fields)
    filtered = {}
    for key, value in form_data.items():
        if key == subform_component_id and isinstance(value, list):
            filtered_rows = [
                {k: v for k, v in row.items() if k in allowed}
                for row in value
            ]
            filtered[key] = filtered_rows
        elif key in allowed:
            filtered[key] = value

    logger.info(
        "writeback_fields_filtered",
        originalFields=len(form_data),
        filteredFields=len(filtered),
        configuredFields=len(writeback_fields),
    )
    return filtered
