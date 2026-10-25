"""单窗口内的多浮层叠加测试（宿主命名层）

验证 _OverlayLedger 在单窗口内通过浮层栈实现"多面板并存"的交互体验。
设计依据：D2D factory 是 SINGLE_THREADED,真多窗口并发不可行,
_OverlayLedger 是推荐的替代方案。

验证场景：
  - 多个浮层同时存在于一个 _OverlayLedger
  - 关闭任意浮层后,其他浮层仍正常渲染/接收事件
  - 各浮层有独立状态,互不影响
  - 浮层生命周期管理(push/pop/remove/clear)保持栈结构一致性
  - opaque 浮层(模态)的遮挡查询(is_blocked_by_opaque)
  - 结构变更触发 version 自增,供外部缓存失效检测
"""


from tiny_gui.core._overlay_ledger import _OverlayLedger


class _Panel:
    """模拟一个浮层面板（对应原 demo 的子窗口）

    持有独立状态,模拟子窗口的独立子件。
    """

    def __init__(self, name: str):
        self.name = name
        # 独立状态：每个浮层互不影响
        self.state = {"counter": 0, "text": ""}
        self.visible = True
        self.width = 100
        self.height = 100
        self.close_callback_called = False

    def close(self):
        """模拟浮层关闭回调"""
        self.close_callback_called = True

    def increment(self):
        self.state["counter"] += 1

    def set_text(self, text):
        self.state["text"] = text

    def __repr__(self):
        return f"Panel({self.name})"


# ==================== 多浮层并存与任意顺序关闭 ====================


class TestMultiPanelConcurrency:
    """多浮层并存 + 任意顺序关闭（核心场景）"""

    def test_multiple_panels_coexist(self):
        """多个浮层同时存在于一个 _OverlayLedger"""
        stack = _OverlayLedger()
        a, b, c = _Panel("A"), _Panel("B"), _Panel("C")
        for p in (a, b, c):
            stack.push(p, layer_name="popover")

        assert stack.entry_count == 3
        assert stack.get_render_list() == [a, b, c]
        # 各浮层都标记为已挂载
        assert stack.get_entry(a).mounted is True
        assert stack.get_entry(c).mounted is True

    def test_close_first_panel_others_remain(self):
        """关闭首个浮层后,其他浮层仍正常渲染（核心场景）

        对应原 test_delegation_consistent_before_and_after_first_closed：
        关闭首个窗口后,其他窗口仍能调用进程级方法。
        _OverlayLedger 等价：关闭首个浮层后,其余浮层仍在 render_list 中。
        """
        stack = _OverlayLedger()
        a, b, c = _Panel("A"), _Panel("B"), _Panel("C")
        for p in (a, b, c):
            stack.push(p, layer_name="popover")

        stack.pop(a)
        assert stack.entry_count == 2
        assert stack.get_render_list() == [b, c]
        assert not stack.contains(a)
        # a 的 entry 已卸载
        assert stack.get_entry(a) is None

    def test_close_middle_panel_order_preserved(self):
        """关闭中间浮层后,其余浮层顺序保持一致"""
        stack = _OverlayLedger()
        a, b, c = _Panel("A"), _Panel("B"), _Panel("C")
        for p in (a, b, c):
            stack.push(p, layer_name="popover")

        stack.pop(b)
        assert stack.get_render_list() == [a, c]
        assert stack.entry_count == 2

    def test_close_last_panel_others_remain(self):
        """关闭最后一个浮层后,前面的浮层仍存在"""
        stack = _OverlayLedger()
        a, b, c = _Panel("A"), _Panel("B"), _Panel("C")
        for p in (a, b, c):
            stack.push(p, layer_name="popover")

        stack.pop(c)
        assert stack.get_render_list() == [a, b]

    def test_arbitrary_close_order(self):
        """任意顺序关闭浮层,栈结构始终保持一致

        对应原 test_concurrent_lifecycle_simulation 的三窗口并发场景。
        """
        stack = _OverlayLedger()
        panels = [_Panel(f"P{i}") for i in range(5)]
        for p in panels:
            stack.push(p, layer_name="popover")

        # 关闭顺序: P2, P0, P4, P1, P3（非 LIFO）
        stack.pop(panels[2])
        assert stack.get_render_list() == [panels[0], panels[1], panels[3], panels[4]]

        stack.pop(panels[0])
        assert stack.get_render_list() == [panels[1], panels[3], panels[4]]

        stack.pop(panels[4])
        assert stack.get_render_list() == [panels[1], panels[3]]

        stack.pop(panels[1])
        assert stack.get_render_list() == [panels[3]]

        stack.pop(panels[3])
        assert stack.entry_count == 0
        assert stack.get_render_list() == []

    def test_close_nonexistent_panel_no_error(self):
        """关闭不存在的浮层不报错（健壮性）"""
        stack = _OverlayLedger()
        stack.push(_Panel("A"), layer_name="popover")
        # 不在栈中的面板 pop 不应抛错
        stack.pop(_Panel("nonexistent"))
        assert stack.entry_count == 1

    def test_reopen_panel_after_close(self):
        """关闭后重新打开浮层,栈状态正确（对应窗口序列切换）

        对应托盘场景：主窗口关闭后重新创建,栈关系重新建立。
        """
        stack = _OverlayLedger()
        a = _Panel("A")
        stack.push(a, layer_name="popover")
        stack.pop(a)
        assert stack.entry_count == 0
        assert not stack.contains(a)

        # 重新 push
        stack.push(a, layer_name="popover")
        assert stack.entry_count == 1
        assert stack.contains(a)
        assert stack.get_entry(a).mounted is True

    def test_clear_all_panels(self):
        """clear 清空所有浮层（对应 shutdown_system）

        对应原 test_last_window_close_triggers_shutdown_system：
        所有窗口关闭后才触发 shutdown。_OverlayLedger 等价：clear 清空全部。
        """
        stack = _OverlayLedger()
        for i in range(5):
            stack.push(_Panel(f"P{i}"), layer_name="popover")
        assert stack.entry_count == 5

        stack.clear()
        assert stack.entry_count == 0
        assert stack.get_render_list() == []

    def test_entry_remove_self(self):
        """通过 entry.remove() 自移除（对应子窗口自关闭）"""
        stack = _OverlayLedger()
        a, b = _Panel("A"), _Panel("B")
        stack.push(a, layer_name="popover")
        stack.push(b, layer_name="popover")

        entry_a = stack.get_entry(a)
        entry_a.remove()  # 浮层自关闭

        assert stack.entry_count == 1
        assert stack.get_render_list() == [b]
        assert entry_a.mounted is False


