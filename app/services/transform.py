"""Field mapping and Kingdee payload assembly.

Maps YiDa formData component IDs to Kingdee purchase order fields.
Builds the full nested JSON payload including the billentry array.
"""

from collections.abc import Callable

import structlog

logger = structlog.get_logger("app.services.transform")

# Maps YiDa formData component IDs to Kingdee header fields.
# Values are placeholder field IDs -- user provides actual IDs at deployment.
YIDA_TO_KINGDEE_HEADER_MAP: dict[str, str] = {
    "org_number": "textField_org_number",
    "supplier_number": "textField_supplier_number",
    "biztime": "textField_biztime",
}

# Maps YiDa formData component IDs to Kingdee billentry fields.
YIDA_TO_KINGDEE_ENTRY_MAP: dict[str, str] = {
    "material_number": "textField_material_number",
    "qty": "numberField_qty",
    "unit_number": "textField_unit_number",
    "deliverdate": "textField_deliverdate",
}

# Constant fields for Kingdee purchase order payload (per D-07).
_CONSTANT_FIELDS: dict = {
    "billtype_number": "pm_PurOrderBill_STD_BT_S",
    "biztype_number": "110",
    "ownertype": "bos_org",
    "linetype_number": "010",
    "discounttype": "NULL",  # STRING "NULL", not JSON null
    "settlecurrency_number": "CNY",
    "paymode": "CREDIT",
    "exratetable_number": "ERT-01",
    "exchangerate": "1",
}

# Entry-level constant fields that copy from header org_number.
_ENTRY_ORG_FIELDS: list[str] = [
    "entryreqorg_number",
    "entryrecorg_number",
    "entrysettleorg_number",
    "owner_number",
]

# Default subform component ID and entry ID field for backward compatibility.
SUBFORM_COMPONENT_ID: str = ""
ENTRY_ID_YIDA_FIELD: str = ""


# --- Type Conversion Registry (D-16, D-17) ---


def _convert_timestamp_to_date(value) -> str:
    """Convert timestamp (milliseconds) or ISO date string to YYYY-MM-DD."""
    if value is None or value == "":
        return ""
    if isinstance(value, (int, float)):
        from datetime import datetime
        return datetime.fromtimestamp(value / 1000).strftime("%Y-%m-%d")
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
    """Convert imageField/attachmentField (JSONArray) -- passthrough."""
    return value if isinstance(value, list) else []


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
    "associationField": _convert_json_array,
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


def build_kingdee_payload(
    instances: list[dict],
    header_mapping: dict[str, str] | None = None,
    entry_mapping: dict[str, str] | None = None,
    constant_fields: dict | None = None,
    entry_constant_fields: dict | None = None,
    entry_org_fields: list[str] | None = None,
    subform_component_id: str | None = None,
    entry_id_yida_field: str | None = None,
    org_number: str | None = None,
) -> dict:
    """Build the Kingdee purchase order payload from YiDa form instances.

    Per D-03: single group -- all instances form one purchase order.
    Per D-04: first instance provides header fields, all instances
    contribute one billentry row each.

    Args:
        instances: List of form instance dicts, each with a formData key.
        header_mapping: Kingdee field -> YiDa component ID for header fields.
        entry_mapping: Kingdee field -> YiDa component ID for entry fields.
        constant_fields: Constant fields injected into every header.
        entry_constant_fields: Constant fields injected into every entry.
        entry_org_fields: Entry fields that copy the header org_number value.
        subform_component_id: YiDa subform component ID (unused in forward sync).
        entry_id_yida_field: YiDa field for entry ID (unused in forward sync).
        org_number: Organization number override (replaces header-derived value).

    Returns:
        Full Kingdee payload dict with ``{"data": [{...}]}`` structure.

    Raises:
        ValueError: If required mapped fields are missing or empty.
    """
    if not instances:
        raise ValueError("No form instances provided")

    # Resolve parameters to module-level constants as defaults.
    _header_map = header_mapping if header_mapping is not None else YIDA_TO_KINGDEE_HEADER_MAP
    _entry_map = entry_mapping if entry_mapping is not None else YIDA_TO_KINGDEE_ENTRY_MAP
    _constants = constant_fields if constant_fields is not None else _CONSTANT_FIELDS
    _entry_constants = entry_constant_fields if entry_constant_fields is not None else {}
    _entry_orgs = entry_org_fields if entry_org_fields is not None else _ENTRY_ORG_FIELDS
    _subform_id = subform_component_id if subform_component_id is not None else SUBFORM_COMPONENT_ID
    _entry_id_field = entry_id_yida_field if entry_id_yida_field is not None else ENTRY_ID_YIDA_FIELD
    _org_number = org_number if org_number is not None else "hnnl8888"

    # Per D-09: validate required fields exist and are non-empty in every instance.
    _validate_required_fields(
        instances,
        header_mapping=_header_map,
        entry_mapping=_entry_map,
        subform_component_id=_subform_id,
    )

    # Extract header from first instance (per D-04).
    first_form_data = instances[0].get("formData", {})
    header = {}
    for kingdee_field, yida_component_id in _header_map.items():
        header[kingdee_field] = first_form_data.get(yida_component_id, "")

    # Add constant fields.
    header.update(_constants)

    # Build billentry list: one entry per instance.
    billentry: list[dict] = []
    org_number_value = _org_number

    for instance in instances:
        form_data = instance.get("formData", {})
        entry: dict = {}

        # Map entry fields from YiDa.
        for kingdee_field, yida_component_id in _entry_map.items():
            entry[kingdee_field] = form_data.get(yida_component_id, "")

        # Add entry-level constant fields.
        entry.update(_entry_constants)

        # Set entry org fields from org_number.
        for org_field in _entry_orgs:
            entry[org_field] = org_number_value

        billentry.append(entry)

    header["billentry"] = billentry

    logger.info(
        "kingdee_payload_built",
        headerFields=list(_header_map.keys()),
        entryCount=len(billentry),
    )

    return {"data": [header]}


def _validate_required_fields(
    instances: list[dict],
    header_mapping: dict[str, str] | None = None,
    entry_mapping: dict[str, str] | None = None,
    subform_component_id: str | None = None,
) -> None:
    """Validate that all mapped fields exist and are non-empty in every instance.

    Per D-09: raises ValueError listing which fields are missing from which instance.

    Args:
        instances: List of form instance dicts.
        header_mapping: Kingdee field -> YiDa component ID for header fields.
        entry_mapping: Kingdee field -> YiDa component ID for entry fields.
        subform_component_id: YiDa subform component ID (unused in validation).

    Raises:
        ValueError: With details of missing fields per instance.
    """
    _header_map = header_mapping if header_mapping is not None else YIDA_TO_KINGDEE_HEADER_MAP
    _entry_map = entry_mapping if entry_mapping is not None else YIDA_TO_KINGDEE_ENTRY_MAP
    all_required_ids = set(_header_map.values()) | set(_entry_map.values())
    errors: list[str] = []

    for idx, instance in enumerate(instances):
        form_data = instance.get("formData", {})
        for component_id in sorted(all_required_ids):
            value = form_data.get(component_id)
            if value is None or (isinstance(value, str) and value.strip() == ""):
                errors.append(
                    f"Instance {idx}: missing or empty field '{component_id}'"
                )

    if errors:
        error_msg = "Required fields missing: " + "; ".join(errors)
        logger.error("payload_validation_failed", errors=errors)
        raise ValueError(error_msg)
