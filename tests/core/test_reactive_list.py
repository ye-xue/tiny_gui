"""测试 create_reactive_list 响应式列表（list 兼容命令式 API）"""

import pytest

from tiny_gui import (
    ReactiveList,
    create_computed,
    create_effect,
    create_reactive_list,
    create_signal,
)
from tiny_gui.core import batch, get_reactive_type, is_reactive
from tiny_gui.ui.control_flow import ForEach
from tiny_gui.ui import Text


# ============================================================
# 创建与响应式标识
# ============================================================


def test_create_default_empty():
    rl = create_reactive_list()
    assert len(rl) == 0
    assert rl() == []


def test_create_with_initial():
    rl = create_reactive_list([1, 2, 3])
    assert len(rl) == 3
    assert rl() == [1, 2, 3]
    assert rl.length == 3


def test_accepts_any_iterable():
    rl = create_reactive_list((1, 2, 3))
    assert list(rl) == [1, 2, 3]


def test_is_reactive():
    rl = create_reactive_list([1])
    assert is_reactive(rl), "ReactiveList 应被视为响应式数据源"
    assert get_reactive_type(rl) == "signal"


def test_is_instance_of_reactive_list():
    rl = create_reactive_list()
    assert isinstance(rl, ReactiveList)


# ============================================================
# list 兼容读取接口
# ============================================================


def test_getitem_and_slice():
    rl = create_reactive_list(["A", "B", "C"])
    assert rl[0] == "A"
    assert rl[-1] == "C"
    assert rl[1:] == ["B", "C"]
    assert rl[::-1] == ["C", "B", "A"]


def test_getitem_out_of_range_raises():
    rl = create_reactive_list(["A"])
    with pytest.raises(IndexError):
        _ = rl[5]


def test_contains():
    rl = create_reactive_list(["A", "B"])
    assert "A" in rl
    assert "C" not in rl


def test_iteration():
    rl = create_reactive_list(["A", "B", "C"])
    assert [item for item in rl] == ["A", "B", "C"]
    assert list(rl) == ["A", "B", "C"]


def test_index_and_count():
    rl = create_reactive_list(["A", "B", "A"])
    assert rl.index("A") == 0
    assert rl.index("A", 1) == 2
    assert rl.index("B") == 1
    assert rl.count("A") == 2
    assert rl.count("X") == 0


def test_index_not_found_raises():
    rl = create_reactive_list(["A"])
    with pytest.raises(ValueError):
        rl.index("X")


# ============================================================
# list 兼容写入接口
# ============================================================


def test_append():
    rl = create_reactive_list([1])
    rl.append(2)
    assert rl() == [1, 2]


def test_extend():
    rl = create_reactive_list([1])
    rl.extend([2, 3])
    assert rl() == [1, 2, 3]


def test_insert():
    rl = create_reactive_list([1, 3])
    rl.insert(1, 2)
    assert rl() == [1, 2, 3]


def test_pop():
    rl = create_reactive_list([1, 2, 3])
    assert rl.pop() == 3
    assert rl() == [1, 2]
    assert rl.pop(0) == 1
    assert rl() == [2]


def test_pop_empty_raises():
    rl = create_reactive_list([])
    with pytest.raises(IndexError):
        rl.pop()


def test_remove():
    rl = create_reactive_list([1, 2, 3, 2])
    rl.remove(2)
    assert rl() == [1, 3, 2], "remove 应移除第一个匹配项"


def test_remove_not_found_raises():
    rl = create_reactive_list([1])
    with pytest.raises(ValueError):
        rl.remove(99)


def test_setitem_single():
    rl = create_reactive_list([1, 2, 3])
    rl[1] = 20
    assert rl() == [1, 20, 3]


def test_setitem_slice():
    rl = create_reactive_list([1, 2, 3, 4])
    rl[1:3] = [20, 30]
    assert rl() == [1, 20, 30, 4]


def test_clear():
    rl = create_reactive_list([1, 2])
    rl.clear()
    assert rl() == []


def test_sort():
    rl = create_reactive_list([3, 1, 2])
    rl.sort()
    assert rl() == [1, 2, 3]
    rl.sort(reverse=True)
    assert rl() == [3, 2, 1]
    rl.sort(key=lambda x: -x)
    assert rl() == [3, 2, 1]