# ==================== 浮层独立状态隔离 ====================


class TestMultiPanelStateIsolation:
    """各浮层状态完全独立,互不影响（对应子窗口独立子件）"""

    def test_panel_state_independent(self):
        """各浮层的状态修改互不影响"""
        a, b, c = _Panel("A"), _Panel("B"), _Panel("C")
        a.increment()
        a.increment()
        b.increment()
        c.set_text("hello")

        assert a.state["counter"] == 2
        assert b.state["counter"] == 1
        assert c.state["counter"] == 0
        assert c.state["text"] == "hello"
        assert a.state["text"] == ""

    def test_close_panel_preserves_others_state(self):
        """关闭一个浮层不影响其他浮层的已保存状态

        对应原"关闭首个窗口后其他窗口仍能调用进程级方法"——
        关闭 A 不影响 B/C 的状态。
        """
        a, b, c = _Panel("A"), _Panel("B"), _Panel("C")
        a.increment()
        b.increment()
        b.increment()
        c.set_text("preserved")

        stack = _OverlayLedger()
        for p in (a, b, c):
            stack.push(p, layer_name="popover")

        # 关闭 A,B/C 的状态不受影响
        stack.pop(a)
        assert b.state["counter"] == 2
        assert c.state["text"] == "preserved"
        assert a.state["counter"] == 1  # 对象本身状态仍在

    def test_panel_close_callback_called_only_on_close(self):
        """浮层关闭回调只在关闭时触发,不影响其他浮层"""
        a, b, c = _Panel("A"), _Panel("B"), _Panel("C")
        stack = _OverlayLedger()
        for p in (a, b, c):
            stack.push(p, layer_name="popover")

        a.close()
        assert a.close_callback_called is True
        assert b.close_callback_called is False
        assert c.close_callback_called is False


# ==================== 完整生命周期模拟（对应原 demo 流程）====================


