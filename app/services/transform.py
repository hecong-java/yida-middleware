"""Field mapping and Kingdee payload assembly.

Maps YiDa formData component IDs to Kingdee purchase order fields.
Builds the full nested JSON payload including the billentry array.
"""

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


def build_kingdee_payload(instances: list[dict]) -> dict:
    """Build the Kingdee purchase order payload from YiDa form instances.

    Per D-03: single group -- all instances form one purchase order.
    Per D-04: first instance provides header fields, all instances
    contribute one billentry row each.

    Args:
        instances: List of form instance dicts, each with a formData key.

    Returns:
        Full Kingdee payload dict with ``{"data": [{...}]}`` structure.

    Raises:
        ValueError: If required mapped fields are missing or empty.
    """
    if not instances:
        raise ValueError("No form instances provided")

    # Per D-09: validate required fields exist and are non-empty in every instance.
    _validate_required_fields(instances)

    # Extract header from first instance (per D-04).
    first_form_data = instances[0].get("formData", {})
    header = {}
    for kingdee_field, yida_component_id in YIDA_TO_KINGDEE_HEADER_MAP.items():
        header[kingdee_field] = first_form_data.get(yida_component_id, "")

    # Add constant fields.
    header.update(_CONSTANT_FIELDS)

    # Build billentry list: one entry per instance.
    billentry: list[dict] = []
    org_number_value = header.get("org_number", "")

    for instance in instances:
        form_data = instance.get("formData", {})
        entry: dict = {}

        # Map entry fields from YiDa.
        for kingdee_field, yida_component_id in YIDA_TO_KINGDEE_ENTRY_MAP.items():
            entry[kingdee_field] = form_data.get(yida_component_id, "")

        # Set entry org fields from header org_number.
        for org_field in _ENTRY_ORG_FIELDS:
            entry[org_field] = org_number_value

        billentry.append(entry)

    header["billentry"] = billentry

    logger.info(
        "kingdee_payload_built",
        headerFields=list(YIDA_TO_KINGDEE_HEADER_MAP.keys()),
        entryCount=len(billentry),
    )

    return {"data": [header]}


def _validate_required_fields(instances: list[dict]) -> None:
    """Validate that all mapped fields exist and are non-empty in every instance.

    Per D-09: raises ValueError listing which fields are missing from which instance.

    Args:
        instances: List of form instance dicts.

    Raises:
        ValueError: With details of missing fields per instance.
    """
    all_required_ids = set(YIDA_TO_KINGDEE_HEADER_MAP.values()) | set(
        YIDA_TO_KINGDEE_ENTRY_MAP.values()
    )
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