def test_reverse():
    rl = create_reactive_list([1, 2, 3])
    rl.reverse()
    assert rl() == [3, 2, 1]


# ============================================================
# 响应式行为
# ============================================================


def test_effect_tracks_reads():
    """在 effect 中读取（len/取值/迭代）应建立依赖并随变化触发"""
    rl = create_reactive_list([1, 2, 3])
    seen = []
    create_effect(lambda: seen.append((len(rl), list(rl))))

    assert seen == [(3, [1, 2, 3])], "effect 应立即执行一次"

    rl.append(4)
    assert seen[-1] == (4, [1, 2, 3, 4]), "append 应触发 effect"

    rl[0] = 10
    assert seen[-1] == (4, [10, 2, 3, 4]), "下标赋值应触发 effect"

    rl.pop()
    assert seen[-1] == (3, [10, 2, 3]), "pop 应触发 effect"


def test_no_notify_when_value_unchanged():
    """无效更新（内容相同）不应触发通知"""
    rl = create_reactive_list([1, 2])
    calls = []
    create_effect(lambda: calls.append(len(rl)))
    assert len(calls) == 1

    rl[0] = 1
    assert len(calls) == 1, "赋值相同内容不应触发"

    rl.clear()
    assert len(calls) == 2, "clear 非空列表应触发"

    rl.clear()
    assert len(calls) == 2, "clear 空列表是无效更新，不应触发"


def test_computed_tracks_list():
    """Computed 读取响应式列表应自动重算"""
    rl = create_reactive_list([1, 2, 3])
    total = create_computed(lambda: sum(rl))
    assert total() == 6

    rl.append(4)
    assert total() == 10, "Computed 应自动追踪 ReactiveList 变化"


def test_batch_merges_notifications():
    """batch 内多次写入应合并为一次通知"""
    rl = create_reactive_list([1])
    calls = []
    create_effect(lambda: calls.append(len(rl)))

    with batch():
        rl.append(2)
        rl.append(3)
        rl.append(4)

    assert len(calls) == 2, "batch 内多次写入应只触发一次通知（初始 1 次 + 退出 1 次）"


def test_mutation_returns_new_list():
    """写入后底层列表应为新对象（与不可变更新模型兼容）"""
    rl = create_reactive_list([1, 2])
    original = rl()
    rl.append(3)
    assert rl() is not original, "写入应替换为新列表对象"


# ============================================================
# ForEach 集成
# ============================================================


def test_foreach_binds_reactive_list():
    """ForEach 直接绑定 create_reactive_list，命令式更新自动驱动 UI"""
    todos = create_reactive_list([{"id": 1, "text": "A", "done": False}])

    f = ForEach(
        each=todos,
        key=lambda item: item["id"],
        builder=lambda item: Text(text=item["text"]),
    )
    f.mount()
    assert [c.text for c in f.children] == ["A"]

    todos.append({"id": 2, "text": "B", "done": False})
    assert [c.text for c in f.children] == ["A", "B"]

    todos.remove({"id": 1, "text": "A", "done": False})
    assert [c.text for c in f.children] == ["B"]

    todos[todos.index({"id": 2, "text": "B", "done": False})] = {"id": 2, "text": "B!", "done": True}
    assert [c.text for c in f.children] == ["B!"]


def test_foreach_reuses_child_on_reactive_list_append():
    """reactive list 追加时，已有项应复用子组件实例（保留状态）"""
    rl = create_reactive_list([{"id": 1, "text": "A"}])

    created = []

    def builder(item):
        c = Text(text=item["text"])
        created.append(c)
        return c

    f = ForEach(each=rl, key=lambda item: item["id"], builder=builder)
    f.mount()
    original = f.children[0]
    assert len(created) == 1

    rl.append({"id": 2, "text": "B"})
    assert f.children[0] is original, "追加时已有项应复用原实例"
    assert len(created) == 2, "只应创建 1 个新实例"


def test_foreach_unmount_cleans_subscription():
    """ForEach 卸载后，响应式列表的更新不应再触发子组件重建"""
    rl = create_reactive_list([1, 2])

    f = ForEach(each=rl, builder=lambda item: Text(text=str(item)))
    f.mount()
    assert len(f.children) == 2

    f.unmount()
    assert len(f.children) == 0

    rl.append(3)
    assert len(f.children) == 0, "卸载后不应再重建子组件"
