"""Phase 9: 1:N field mapping execution-path unit tests.

Per W4 (test file split): this file covers the 4 execution paths.
Helper + Pydantic tests are in `tests/test_field_mapping_utils.py`.
Migration + e2e tests are in `tests/test_one_to_many_field_mapping.py`.
"""
import json

from app.services.transform import (
    apply_field_mapping,
    build_kingdee_payload,
    extract_attachment_property,
    reverse_transform_to_yida,
)
from app.services.step_executor import (
    resolve_references,
    _is_attachment_data,
    _expand_attachment_to_row,
)
from app.routers.yida_writeback import _build_form_data


# --- Sample YiDa attachment data ---

_ATTACHMENT_SAMPLE = [
    {
        "downloadUrl": "https://example.com/file.jpg?type=download",
        "fileUuid": "APP_XXX_FILE_UUID_123",
        "name": "供应商新建流程.jpg",
        "previewUrl": "https://example.com/file.jpg?type=open",
        "size": 285300,
        "url": "https://example.com/file.jpg?type=download",
    }
]


# --- 1. apply_field_mapping tests ---

def test_apply_field_mapping_1toN_fanout():
    """1:N: one source value -> multiple target fields, all set to same value."""
    result = apply_field_mapping({"a": "1"}, {"a": ["t1", "t2", "t3"]})
    assert result == {"t1": "1", "t2": "1", "t3": "1"}


def test_apply_field_mapping_1to1_backward_compat():
    """1:1 backward compat: str value still works."""
    result = apply_field_mapping({"a": "1"}, {"a": "t1"})
    assert result == {"t1": "1"}


def test_apply_field_mapping_empty_list_skipped():
    result = apply_field_mapping({"a": "1"}, {"a": []})
    assert result == {}


def test_apply_field_mapping_missing_source_skipped():
    result = apply_field_mapping({"a": "1"}, {"b": ["t1"]})
    assert result == {}


def test_apply_field_mapping_empty_value_skipped():
    result = apply_field_mapping({"a": ""}, {"a": ["t1"]})
    assert result == {}


def test_apply_field_mapping_mixed_1toN_and_1to1():
    """Some keys use 1:N list form, others use 1:1 str form (defense in depth)."""
    result = apply_field_mapping(
        {"a": "1", "b": "2"},
        {"a": ["t1", "t2"], "b": "t3"},
    )
    assert result == {"t1": "1", "t2": "1", "t3": "2"}


# --- 2. build_kingdee_payload 1:N path (W5) ---

def test_build_kingdee_payload_1toN_produces_actual_values():
    """W5 regression test: 1:N fan-out produces real values, NOT empty strings (B1 fix)."""
    instances = [{"formData": {"textField_a": "v1"}}]
    result = build_kingdee_payload(
        instances, field_mapping={"textField_a": ["kd1", "kd2"]}
    )
    assert "data" in result
    header = result["data"][0]
    assert header.get("kd1") == "v1", f"kd1 not set: {header}"
    assert header.get("kd2") == "v1", f"kd2 not set: {header}"


# --- 3. reverse_transform_to_yida tests ---

def test_reverse_transform_1toN_list_form():
    result = reverse_transform_to_yida(
        {"billno": "X", "materialnumber": "M1"},
        field_mapping={"billno": ["f1", "f2"], "materialnumber": "m1"},
        subform_component_id="",
    )
    assert result == {"f1": "X", "f2": "X", "m1": "M1"}


def test_reverse_transform_1to1_str_form():
    """Backward compat: str value still works."""
    result = reverse_transform_to_yida(
        {"billno": "X"},
        field_mapping={"billno": "f1"},
        subform_component_id="",
    )
    assert result == {"f1": "X"}


# --- 4. resolve_references (D-05) tests ---

def test_resolve_references_list_first_non_empty():
    """D-05: list -> first non-empty element."""
    ctx = {"step1": {"field": ["v1", "v2", "v3"]}}
    assert resolve_references("${step1.field}", ctx) == "v1"


def test_resolve_references_list_skips_empty_strings():
    ctx = {"step1": {"field": ["", "v2", "v3"]}}
    assert resolve_references("${step1.field}", ctx) == "v2"


def test_resolve_references_list_skips_none():
    ctx = {"step1": {"field": [None, "v2"]}}
    assert resolve_references("${step1.field}", ctx) == "v2"


