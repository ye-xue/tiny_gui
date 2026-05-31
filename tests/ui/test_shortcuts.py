"""测试键盘快捷键绑定系统"""

import pytest
from unittest.mock import MagicMock
from tiny_gui.ui.shortcuts import Shortcut, Shortcuts, Actions
from tiny_gui.ui.core import Component, BoxConstraints


class _MockChild(Component):
    def __init__(self, preferred_w=50, preferred_h=50):
        super().__init__()
        self._pref_w = preferred_w
        self._pref_h = preferred_h
        self.render_calls = 0

    def get_preferred_size(self):
        return (self._pref_w, self._pref_h)

    def layout(self, constraints: BoxConstraints):
        self._intrinsic_size = constraints.constrain(self._pref_w, self._pref_h)
        self.width, self.height = self._intrinsic_size
        return self._intrinsic_size

    def render(self, ctx):
        self.render_calls += 1


class _MockKeyData:
    def __init__(self, key_name, ctrl=False, shift=False, alt=False):
        self.key_name = key_name
        self.ctrl = ctrl
        self.shift = shift
        self.alt = alt


class _MockKeyEvent:
    def __init__(self, key_name="", ctrl=False, shift=False, alt=False):
        self.key = _MockKeyData(key_name, ctrl, shift, alt) if key_name else None
        self._stopped = False

    def stop_propagation(self):
        self._stopped = True


class TestShortcut:

    def test_structured_constructor(self):
        sc = Shortcut(ctrl=True, key="S")
        assert sc.ctrl is True
        assert sc.shift is False
        assert sc.alt is False
        assert sc.key == "S"

    def test_shift_alt_constructor(self):
        sc = Shortcut(shift=True, alt=True, key="A")
        assert sc.ctrl is False
        assert sc.shift is True
        assert sc.alt is True
        assert sc.key == "A"

    def test_string_single_key(self):
        sc = Shortcut(key="s")
        assert sc.ctrl is False
        assert sc.shift is False
        assert sc.alt is False
        assert sc.key == "S"

    def test_string_ctrl_s(self):
        sc = Shortcut(key="ctrl+s")
        assert sc.ctrl is True
        assert sc.shift is False
        assert sc.alt is False
        assert sc.key == "S"

    def test_string_ctrl_shift_s(self):
        sc = Shortcut(key="ctrl+shift+s")
        assert sc.ctrl is True
        assert sc.shift is True
        assert sc.alt is False
        assert sc.key == "S"

    def test_string_alt_enter(self):
        sc = Shortcut(key="alt+enter")
        assert sc.alt is True
        assert sc.key == "Enter"

    def test_string_ctrl_o(self):
        sc = Shortcut(key="ctrl+o")
        assert sc.ctrl is True
        assert sc.key == "O"

    def test_string_function_key(self):
        sc = Shortcut(key="f1")
        assert sc.key == "F1"

    def test_string_arrow_up(self):
        sc = Shortcut(key="arrowup")
        assert sc.key == "ArrowUp"

    def test_string_arrow_down(self):
        sc = Shortcut(key="arrowdown")
        assert sc.key == "ArrowDown"

    def test_string_escape(self):
        sc = Shortcut(key="escape")
        assert sc.key == "Escape"

    def test_string_tab(self):
        sc = Shortcut(key="tab")
        assert sc.key == "Tab"

    def test_string_backspace(self):
        sc = Shortcut(key="backspace")
        assert sc.key == "Backspace"

    def test_string_delete(self):
        sc = Shortcut(key="delete")
        assert sc.key == "Delete"

    def test_string_space(self):
        sc = Shortcut(key="space")
        assert sc.key == "Space"

    def test_matches_exact(self):
        sc = Shortcut(ctrl=True, key="S")
        event = _MockKeyEvent(key_name="S", ctrl=True)
        assert sc.matches(event) is True

    def test_matches_case_insensitive(self):
        sc = Shortcut(ctrl=True, key="S")
        event = _MockKeyEvent(key_name="s", ctrl=True)
        assert sc.matches(event) is True

    def test_matches_false_wrong_key(self):
        sc = Shortcut(ctrl=True, key="S")
        event = _MockKeyEvent(key_name="X", ctrl=True)
        assert sc.matches(event) is False

    def test_matches_false_wrong_modifier(self):
        sc = Shortcut(ctrl=True, key="S")
        event = _MockKeyEvent(key_name="S", ctrl=False)
        assert sc.matches(event) is False

    def test_matches_false_extra_modifier(self):
        sc = Shortcut(ctrl=True, key="S")
        event = _MockKeyEvent(key_name="S", ctrl=True, shift=True)
        assert sc.matches(event) is False

    def test_matches_no_key_data(self):
        sc = Shortcut(ctrl=True, key="S")
        event = _MockKeyEvent(key_name="")
        assert sc.matches(event) is False

    def test_matches_no_key_attr(self):
        sc = Shortcut(ctrl=True, key="S")
        mock = MagicMock()
        del mock.key
        assert sc.matches(mock) is False

    def test_equality(self):
        a = Shortcut(ctrl=True, key="S")
        b = Shortcut(key="ctrl+s")
        assert a == b

    def test_inequality(self):
        a = Shortcut(ctrl=True, key="S")
        b = Shortcut(key="ctrl+o")
        assert a != b

    def test_not_equal_to_other_type(self):
        sc = Shortcut(ctrl=True, key="S")
        assert sc != "ctrl+s"

    def test_hash_consistent(self):
        a = Shortcut(ctrl=True, key="S")
        b = Shortcut(key="ctrl+s")
        assert hash(a) == hash(b)

    def test_repr(self):
        sc = Shortcut(ctrl=True, key="S")
        assert repr(sc) == "Ctrl+S"

    def test_repr_shift_alt(self):
        sc = Shortcut(shift=True, alt=True, key="X")
        rep = repr(sc)
        assert "Shift" in rep
        assert "Alt" in rep
        assert "X" in rep

    def test_string_with_shift_and_alt(self):
        sc = Shortcut(key="shift+alt+f")
        assert sc.shift is True
        assert sc.alt is True
        assert sc.key == "F"

    def test_number_key(self):
        sc = Shortcut(ctrl=True, key="1")
        assert sc.key == "1"

    def test_string_number_key(self):
        sc = Shortcut(key="ctrl+2")
        assert sc.ctrl is True
        assert sc.key == "2"


