"""测试 ZIndexManager Z轴层级管理器"""

import pytest
from unittest.mock import MagicMock, patch
from tiny_gui.core.zindex import ZIndexManager
from tiny_gui.theme.tokens import ZIndexTokens
from tiny_gui.ui.core import Component


class TestZIndexManager:

    def test_default_state(self):
        zm = ZIndexManager()
        assert zm.get_layer_count() == 0
        assert zm.get_total_components() == 0
        assert zm.get_sorted_components() == []

    def test_register_component_default_zindex(self):
        zm = ZIndexManager()
        comp = object()
        zm.register_component(comp)
        assert zm.get_total_components() == 1
        assert zm.get_z_index(comp) == ZIndexTokens.Z_INDEX_BASE

    def test_register_component_custom_zindex(self):
        zm = ZIndexManager()
        comp = object()
        zm.register_component(comp, z_index=5000)
        assert zm.get_z_index(comp) == 5000

    def test_register_component_by_layer_name(self):
        zm = ZIndexManager()
        comp = object()
        zm.register_component(comp, layer_name='modal')
        assert zm.get_z_index(comp) == ZIndexTokens.Z_INDEX_MODAL

    def test_register_multiple_components(self):
        zm = ZIndexManager()
        c1 = object()
        c2 = object()
        c3 = object()
        zm.register_component(c1, z_index=100)
        zm.register_component(c2, z_index=200)
        zm.register_component(c3, z_index=100)
        assert zm.get_total_components() == 3
        assert zm.get_layer_count() == 2

    def test_unregister_component(self):
        zm = ZIndexManager()
        comp = object()
        zm.register_component(comp)
        zm.unregister_component(comp)
        assert zm.get_total_components() == 0
        assert zm.get_z_index(comp) is None

    def test_unregister_nonexistent(self):
        zm = ZIndexManager()
        comp = object()
        zm.unregister_component(comp)
        assert zm.get_total_components() == 0

    def test_unregister_removes_empty_layer(self):
        zm = ZIndexManager()
        comp = object()
        zm.register_component(comp, z_index=999)
        assert zm.get_layer_count() == 1
        zm.unregister_component(comp)
        assert zm.get_layer_count() == 0

    def test_get_sorted_components_order(self):
        zm = ZIndexManager()
        low = object()
        mid = object()
        high = object()
        zm.register_component(low, z_index=100)
        zm.register_component(high, z_index=300)
        zm.register_component(mid, z_index=200)

        sorted_comps = zm.get_sorted_components()
        assert sorted_comps == [low, mid, high]

    def test_get_sorted_components_empty(self):
        zm = ZIndexManager()
        assert zm.get_sorted_components() == []

    def test_get_components_at_layer(self):
        zm = ZIndexManager()
        c1 = object()
        c2 = object()
        zm.register_component(c1, z_index=100)
        zm.register_component(c2, z_index=100)
        comps = zm.get_components_at_layer(100)
        assert len(comps) == 2
        assert c1 in comps
        assert c2 in comps

    def test_get_components_at_layer_nonexistent(self):
        zm = ZIndexManager()
        assert zm.get_components_at_layer(999) == []

    def test_get_z_index_unregistered(self):
        zm = ZIndexManager()
        comp = object()
        assert zm.get_z_index(comp) is None

    def test_move_to_front(self):
        zm = ZIndexManager()
        c1 = object()
        c2 = object()
        zm.register_component(c1, z_index=100)
        zm.register_component(c2, z_index=100)

        comps_before = zm.get_components_at_layer(100)
        assert comps_before == [c1, c2]

        zm.move_to_front(c1)
        comps_after = zm.get_components_at_layer(100)
        assert comps_after == [c2, c1]

    def test_move_to_back(self):
        zm = ZIndexManager()
        c1 = object()
        c2 = object()
        zm.register_component(c1, z_index=100)
        zm.register_component(c2, z_index=100)

        zm.move_to_back(c2)
        comps = zm.get_components_at_layer(100)
        assert comps == [c2, c1]

    def test_move_to_front_unregistered(self):
        zm = ZIndexManager()
        comp = object()
        zm.move_to_front(comp)

    def test_move_to_back_unregistered(self):
        zm = ZIndexManager()
        comp = object()
        zm.move_to_back(comp)

    def test_re_register_component_changes_layer(self):
        zm = ZIndexManager()
        comp = object()
        zm.register_component(comp, z_index=100)
        assert zm.get_z_index(comp) == 100
        assert zm.get_total_components() == 1

        zm.register_component(comp, z_index=200)
        assert zm.get_z_index(comp) == 200
        assert zm.get_total_components() == 1
        assert len(zm.get_components_at_layer(100)) == 0
        assert len(zm.get_components_at_layer(200)) == 1

    def test_all_layer_names(self):
        zm = ZIndexManager()
        layer_names = [
            'base', 'dropdown', 'sticky', 'fixed', 'modal',
            'popover', 'tooltip', 'notification', 'loading', 'message'
        ]
        expected_z = [
            ZIndexTokens.Z_INDEX_BASE,
            ZIndexTokens.Z_INDEX_DROPDOWN,
            ZIndexTokens.Z_INDEX_STICKY,
            ZIndexTokens.Z_INDEX_FIXED,
            ZIndexTokens.Z_INDEX_MODAL,
            ZIndexTokens.Z_INDEX_POPOVER,
            ZIndexTokens.Z_INDEX_TOOLTIP,
            ZIndexTokens.Z_INDEX_NOTIFICATION,
            ZIndexTokens.Z_INDEX_LOADING,
            ZIndexTokens.Z_INDEX_MESSAGE,
        ]
        for name, expected in zip(layer_names, expected_z):
            zm.register_component(object(), layer_name=name)
            assert zm.get_z_index(zm.get_components_at_layer(expected)[0]) == expected

    def test_clear(self):
        zm = ZIndexManager()
        zm.register_component(object(), z_index=100)
        zm.register_component(object(), z_index=200)
        zm.register_component(object(), z_index=300)
        assert zm.get_total_components() == 3
        zm.clear()
        assert zm.get_total_components() == 0
        assert zm.get_layer_count() == 0
        assert zm.get_sorted_components() == []

    def test_get_components_at_layer_multiple_layers(self):
        zm = ZIndexManager()
        c1 = object()
        c2 = object()
        c3 = object()
        zm.register_component(c1, z_index=100)
        zm.register_component(c2, z_index=200)
        zm.register_component(c3, z_index=100)

        layer_100 = zm.get_components_at_layer(100)
        layer_200 = zm.get_components_at_layer(200)
        assert len(layer_100) == 2
        assert len(layer_200) == 1
        assert c2 in layer_200