def test_resolve_references_empty_list_resolves_to_empty_string():
    ctx = {"step1": {"field": []}}
    assert resolve_references("${step1.field}", ctx) == ""


def test_resolve_references_string_passthrough():
    ctx = {"step1": {"field": "v1"}}
    assert resolve_references("${step1.field}", ctx) == "v1"


def test_resolve_references_unresolved_left_as_is():
    ctx = {"step1": {"field": "v1"}}
    assert resolve_references("${stepX.field}", ctx) == "${stepX.field}"


# --- 5. _build_form_data tests ---

def test_build_form_data_1to1_legacy():
    assert _build_form_data({"f1": "v1"}) == {"f1": "v1"}


def test_build_form_data_1toN_single_element_unwraps():
    """Canonical post-validator form: single-element list unwraps to flat value."""
    assert _build_form_data({"f1": ["v1"]}) == {"f1": "v1"}


def test_build_form_data_1toN_multi_element_emits_suffixed_keys():
    """Multi-element list (defense in depth): first at source, rest suffixed."""
    result = _build_form_data({"f1": ["v1", "v2", "v3"]})
    assert result == {"f1": "v1", "f1_2": "v2", "f1_3": "v3"}


def test_build_form_data_empty_key_skipped():
    assert _build_form_data({"": "v1"}) == {}


def test_build_form_data_preserves_none_value():
    assert _build_form_data({"f1": None}) == {"f1": None}


# --- 6. extract_attachment_property tests ---

def test_extract_attachment_property_download_url():
    result = extract_attachment_property(_ATTACHMENT_SAMPLE, "downloadUrl")
    assert result == "https://example.com/file.jpg?type=download"


def test_extract_attachment_property_name():
    result = extract_attachment_property(_ATTACHMENT_SAMPLE, "name")
    assert result == "供应商新建流程.jpg"


def test_extract_attachment_property_file_uuid():
    result = extract_attachment_property(_ATTACHMENT_SAMPLE, "fileUuid")
    assert result == "APP_XXX_FILE_UUID_123"


def test_extract_attachment_property_size():
    result = extract_attachment_property(_ATTACHMENT_SAMPLE, "size")
    assert result == 285300


def test_extract_attachment_property_count():
    result = extract_attachment_property(_ATTACHMENT_SAMPLE, "__count__")
    assert result == 1


def test_extract_attachment_property_count_multiple():
    multi = _ATTACHMENT_SAMPLE + [{"downloadUrl": "b.pdf", "name": "b.pdf", "size": 100}]
    result = extract_attachment_property(multi, "__count__")
    assert result == 2


def test_extract_attachment_property_from_json_string():
    """YiDa often returns attachment data as a JSON string."""
    raw_str = json.dumps(_ATTACHMENT_SAMPLE)
    result = extract_attachment_property(raw_str, "name")
    assert result == "供应商新建流程.jpg"


def test_extract_attachment_property_empty_returns_empty():
    assert extract_attachment_property("", "downloadUrl") == ""
    assert extract_attachment_property(None, "downloadUrl") == ""


def test_extract_attachment_property_empty_list_returns_empty():
    assert extract_attachment_property([], "downloadUrl") == ""


def test_extract_attachment_property_missing_property_returns_empty():
    assert extract_attachment_property(_ATTACHMENT_SAMPLE, "nonexistent") == ""


# --- 7. apply_field_mapping dot-notation tests ---

def test_apply_field_mapping_dot_notation_extracts_attachment_property():
    """Dot notation in source_key extracts specific property from attachment JSON."""
    data = {"attachmentField_xxx": _ATTACHMENT_SAMPLE}
    result = apply_field_mapping(
        data,
        {"attachmentField_xxx.downloadUrl": "fujian1_url"},
    )
    assert result == {"fujian1_url": "https://example.com/file.jpg?type=download"}


