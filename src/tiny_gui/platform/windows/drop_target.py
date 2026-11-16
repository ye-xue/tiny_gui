"""Windows OLE IDropTarget：文件拖放禁用时的“禁止”光标反馈。

``DragAcceptFiles``（``WS_EX_ACCEPTFILES`` + ``WM_DROPFILES``）只提供
“接受拖放”的投递路径，无法表达“拒绝”的悬停光标。禁用文件拖放时注册
本模块的最小 ``IDropTarget``，``DragEnter`` / ``DragOver`` / ``Drop``
一律返回 ``DROPEFFECT_NONE``，由 OLE 绘制禁止光标（circle-slash）。

拒绝路径不读取 ``IDataObject``，只写回 effect；启用路径仍由
``DragAcceptFiles`` + ``WM_DROPFILES`` 投递 ``DROP_FILES`` 事件。
"""

import ctypes
from ctypes import (
    POINTER,
    WINFUNCTYPE,
    Structure,
    byref,
    c_long,
    c_ubyte,
    c_ulong,
    c_void_p,
    cast,
    windll,
    wintypes,
)

from ...core.logger import logger
from .threading_support import acquire_ole_initialization, release_ole_initialization

ole32 = windll.ole32
ole32.RegisterDragDrop.argtypes = [wintypes.HWND, c_void_p]
ole32.RegisterDragDrop.restype = c_long
ole32.RevokeDragDrop.argtypes = [wintypes.HWND]
ole32.RevokeDragDrop.restype = c_long

S_OK = 0
E_NOINTERFACE = ctypes.c_long(0x80004002).value
DROPEFFECT_NONE = 0


class GUID(Structure):
    """Windows GUID（IID 比较用）"""

    _fields_ = [
        ("Data1", wintypes.DWORD),
        ("Data2", wintypes.WORD),
        ("Data3", wintypes.WORD),
        ("Data4", c_ubyte * 8),
    ]


IID_IUnknown = GUID(0x00000000, 0, 0, (0xC0, 0, 0, 0, 0, 0, 0, 0x46))
IID_IDropTarget = GUID(0x00000122, 0, 0, (0xC0, 0, 0, 0, 0, 0, 0, 0x46))

_QueryInterface = WINFUNCTYPE(c_long, c_void_p, POINTER(GUID), POINTER(c_void_p))
_AddRef = WINFUNCTYPE(c_ulong, c_void_p)
_Release = WINFUNCTYPE(c_ulong, c_void_p)
# POINTL 按值传递（两个 LONG，共 8 字节）。用 ABI 等价的 uint64 承载：
# x86 stdcall 下 8 字节栈槽、x64 下单个 64 位整数寄存器，均与 POINTL 一致；
# ctypes 3.8 32 位在回调中使用 Structure 按值参数会崩溃，故不直接用 POINT。
_PointArg = ctypes.c_uint64
_DragEnter = WINFUNCTYPE(
    c_long, c_void_p, c_void_p, wintypes.DWORD, _PointArg, POINTER(wintypes.DWORD)
)
_DragOver = WINFUNCTYPE(c_long, c_void_p, wintypes.DWORD, _PointArg, POINTER(wintypes.DWORD))
_DragLeave = WINFUNCTYPE(c_long, c_void_p)
_Drop = WINFUNCTYPE(
    c_long, c_void_p, c_void_p, wintypes.DWORD, _PointArg, POINTER(wintypes.DWORD)
)


class _IDropTargetVtbl(Structure):
    _fields_ = [
        ("QueryInterface", _QueryInterface),
        ("AddRef", _AddRef),
        ("Release", _Release),
        ("DragEnter", _DragEnter),
        ("DragOver", _DragOver),
        ("DragLeave", _DragLeave),
        ("Drop", _Drop),
    ]


class _IDropTarget(Structure):
    _fields_ = [("lpVtbl", POINTER(_IDropTargetVtbl))]


