"""Phase 9: 1:N field mapping execution-path unit tests.

Per W4 (test file split): this file covers the 4 execution paths.
Helper + Pydantic tests are in `tests/test_field_mapping_utils.py`.
Migration + e2e tests are in `tests/test_one_to_many_field_mapping.py`.
"""
from app.services.transform import (
    apply_field_mapping,
    build_kingdee_payload,
    reverse_transform_to_yida,
)
from app.services.step_executor import resolve_references
from app.routers.yida_writeback import _build_form_data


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