def test_apply_field_mapping_dot_notation_multiple_properties():
    """Multiple dot-notation sources extract different properties from same attachment."""
    data = {"fujian1": _ATTACHMENT_SAMPLE}
    result = apply_field_mapping(
        data,
        {
            "fujian1.downloadUrl": "fujian1_url",
            "fujian1.name": "fujian1_name",
            "fujian1.fileUuid": "fujian1_id",
            "fujian1.size": "fujian1_size",
        },
    )
    assert result["fujian1_url"] == "https://example.com/file.jpg?type=download"
    assert result["fujian1_name"] == "供应商新建流程.jpg"
    assert result["fujian1_id"] == "APP_XXX_FILE_UUID_123"
    assert result["fujian1_size"] == 285300


def test_apply_field_mapping_dot_notation_from_json_string():
    """Dot notation works when attachment data is a JSON string (common YiDa format)."""
    data = {"fujian1": json.dumps(_ATTACHMENT_SAMPLE)}
    result = apply_field_mapping(
        data,
        {"fujian1.downloadUrl": "fujian1_url"},
    )
    assert result == {"fujian1_url": "https://example.com/file.jpg?type=download"}


def test_apply_field_mapping_dot_notation_count_pseudo_property():
    """__count__ pseudo-property returns attachment count."""
    data = {"fujian1": _ATTACHMENT_SAMPLE * 3}
    result = apply_field_mapping(data, {"fujian1.__count__": "fujian1_number"})
    assert result == {"fujian1_number": 3}


def test_apply_field_mapping_dot_notation_missing_base_skipped():
    """If the base component ID is not in data, the mapping is skipped."""
    result = apply_field_mapping(
        {"otherField": "val"},
        {"nonexistent.downloadUrl": "url"},
    )
    assert result == {}


def test_apply_field_mapping_dot_notation_empty_attachment_skipped():
    """Empty attachment value is skipped (consistent with normal field behavior)."""
    result = apply_field_mapping(
        {"fujian1": ""},
        {"fujian1.downloadUrl": "url"},
    )
    assert result == {}


# --- 8. build_kingdee_payload attachment dot-notation tests ---

def test_build_kingdee_payload_attachment_dot_notation_in_entry():
    """Attachment dot notation works in subform entry fields."""
    subform_id = "tableField_sub"
    instances = [{
        "formData": {
            "textField_mat": "HDR_MAT",
            "fujian1": _ATTACHMENT_SAMPLE,
            subform_id: [
                {
                    "textField_mat": "MAT01",
                    "fujian1": _ATTACHMENT_SAMPLE,
                },
            ],
        },
    }]
    field_mapping = {
        "material_number": "textField_mat",
        "fujian1_url": "fujian1.downloadUrl",
        "fujian1_name": "fujian1.name",
        "fujian1_id": "fujian1.fileUuid",
        "fujian1_size": "fujian1.size",
    }
    result = build_kingdee_payload(
        instances,
        field_mapping=field_mapping,
        subform_component_id=subform_id,
    )
    entries = result["data"][0]["billentry"]
    assert len(entries) >= 1
    entry = entries[0]
    assert entry["material_number"] == "MAT01"
    assert entry["fujian1_url"] == "https://example.com/file.jpg?type=download"
    assert entry["fujian1_name"] == "供应商新建流程.jpg"
    assert entry["fujian1_id"] == "APP_XXX_FILE_UUID_123"
    assert entry["fujian1_size"] == 285300


# --- 9. _is_attachment_data tests ---

def test_is_attachment_data_list_of_dicts():
    assert _is_attachment_data(_ATTACHMENT_SAMPLE) is True


def test_is_attachment_data_empty_list():
    assert _is_attachment_data([]) is False


def test_is_attachment_data_string():
    assert _is_attachment_data("hello") is False


def test_is_attachment_data_none():
    assert _is_attachment_data(None) is False


def test_is_attachment_data_plain_list():
    assert _is_attachment_data(["a", "b"]) is False


# --- 10. _expand_attachment_to_row tests ---

def test_expand_attachment_all_fields():
    row = {}
    _expand_attachment_to_row(
        row, "fujian1",
        ["fujian1_url", "fujian1_name", "fujian1_number", "fujian1_id", "fujian1_size"],
        _ATTACHMENT_SAMPLE,
        extract_attachment_property,
    )
    assert row == {
        "fujian1_url": "https://example.com/file.jpg?type=download",
        "fujian1_name": "供应商新建流程.jpg",
        "fujian1_number": 1,
        "fujian1_id": "APP_XXX_FILE_UUID_123",
        "fujian1_size": 285300,
    }