class TestMultiPanelLifecycleSimulation:
    """模拟原 demo 的完整流程:注册多个面板 → 查询 → 关闭 → 再查询"""

    def test_demo_flow_register_query_close_query(self):
        """完整流程:注册 A/B/C → 查询活跃数 → 关闭 A → 再查询 → 关闭所有

        验证 _OverlayLedger 生命周期管理的一致性。
        """
        stack = _OverlayLedger()
        panels = {name: _Panel(name) for name in ("A", "B", "C")}

        # 1. 注册 A/B/C（对应 spawn 3 个子窗口）
        for name in ("A", "B", "C"):
            stack.push(panels[name], layer_name="popover")
        assert stack.entry_count == 3
        assert stack.get_render_list() == [panels["A"], panels["B"], panels["C"]]

        # 2. 关闭 A（对应"关闭首个窗口后其他仍能调用进程级方法"）
        stack.pop(panels["A"])
        assert stack.entry_count == 2
        assert stack.get_render_list() == [panels["B"], panels["C"]]

        # 3. B/C 状态仍正常（对应其他窗口仍能调用方法）
        assert panels["B"].state["counter"] == 0
        panels["B"].increment()
        assert panels["B"].state["counter"] == 1
        panels["C"].set_text("still alive")
        assert panels["C"].state["text"] == "still alive"

        # 4. 关闭所有（对应 shutdown）
        stack.clear()
        assert stack.entry_count == 0

    def test_demo_flow_mixed_layer_types(self):
        """混合 layer 类型: popover(非 opaque) + modal(opaque) + tooltip(非 opaque)

        验证多浮层并存时不同 layer 的 opaque 行为正确。
        """
        stack = _OverlayLedger()
        bg = _Panel("bg")
        popover = _Panel("popover")
        modal = _Panel("modal")
        tooltip = _Panel("tooltip")
        stack.push(bg, layer_name="fixed")
        stack.push(popover, layer_name="popover")
        stack.push(modal, layer_name="modal")  # opaque=True
        stack.push(tooltip, layer_name="tooltip")  # opaque=False

        # modal 在栈中时,bg/popover 被阻挡
        assert stack.is_blocked_by_opaque(bg) is True
        assert stack.is_blocked_by_opaque(popover) is True
        # modal 之上没有 opaque,自身不被阻挡
        assert stack.is_blocked_by_opaque(modal) is False
        # tooltip 在 modal 之上,也不被阻挡
        assert stack.is_blocked_by_opaque(tooltip) is False

        # 关闭 modal,bg/popover 恢复
        stack.pop(modal)
        assert stack.is_blocked_by_opaque(bg) is False
        assert stack.is_blocked_by_opaque(popover) is False

    def test_version_bumps_on_structural_change(self):
        """结构变更触发 version 自增（供外部缓存失效检测）

        _OverlayLedger 通过 version 暴露结构变更,供渲染缓存失效检测。
        """
        stack = _OverlayLedger()
        v0 = stack.version

        a = _Panel("A")
        stack.push(a, layer_name="popover")
        assert stack.version > v0
        v1 = stack.version

        b = _Panel("B")
        stack.push(b, layer_name="popover")
        assert stack.version > v1
        v2 = stack.version

        stack.pop(a)
        assert stack.version > v2
        v3 = stack.version

        stack.clear()
        assert stack.version > v3

    def test_move_panel_to_front_after_close_others(self):
        """关闭部分浮层后,move_to_front 仍能正确调整 z-order"""
        stack = _OverlayLedger()
        a, b, c = _Panel("A"), _Panel("B"), _Panel("C")
        for p in (a, b, c):
            stack.push(p, layer_name="popover")

        stack.pop(b)  # 关闭 B
        stack.move_to_front(a)  # 把 A 移到顶部
        assert stack.get_render_list() == [c, a]

    def test_reinsert_same_panel_replaces(self):
        """重新 push 同一浮层时,替换而非重复添加

        对应原 test_register_idempotent：重复注册同一 wm 不重复加入列表。
        """
        stack = _OverlayLedger()
        a = _Panel("A")
        stack.push(a, layer_name="tooltip")
        stack.push(a, layer_name="modal")  # 同组件,不同 layer

        assert stack.entry_count == 1
        entry = stack.get_entry(a)
        assert entry.layer_name == "modal"  # 替换为新的 layer