class TestComponentZIndex:

    def test_default_z_index_is_none(self):
        comp = Component()
        assert comp.z_index is None

    def test_set_z_index_via_constructor(self):
        comp = Component(z_index=10)
        assert comp.z_index == 10

    def test_set_z_index_via_setter(self):
        comp = Component()
        comp.z_index = 42
        assert comp.z_index == 42

    def test_set_z_index_to_none(self):
        comp = Component(z_index=10)
        comp.z_index = None
        assert comp.z_index is None

    def test_z_index_change_triggers_registration(self):
        comp = Component(z_index=10)
        mock_root = MagicMock()
        mock_zm = ZIndexManager()
        mock_root.zindex_manager = mock_zm
        mock_root.request_repaint = MagicMock()

        with patch.object(comp, 'get_root_window', return_value=mock_root):
            comp.z_index = 100

        assert mock_zm.get_z_index(comp) == 100

    def test_z_index_change_from_none_registers(self):
        comp = Component()
        mock_root = MagicMock()
        mock_zm = ZIndexManager()
        mock_root.zindex_manager = mock_zm
        mock_root.request_repaint = MagicMock()

        with patch.object(comp, 'get_root_window', return_value=mock_root):
            comp.z_index = 50

        assert mock_zm.get_z_index(comp) == 50

    def test_z_index_change_to_none_unregisters(self):
        comp = Component()
        mock_root = MagicMock()
        mock_zm = ZIndexManager()
        mock_root.zindex_manager = mock_zm
        mock_root.request_repaint = MagicMock()

        with patch.object(comp, 'get_root_window', return_value=mock_root):
            comp.z_index = 10
            assert mock_zm.get_z_index(comp) == 10
            comp.z_index = None
            assert mock_zm.get_z_index(comp) is None

    def test_z_index_same_value_no_rerender(self):
        comp = Component(z_index=10)
        mock_root = MagicMock()
        mock_zm = ZIndexManager()
        mock_root.zindex_manager = mock_zm
        mock_root.request_repaint = MagicMock()

        with patch.object(comp, 'get_root_window', return_value=mock_root):
            comp.z_index = 10

        mock_root.request_repaint.assert_not_called()

    def test_z_index_no_root_window_no_error(self):
        comp = Component(z_index=10)
        with patch.object(comp, 'get_root_window', return_value=None):
            comp.z_index = 20
        assert comp.z_index == 20

    def test_z_index_re_register_updates_layer(self):
        comp = Component()
        mock_root = MagicMock()
        mock_zm = ZIndexManager()
        mock_root.zindex_manager = mock_zm
        mock_root.request_repaint = MagicMock()

        with patch.object(comp, 'get_root_window', return_value=mock_root):
            comp.z_index = 100
            assert mock_zm.get_z_index(comp) == 100
            comp.z_index = 200
            assert mock_zm.get_z_index(comp) == 200
            assert len(mock_zm.get_components_at_layer(100)) == 0
            assert len(mock_zm.get_components_at_layer(200)) == 1