def test_expand_attachment_subset_of_fields():
    """Only expand fields that match the naming convention."""
    row = {}
    _expand_attachment_to_row(
        row, "fujian1",
        ["fujian1_url", "fujian1_name", "fujian1_number"],
        _ATTACHMENT_SAMPLE,
        extract_attachment_property,
    )
    assert row == {
        "fujian1_url": "https://example.com/file.jpg?type=download",
        "fujian1_name": "供应商新建流程.jpg",
        "fujian1_number": 1,
    }
    assert "fujian1_id" not in row


def test_expand_attachment_ignores_non_matching_fields():
    """Fields that don't follow {table_name}_{suffix} are ignored."""
    row = {}
    _expand_attachment_to_row(
        row, "fujian1",
        ["fujian1_url", "other_field", "random"],
        _ATTACHMENT_SAMPLE,
        extract_attachment_property,
    )
    assert "fujian1_url" in row
    assert "other_field" not in row
    assert "random" not in row


# --- 11. JSON string edge cases (real YiDa format) ---

def test_is_attachment_data_json_string():
    """YiDa returns attachment data as a JSON-encoded string."""
    raw = json.dumps(_ATTACHMENT_SAMPLE)
    assert _is_attachment_data(raw) is True


def test_is_attachment_data_non_attachment_json_string():
    assert _is_attachment_data('{"key": "value"}') is False


def test_expand_attachment_from_json_string():
    """Auto-expansion works even when attachment data is a JSON string."""
    raw = json.dumps(_ATTACHMENT_SAMPLE)
    row = {}
    _expand_attachment_to_row(
        row, "fujian1",
        ["fujian1_url", "fujian1_name", "fujian1_number"],
        raw,
        extract_attachment_property,
    )
    assert row["fujian1_url"] == "https://example.com/file.jpg?type=download"
    assert row["fujian1_name"] == "供应商新建流程.jpg"
    assert row["fujian1_number"] == 1


def test_convert_json_array_parses_string():
    """_convert_json_array should parse JSON strings into lists."""
    from app.services.transform import _convert_json_array
    raw = json.dumps(_ATTACHMENT_SAMPLE)
    result = _convert_json_array(raw)
    assert isinstance(result, list)
    assert len(result) == 1
    assert result[0]["name"] == "供应商新建流程.jpg"


def test_convert_json_array_list_passthrough():
    """_convert_json_array passes through already-parsed lists."""
    from app.services.transform import _convert_json_array
    result = _convert_json_array(_ATTACHMENT_SAMPLE)
    assert result is _ATTACHMENT_SAMPLE


# --- 12. Dict format in subtable_field_groups ---

def test_expand_attachment_dict_format_explicit_mapping():
    """Dict format: explicit mapping of Kingdee field → attachment property."""
    # Simulates: subtable_field_groups = {"fujian1": {"fujian1_url": "downloadUrl", ...}}
    from app.services.transform import extract_attachment_property as ep
    # This test verifies the dict-format logic directly
    row = {}
    attachment_mapping = {
        "fujian1_url": "downloadUrl",
        "fujian1_name": "name",
        "fujian1_number": "__count__",
        "fujian1_previewurl": "previewUrl",
    }
    for kd_field, prop_name in attachment_mapping.items():
        val = ep(_ATTACHMENT_SAMPLE, prop_name)
        if val != "" and val is not None:
            row[kd_field] = val
    assert row == {
        "fujian1_url": "https://example.com/file.jpg?type=download",
        "fujian1_name": "供应商新建流程.jpg",
        "fujian1_number": 1,
        "fujian1_previewurl": "https://example.com/file.jpg?type=open",
    }


def test_expand_attachment_dict_format_from_json_string():
    """Dict format works with JSON string (real YiDa format)."""
    from app.services.transform import extract_attachment_property as ep
    raw = json.dumps(_ATTACHMENT_SAMPLE)
    row = {}
    for kd_field, prop_name in {
        "fujian1_url": "downloadUrl",
        "fujian1_previewurl": "previewUrl",
    }.items():
        val = ep(raw, prop_name)
        if val != "" and val is not None:
            row[kd_field] = val
    assert row["fujian1_url"] == "https://example.com/file.jpg?type=download"
    assert row["fujian1_previewurl"] == "https://example.com/file.jpg?type=open"
