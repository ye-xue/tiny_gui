#!/usr/bin/env python
from tiny_gui.ui.enums import ComponentType


def test_component_type_values():
    assert ComponentType.DEFAULT.value == "default"
    assert ComponentType.PRIMARY.value == "primary"
    assert ComponentType.SUCCESS.value == "success"
    assert ComponentType.WARNING.value == "warning"
    assert ComponentType.DANGER.value == "danger"
    assert ComponentType.INFO.value == "info"


def test_component_type_comparison():
    assert ComponentType.DANGER == ComponentType.DANGER
    assert ComponentType.DANGER != ComponentType.SUCCESS
    assert ComponentType.PRIMARY != ComponentType.DEFAULT


def test_component_type_iteration():
    all_types = list(ComponentType)
    assert len(all_types) == 6
    assert ComponentType.DEFAULT in all_types
    assert ComponentType.PRIMARY in all_types


def test_component_type_name():
    assert ComponentType.PRIMARY.name == "PRIMARY"
    assert ComponentType.DANGER.name == "DANGER"
    assert ComponentType.DEFAULT.name == "DEFAULT"
