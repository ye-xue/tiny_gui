"""平台后端注册表测试（tiny_gui.backends）

覆盖：
- 注册/注销/重复注册错误/工厂延迟调用
- select_backend 环境变量解析（未知后端 ValueError / 平台不可用 NotImplementedError）
- 内置后端可用性（windows 仅 win32）
- PlatformWindowManager 死别名移除
- 外部插件：TINY_GUI_BACKEND_PLUGIN + TINY_GUI_BACKEND 子进程探针
"""

import os
import subprocess
import sys

import pytest

from tiny_gui.backends import (
    BackendSpec,
    get_backend_spec,
    get_registered_backends,
    is_backend_available,
    register_backend,
    select_backend,
    unregister_backend,
)

_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def _dummy_builder():
    return BackendSpec(window=object, system=object, renderer=object)


@pytest.fixture
def temp_backend():
    """注册临时后端，测试结束自动注销（避免污染全局注册表）。"""
    names = []

    def _register(name, builder, **kwargs):
        register_backend(name, builder, **kwargs)
        names.append(name)

    yield _register

    for name in names:
        unregister_backend(name)


class TestRegistry:
    def test_builtins_registered(self):
        names = get_registered_backends()
        assert "windows" in names
        assert "headless" in names

    def test_registered_backends_sorted(self):
        names = get_registered_backends()
        assert names == sorted(names)

    def test_duplicate_registration_raises(self, temp_backend):
        temp_backend("dup_probe", _dummy_builder)
        with pytest.raises(ValueError):
            register_backend("dup_probe", _dummy_builder)

    def test_unregister_unknown_returns_false(self):
        assert unregister_backend("no_such_backend_xyz") is False

    def test_builder_invoked_lazily(self, temp_backend):
        calls = []

        def builder():
            calls.append(1)
            return BackendSpec(window=object, system=object, renderer=object)

        temp_backend("lazy_probe", builder)
        assert calls == []  # 注册不触发 builder（平台模块延迟导入）
        spec = get_backend_spec("lazy_probe")
        assert calls == [1]
        assert spec.window is object

    def test_get_backend_spec_unknown_raises(self):
        with pytest.raises(ValueError):
            get_backend_spec("no_such_backend_xyz")

    def test_windows_availability_matches_platform(self):
        assert is_backend_available("windows") == (sys.platform == "win32")
        assert is_backend_available("headless") is True

    def test_unknown_backend_availability_false(self):
        assert is_backend_available("no_such_backend_xyz") is False


class TestSelectBackend:
    def test_env_selects_registered(self, monkeypatch):
        monkeypatch.setenv("TINY_GUI_BACKEND", "headless")
        assert select_backend() == "headless"

    def test_env_is_normalized(self, monkeypatch):
        monkeypatch.setenv("TINY_GUI_BACKEND", "  HEADLESS  ")
        assert select_backend() == "headless"

    def test_unknown_env_raises_value_error(self, monkeypatch):
        monkeypatch.setenv("TINY_GUI_BACKEND", "bogus_backend")
        with pytest.raises(ValueError, match="Unknown TINY_GUI_BACKEND"):
            select_backend()

    def test_unavailable_backend_raises(self, monkeypatch, temp_backend):
        temp_backend("unavailable_probe", _dummy_builder, available_on=("no_such_platform",))
        monkeypatch.setenv("TINY_GUI_BACKEND", "unavailable_probe")
        with pytest.raises(NotImplementedError):
            select_backend()

    @pytest.mark.skipif(sys.platform != "win32", reason="默认后端选择仅验证 win32 分支")
    def test_default_backend_windows(self, monkeypatch):
        monkeypatch.delenv("TINY_GUI_BACKEND", raising=False)
        assert select_backend() == "windows"


class TestPlatformWindowManagerRemoved:
    """P1-4：PlatformWindowManager 死别名移除（WindowManager 是后端内部助手）。"""

    def test_alias_removed(self):
        import tiny_gui.platform as platform_mod

        assert not hasattr(platform_mod, "PlatformWindowManager")

    def test_alias_not_exported(self):
        import tiny_gui.platform as platform_mod

        assert "PlatformWindowManager" not in platform_mod.__all__


_PLUGIN_SOURCE = '''\
from tiny_gui.backends import BackendSpec, register_backend


class FakeWindow:
    pass


class FakeSystem:
    def cleanup(self):
        pass


class FakeRenderer:
    pass


register_backend(
    "probe_fake",
    lambda: BackendSpec(window=FakeWindow, system=FakeSystem, renderer=FakeRenderer),
)
'''

_PROBE = """\
import tiny_gui.platform as platform

assert platform.get_platform_backend() == "probe_fake"
from probe_plugin import FakeRenderer, FakeSystem, FakeWindow

assert platform.PlatformWindow is FakeWindow
assert platform.PlatformSystem is FakeSystem
assert platform.PlatformRenderer is FakeRenderer
platform.shutdown_system()
print("ok")
"""


class TestExternalPlugin:
    def test_plugin_registration_via_env(self, tmp_path):
        (tmp_path / "probe_plugin.py").write_text(_PLUGIN_SOURCE, encoding="utf-8")
        env = dict(os.environ)
        env["TINY_GUI_BACKEND_PLUGIN"] = "probe_plugin"
        env["TINY_GUI_BACKEND"] = "probe_fake"
        env["PYTHONPATH"] = str(tmp_path) + os.pathsep + env.get("PYTHONPATH", "")
        result = subprocess.run(
            [sys.executable, "-c", _PROBE],
            capture_output=True,
            text=True,
            env=env,
            cwd=_REPO_ROOT,
        )
        assert result.returncode == 0, result.stderr
        assert "ok" in result.stdout

    def test_plugin_import_failure_fails_import(self):
        env = dict(os.environ)
        env["TINY_GUI_BACKEND_PLUGIN"] = "no_such_plugin_module_xyz"
        result = subprocess.run(
            [sys.executable, "-c", "import tiny_gui.platform"],
            capture_output=True,
            text=True,
            env=env,
            cwd=_REPO_ROOT,
        )
        assert result.returncode != 0
        assert "no_such_plugin_module_xyz" in result.stderr
