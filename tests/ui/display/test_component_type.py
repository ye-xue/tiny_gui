#!/usr/bin/env python
from tiny_gui.ui.enums import ComponentType, DialogType, MessageType


def test_component_type_values():
    assert ComponentType.DEFAULT.value == "default"
    assert ComponentType.PRIMARY.value == "primary"
    assert ComponentType.SUCCESS.value == "success"
    assert ComponentType.WARNING.value == "warning"
    assert ComponentType.ERROR.value == "error"
    assert ComponentType.INFO.value == "info"
    assert ComponentType.CONFIRM.value == "confirm"


def test_component_type_comparison():
    assert ComponentType.ERROR == ComponentType.ERROR
    assert ComponentType.ERROR != ComponentType.SUCCESS
    assert ComponentType.PRIMARY != ComponentType.DEFAULT


def test_component_type_iteration():
    all_types = list(ComponentType)
    assert len(all_types) == 7
    assert ComponentType.DEFAULT in all_types
    assert ComponentType.PRIMARY in all_types
    assert ComponentType.CONFIRM in all_types


def test_component_type_name():
    assert ComponentType.PRIMARY.name == "PRIMARY"
    assert ComponentType.ERROR.name == "ERROR"
    assert ComponentType.DEFAULT.name == "DEFAULT"


def test_status_aliases_share_component_type_identity():
    """A5：MessageType / DialogType 是 ComponentType 的类型别名。"""
    assert MessageType is ComponentType
    assert DialogType is ComponentType
    assert MessageType.SUCCESS is ComponentType.SUCCESS
    assert DialogType.CONFIRM is ComponentType.CONFIRM