def _guid_matches(guid: GUID, expected: GUID) -> bool:
    return (
        guid.Data1 == expected.Data1
        and guid.Data2 == expected.Data2
        and guid.Data3 == expected.Data3
        and bytes(guid.Data4) == bytes(expected.Data4)
    )


class DropRejectTarget:
    """最小 IDropTarget：始终拒绝拖放，让 OLE 显示“禁止”光标。

    对象生命周期由 WindowsWindow 持有：``register()`` 后 OLE 可能 AddRef /
    Release；本类的 Release 只递减计数，不释放 Python 对象，避免回调期间
    对象被回收。窗口销毁前调用 ``revoke()`` 注销。
    """

    def __init__(self, hwnd):
        self._hwnd = hwnd
        self._ref_count = 1  # 本对象自身持有的引用
        self._vtbl = _IDropTargetVtbl(
            _QueryInterface(self._query_interface),
            _AddRef(self._add_ref),
            _Release(self._release),
            _DragEnter(self._drag_enter),
            _DragOver(self._drag_over),
            _DragLeave(self._drag_leave),
            _Drop(self._drop),
        )
        self._interface = _IDropTarget(cast(byref(self._vtbl), POINTER(_IDropTargetVtbl)))
        self._registered = False
        self._ole_acquired = False

    @property
    def is_registered(self) -> bool:
        return self._registered

    def register(self) -> bool:
        """注册为窗口的 OLE 拖放目标（幂等）。

        ``RegisterDragDrop`` 要求线程已初始化 OLE；本方法按需获取
        ``OleInitialize`` 引用，并在注册失败或 ``revoke()`` 时配对释放。
        """
        if self._registered:
            return True
        if not self._ole_acquired:
            self._ole_acquired = acquire_ole_initialization()
        if not self._ole_acquired:
            return False
        try:
            hr = ole32.RegisterDragDrop(self._hwnd, cast(byref(self._interface), c_void_p))
            self._registered = hr == S_OK
            if not self._registered:
                logger.warning("RegisterDragDrop failed: 0x%08X", hr & 0xFFFFFFFF)
        except OSError as exc:
            logger.warning("RegisterDragDrop failed: %s", exc)
            self._registered = False
        if not self._registered:
            release_ole_initialization()
            self._ole_acquired = False
        return self._registered

    def revoke(self) -> None:
        """注销拖放目标（幂等）。"""
        if self._registered:
            try:
                ole32.RevokeDragDrop(self._hwnd)
            except OSError as exc:
                logger.debug("RevokeDragDrop failed: %s", exc)
            self._registered = False
        if self._ole_acquired:
            release_ole_initialization()
            self._ole_acquired = False

    # ---------------- COM vtable ----------------

    def _query_interface(self, this, riid, ppv):
        if not ppv:
            return E_NOINTERFACE
        if riid:
            guid = riid.contents
            if _guid_matches(guid, IID_IUnknown) or _guid_matches(guid, IID_IDropTarget):
                ppv[0] = ctypes.addressof(self._interface)
                self._ref_count += 1
                return S_OK
        ppv[0] = None
        return E_NOINTERFACE

    def _add_ref(self, this):
        self._ref_count += 1
        return self._ref_count

    def _release(self, this):
        if self._ref_count > 0:
            self._ref_count -= 1
        return self._ref_count

    @staticmethod
    def _reject(pdw_effect):
        if pdw_effect:
            pdw_effect[0] = DROPEFFECT_NONE

    def _drag_enter(self, this, data_object, key_state, point, pdw_effect):
        self._reject(pdw_effect)
        return S_OK

    def _drag_over(self, this, key_state, point, pdw_effect):
        self._reject(pdw_effect)
        return S_OK

    def _drag_leave(self, this):
        return S_OK

    def _drop(self, this, data_object, key_state, point, pdw_effect):
        self._reject(pdw_effect)
        return S_OK