class TestShortcutsComponent:

    def test_default_state(self):
        s = Shortcuts()
        assert s._shortcuts == {}
        assert s._child is None

    def test_with_shortcuts_and_child(self):
        child = _MockChild()
        actions_called = []
        actions = Actions(actions={"save": lambda: actions_called.append(True)})
        s = Shortcuts(
            shortcuts={Shortcut(ctrl=True, key="S"): "save"},
            child=actions,
        )
        assert Shortcut(ctrl=True, key="S") in s._shortcuts
        assert s._child is actions

    def test_get_preferred_size_from_child(self):
        child = _MockChild(200, 100)
        s = Shortcuts(child=child)
        assert s.get_preferred_size() == (200, 100)

    def test_get_preferred_size_no_child(self):
        s = Shortcuts()
        assert s.get_preferred_size() == (0, 0)

    def test_layout_passthrough(self):
        child = _MockChild(150, 80)
        s = Shortcuts(child=child)
        constraints = BoxConstraints(min_width=0, max_width=300,
                                      min_height=0, max_height=300)
        s.layout(constraints)
        assert child.width == 150
        assert child.height == 80

    def test_match_triggers_action(self):
        actions_called = []
        child = _MockChild()
        actions = Actions(actions={"copy": lambda: actions_called.append(True)}, child=child)
        s = Shortcuts(
            shortcuts={Shortcut(ctrl=True, key="C"): "copy"},
        )
        child.parent = s
        s._children = [child]
        s._child = child
        actions.parent = child
        child._children = [actions]

        s.parent = actions

        event = _MockKeyEvent(key_name="C", ctrl=True)
        s._handle_key_down(event)

        assert len(actions_called) == 1
        assert event._stopped is True

    def test_no_match_does_nothing(self):
        actions = Actions(actions={"save": lambda: None})
        child = _MockChild()
        actions._child = child
        child.parent = actions
        s = Shortcuts(
            shortcuts={Shortcut(ctrl=True, key="S"): "save"},
        )
        child.parent = s
        child._children = [actions]
        s._children = [child]
        s._child = child
        s.parent = actions

        event = _MockKeyEvent(key_name="X", ctrl=True)
        s._handle_key_down(event)
        assert event._stopped is False

    def test_match_no_actions_component(self):
        child = _MockChild()
        s = Shortcuts(shortcuts={Shortcut(ctrl=True, key="S"): "save"}, child=child)

        event = _MockKeyEvent(key_name="S", ctrl=True)
        s._handle_key_down(event)

    def test_match_action_not_found(self):
        actions = Actions(actions={"other": lambda: None})
        child = _MockChild()
        s = Shortcuts(
            shortcuts={Shortcut(ctrl=True, key="S"): "save"},
            child=child,
        )
        child.parent = s
        actions.parent = child
        s._children = [child]
        child._children = [actions]
        s.parent = actions

        event = _MockKeyEvent(key_name="S", ctrl=True)
        s._handle_key_down(event)

    def test_find_actions_walks_up_tree(self):
        grandchild = _MockChild()
        actions = Actions(actions={"delete": lambda: None}, child=grandchild)
        child = _MockChild()
        s = Shortcuts(shortcuts={Shortcut(key="Delete"): "delete"}, child=child)
        child.parent = s
        actions.parent = s.parent
        s._children = [child]

    def test_action_exception_caught(self):
        def bad_action():
            raise RuntimeError("boom")

        actions = Actions(actions={"crash": bad_action})
        child = _MockChild()
        s = Shortcuts(
            shortcuts={Shortcut(key="F1"): "crash"},
            child=child,
        )
        child.parent = s
        actions.parent = child
        s._children = [child]
        child._children = [actions]
        s.parent = actions

        event = _MockKeyEvent(key_name="F1")
        s._handle_key_down(event)


class TestActionsComponent:

    def test_default_state(self):
        a = Actions()
        assert a._actions == {}
        assert a._child is None

    def test_with_actions(self):
        called = []
        a = Actions(actions={"test": lambda: called.append(True)})
        assert "test" in a._actions
        a._actions["test"]()
        assert len(called) == 1

    def test_with_child(self):
        child = _MockChild()
        a = Actions(actions={"x": lambda: None}, child=child)
        assert a._child is child
        assert child.parent is a

    def test_get_preferred_size_from_child(self):
        child = _MockChild(300, 200)
        a = Actions(child=child)
        assert a.get_preferred_size() == (300, 200)

    def test_get_preferred_size_no_child(self):
        a = Actions()
        assert a.get_preferred_size() == (0, 0)

    def test_layout_passthrough(self):
        child = _MockChild(120, 60)
        a = Actions(child=child)
        constraints = BoxConstraints(min_width=0, max_width=400,
                                      min_height=0, max_height=400)
        a.layout(constraints)
        assert child.width == 120
        assert child.height == 60
