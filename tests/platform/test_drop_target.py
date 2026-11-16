"""禁用文件拖放的 OLE IDropTarget 拒绝目标测试（不需要窗口）。"""

import ctypes
import sys
from ctypes import byref, pointer, wintypes

import pytest

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="Windows-specific platform tests")


def _module():
    from tiny_gui.platform.windows import drop_target

    return drop_target


def test_guid_matches_exact_iid_only():
    dt = _module()
    assert dt._guid_matches(dt.IID_IDropTarget, dt.IID_IDropTarget)
    assert dt._guid_matches(dt.IID_IUnknown, dt.IID_IUnknown)
    assert not dt._guid_matches(dt.IID_IUnknown, dt.IID_IDropTarget)


def test_query_interface_accepts_drop_target_and_rejects_unknown():
    dt = _module()
    target = dt.DropRejectTarget(0)

    out = ctypes.c_void_p()
    unknown = dt.GUID(0x11111111, 0x2222, 0x3333, (1, 2, 3, 4, 5, 6, 7, 8))

    assert target._query_interface(None, pointer(dt.IID_IDropTarget), pointer(out)) == dt.S_OK
    assert out.value == ctypes.addressof(target._interface)

    out = ctypes.c_void_p()
    assert target._query_interface(None, pointer(unknown), pointer(out)) == dt.E_NOINTERFACE
    assert not out.value


def test_vtable_rejects_enter_over_and_drop():
    dt = _module()
    target = dt.DropRejectTarget(0)
    vtbl = target._interface.lpVtbl.contents
    this = ctypes.addressof(target._interface)
    point = ctypes.c_uint64((20 << 32) | 10)  # POINTL(x=10, y=20)，按值传递

    effect = wintypes.DWORD(1)  # DROPEFFECT_COPY
    assert vtbl.DragEnter(this, None, 0, point, byref(effect)) == dt.S_OK
    assert effect.value == dt.DROPEFFECT_NONE

    effect.value = 1
    assert vtbl.DragOver(this, 0, point, byref(effect)) == dt.S_OK
    assert effect.value == dt.DROPEFFECT_NONE

    effect.value = 1
    assert vtbl.Drop(this, None, 0, point, byref(effect)) == dt.S_OK
    assert effect.value == dt.DROPEFFECT_NONE

    assert vtbl.DragLeave(this) == dt.S_OK
