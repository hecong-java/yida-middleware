"""Phase 9: 1:N field mapping helper utility + Pydantic schema unit tests.

Per W4 (test file split): this file covers the helper and the 4 schemas.
Execution-path tests are in `tests/test_field_mapping_execution.py`.
Migration + e2e tests are in `tests/test_one_to_many_field_mapping.py`.
"""
import pytest

from app.admin.field_mapping_utils import (
    normalize_field_mapping,
    MAX_TARGETS_PER_SOURCE,
)
from app.admin.writeback_rules import WritebackRuleCreate, WritebackRuleUpdate
from app.admin.schemes import SchemeUpdate, StepConfig


# --- 1. normalize_field_mapping tests ---

def test_normalize_none_returns_empty_dict():
    assert normalize_field_mapping(None) == {}


def test_normalize_legacy_1to1_wraps_in_list():
    """Backward compat: 1:1 input must be wrapped in 1-element list."""
    assert normalize_field_mapping({"a": "1"}) == {"a": ["1"]}


def test_normalize_1toN_passes_through():
    assert normalize_field_mapping({"a": ["1", "2", "3"]}) == {"a": ["1", "2", "3"]}


def test_normalize_dedup_preserves_order():
    assert normalize_field_mapping({"a": ["1", "2", "1", "3"]}) == {"a": ["1", "2", "3"]}


def test_normalize_skips_empty_string_values():
    assert normalize_field_mapping({"a": ""}) == {}


def test_normalize_skips_empty_list_values():
    assert normalize_field_mapping({"a": []}) == {}


def test_normalize_skips_non_string_keys():
    result = normalize_field_mapping({"a": "1", 42: "2", "": "3"})
    assert result == {"a": ["1"]}


def test_normalize_rejects_non_dict_input():
    with pytest.raises(ValueError, match="must be a dict"):
        normalize_field_mapping("not a dict")
    with pytest.raises(ValueError, match="must be a dict"):
        normalize_field_mapping([1, 2, 3])


def test_normalize_over_limit_raises_value_error():
    too_many = ["t" + str(i) for i in range(MAX_TARGETS_PER_SOURCE + 1)]
    with pytest.raises(ValueError, match="超过上限"):
        normalize_field_mapping({"a": too_many})


def test_max_targets_constant_is_50():
    assert MAX_TARGETS_PER_SOURCE == 50


# --- 2. Pydantic schema tests ---

def test_writeback_rule_create_accepts_legacy_1to1():
    """Backward compat: 1:1 input is normalized to list form on storage."""
    rule = WritebackRuleCreate(
        name="r1", yida_app_type="A", yida_form_uuid="U",
        yida_system_token="S", yida_user_id="I",
        field_mapping_json={"f1": "v1"},
    )
    assert rule.field_mapping_json == {"f1": ["v1"]}


def test_writeback_rule_create_accepts_1toN():
    rule = WritebackRuleCreate(
        name="r1", yida_app_type="A", yida_form_uuid="U",
        yida_system_token="S", yida_user_id="I",
        field_mapping_json={"f1": ["v1", "v2", "v3"]},
    )
    assert rule.field_mapping_json == {"f1": ["v1", "v2", "v3"]}


def test_writeback_rule_update_preserves_none():
    u = WritebackRuleUpdate()
    assert u.field_mapping_json is None


def test_writeback_rule_update_normalizes_1to1():
    u = WritebackRuleUpdate(field_mapping_json={"a": "b"})
    assert u.field_mapping_json == {"a": ["b"]}


def test_scheme_update_preserves_none():
    s = SchemeUpdate()
    assert s.field_mapping is None


def test_scheme_update_normalizes_1to1():
    s = SchemeUpdate(field_mapping={"k1": "v1", "k2": ["a", "b"]})
    assert s.field_mapping == {"k1": ["v1"], "k2": ["a", "b"]}


def test_step_config_normalizes_1to1():
    sc = StepConfig(field_mapping={"x": "y"})
    assert sc.field_mapping == {"x": ["y"]}


def test_step_config_accepts_1toN():
    sc = StepConfig(field_mapping={"x": ["y1", "y2"]})
    assert sc.field_mapping == {"x": ["y1", "y2"]}
