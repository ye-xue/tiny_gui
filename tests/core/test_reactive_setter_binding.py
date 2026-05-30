"""测试响应式 setter 自动绑定功能

验证 Component 的 property setter 自动检测响应式值并创建绑定，
支持运行时动态切换绑定。
"""

from tiny_gui import create_signal, create_computed, Component
from tiny_gui.ui.display.text import Text
from tiny_gui.ui.display.button import Button
from tiny_gui.ui.display.progress import Progress
from tiny_gui.ui.form.slider import Slider


class TestAutoSetterBinding:
    """测试 setter 自动检测响应式值"""

    def test_init_with_signal(self):
        """构造时传入 Signal，自动创建绑定"""
        text_signal, set_text = create_signal("Hello")
        text_comp = Text(text=text_signal)

        assert text_comp.text == "Hello"
        assert "text" in text_comp._reactive_binding_map

        set_text("World")
        assert text_comp.text == "World"

    def test_init_with_plain_value(self):
        """构造时传入普通值，不创建绑定"""
        text_comp = Text(text="Hello")

        assert text_comp.text == "Hello"
        assert "text" not in text_comp._reactive_binding_map

    def test_direct_setattr_with_signal(self):
        """直接 self.xxx = signal_getter 自动创建绑定"""
        text_signal, set_text = create_signal("初始")
        text_comp = Text(text="静态")
        assert "text" not in text_comp._reactive_binding_map

        text_comp.text = text_signal
        assert text_comp.text == "初始"
        assert "text" in text_comp._reactive_binding_map

        set_text("更新")
        assert text_comp.text == "更新"

    def test_direct_setattr_with_plain_value(self):
        """直接 self.xxx = plain_value 正常赋值"""
        text_comp = Text(text="初始")
        text_comp.text = "新值"
        assert text_comp.text == "新值"
        assert "text" not in text_comp._reactive_binding_map

    def test_font_size_signal_binding(self):
        """Text.font_size 支持 Signal 绑定"""
        size_signal, set_size = create_signal(16)
        text_comp = Text(text="Hello", font_size=size_signal)

        assert text_comp.font_size == 16
        assert text_comp.effective_font_size == 16

        set_size(24)
        assert text_comp.font_size == 24
        assert text_comp.effective_font_size == 24

    def test_multiple_signals_on_same_component(self):
        """同一组件多个属性绑定不同 Signal"""
        text_signal, set_text = create_signal("Hello")
        bold_signal, set_bold = create_signal(False)

        text_comp = Text(text=text_signal, bold=bold_signal)
        assert text_comp.text == "Hello"
        assert text_comp.bold is False

        set_text("World")
        assert text_comp.text == "World"

        set_bold(True)
        assert text_comp.bold is True

    def test_computed_binding(self):
        """Computed getter 也能自动绑定"""
        count, set_count = create_signal(5)
        double = create_computed(lambda: count() * 2)

        text_comp = Text(text=double)
        assert text_comp.text == 10

        set_count(7)
        assert text_comp.text == 14

    def test_mixed_reactive_and_plain(self):
        """构造时混合传入 Signal 和普通值"""
        text_signal, set_text = create_signal("Hello")
        text_comp = Text(text=text_signal, font_size=20, bold=True)

        assert text_comp.text == "Hello"
        assert text_comp.font_size == 20
        assert text_comp.bold is True

        set_text("World")
        assert text_comp.text == "World"
        assert text_comp.font_size == 20


class TestRuntimeBindingSwitch:
    """测试运行时动态切换绑定"""

    def test_switch_signal_to_another_signal(self):
        """响应式切换到另一个响应式"""
        signal_a, set_a = create_signal("A")
        signal_b, set_b = create_signal("B")

        text_comp = Text(text=signal_a)
        assert text_comp.text == "A"

        text_comp.text = signal_b
        assert text_comp.text == "B"

        set_a("A更新")
        assert text_comp.text == "B", "旧 Signal 变化不应影响组件"

        set_b("B更新")
        assert text_comp.text == "B更新"

    def test_switch_signal_to_plain_value(self):
        """响应式切换到普通值，断开绑定"""
        text_signal, set_text = create_signal("响应式")
        text_comp = Text(text=text_signal)

        assert text_comp.text == "响应式"
        assert "text" in text_comp._reactive_binding_map

        text_comp.text = "静态值"
        assert text_comp.text == "静态值"
        assert "text" not in text_comp._reactive_binding_map

        set_text("不应该更新")
        assert text_comp.text == "静态值", "Signal 变化不应影响已断开绑定的组件"

    def test_switch_plain_to_signal(self):
        """普通值切换到响应式，建立绑定"""
        text_comp = Text(text="静态")
        assert "text" not in text_comp._reactive_binding_map

        text_signal, set_text = create_signal("响应式")
        text_comp.text = text_signal
        assert text_comp.text == "响应式"
        assert "text" in text_comp._reactive_binding_map

        set_text("更新")
        assert text_comp.text == "更新"

    def test_switch_plain_to_plain(self):
        """普通值切换到普通值，不建立绑定"""
        text_comp = Text(text="A")
        assert text_comp.text == "A"
        assert "text" not in text_comp._reactive_binding_map

        text_comp.text = "B"
        assert text_comp.text == "B"
        assert "text" not in text_comp._reactive_binding_map

    def test_switch_signal_to_signal_cleans_old_effect(self):
        """切换 Signal 时，旧的 effect 被正确清理"""
        signal_a, set_a = create_signal("A")
        signal_b, set_b = create_signal("B")

        text_comp = Text(text=signal_a)
        sub_count_after_init = len(text_comp._reactive_subscriptions)

        text_comp.text = signal_b
        sub_count_after_switch = len(text_comp._reactive_subscriptions)

        assert sub_count_after_switch == sub_count_after_init, \
            "切换绑定后订阅数应保持不变（旧绑定清理 + 新绑定添加）"

    def test_switch_signal_to_plain_cleans_effect(self):
        """从 Signal 切换到普通值时，effect 被正确清理"""
        text_signal, set_text = create_signal("响应式")
        text_comp = Text(text=text_signal)

        sub_count_with_binding = len(text_comp._reactive_subscriptions)
        text_comp.text = "静态值"
        sub_count_after_cleanup = len(text_comp._reactive_subscriptions)

        assert sub_count_after_cleanup == sub_count_with_binding - 1, \
            "断开绑定后订阅数应减少 1"

    def test_switch_plain_to_signal_adds_effect(self):
        """从普通值切换到 Signal 时，effect 被正确添加"""
        text_comp = Text(text="静态")
        sub_count_before = len(text_comp._reactive_subscriptions)

        text_signal, set_text = create_signal("响应式")
        text_comp.text = text_signal
        sub_count_after = len(text_comp._reactive_subscriptions)

        assert sub_count_after == sub_count_before + 1, \
            "建立绑定后订阅数应增加 1"

    def test_switch_plain_to_plain_no_effect_change(self):
        """普通值切换到普通值，订阅数不变"""
        text_comp = Text(text="A")
        sub_count_before = len(text_comp._reactive_subscriptions)

        text_comp.text = "B"
        sub_count_after = len(text_comp._reactive_subscriptions)

        assert sub_count_after == sub_count_before, \
            "普通值之间切换不应改变订阅数"
        assert "text" not in text_comp._reactive_binding_map

    def test_multiple_switches(self):
        """多次切换绑定（遍历所有切换类型），状态始终正确"""
        signal_a, set_a = create_signal("A")
        signal_b, set_b = create_signal("B")

        text_comp = Text(text=signal_a)
        assert text_comp.text == "A"

        text_comp.text = signal_b
        assert text_comp.text == "B"
        set_a("A1")
        assert text_comp.text == "B"

        text_comp.text = "静态"
        assert text_comp.text == "静态"
        set_b("B1")
        assert text_comp.text == "静态"

        text_comp.text = signal_a
        assert text_comp.text == "A1"
        set_a("A2")
        assert text_comp.text == "A2"


class TestComponentSpecificBinding:
    """测试各组件的响应式绑定"""

    def test_button_text_signal(self):
        """Button.text 支持 Signal"""
        text_signal, set_text = create_signal("Click")
        btn = Button(text=text_signal)

        assert btn.text == "Click"
        set_text("Submit")
        assert btn.text == "Submit"

    def test_button_font_size_signal(self):
        """Button.font_size 支持 Signal"""
        size_signal, set_size = create_signal(14)
        btn = Button(text="Btn", font_size=size_signal)

        assert btn.font_size == 14
        set_size(18)
        assert btn.font_size == 18

    def test_progress_value_signal(self):
        """Progress.value 支持 Signal"""
        value_signal, set_value = create_signal(30)
        progress = Progress(value=value_signal)

        assert progress.value == 30
        set_value(80)
        assert progress.value == 80

    def test_progress_color_signal(self):
        """Progress.color 支持 Signal"""
        color_signal, set_color = create_signal("#409EFF")
        progress = Progress(color=color_signal)

        assert progress.color == "#409EFF"
        set_color("#67C23A")
        assert progress.color == "#67C23A"

    def test_slider_value_signal(self):
        """Slider.value 支持 Signal"""
        value_signal, set_value = create_signal(50)
        slider = Slider(value=value_signal)

        assert slider.value == 50
        set_value(80)
        assert slider.value == 80


class TestCleanupOnUnmount:
    """测试组件卸载时的清理"""

    def test_unmount_clears_all_bindings(self):
        """组件卸载时清理所有绑定"""
        text_signal, set_text = create_signal("Hello")
        bold_signal, set_bold = create_signal(False)

        text_comp = Text(text=text_signal, bold=bold_signal)
        assert len(text_comp._reactive_subscriptions) > 0

        text_comp.unmount()
        assert len(text_comp._reactive_subscriptions) == 0
        assert len(text_comp._reactive_binding_map) == 0


class TestNewPropSetters:
    """测试新增的 property setter 响应式绑定"""

    def test_progress_track_color_signal(self):
        """Progress.track_color 支持 Signal"""
        color_signal, set_color = create_signal("#E6A23C")
        progress = Progress(track_color=color_signal)
        assert progress.track_color == "#E6A23C"
        set_color("#67C23A")
        assert progress.track_color == "#67C23A"

    def test_progress_stroke_width_signal(self):
        """Progress.stroke_width 支持 Signal"""
        width_signal, set_width = create_signal(4)
        progress = Progress(stroke_width=width_signal)
        assert progress.stroke_width == 4
        set_width(8)
        assert progress.stroke_width == 8

    def test_progress_bar_height_signal(self):
        """Progress.bar_height 支持 Signal"""
        height_signal, set_height = create_signal(10)
        progress = Progress(bar_height=height_signal)
        assert progress.bar_height == 10
        set_height(16)
        assert progress.bar_height == 16

    def test_progress_circle_size_signal(self):
        """Progress.circle_size 支持 Signal"""
        size_signal, set_size = create_signal(80)
        progress = Progress(circle_size=size_signal)
        assert progress.circle_size == 80
        set_size(100)
        assert progress.circle_size == 100

    def test_progress_font_size_signal(self):
        """Progress.font_size 支持 Signal"""
        size_signal, set_size = create_signal(14)
        progress = Progress(font_size=size_signal)
        assert progress.font_size == 14
        set_size(20)
        assert progress.font_size == 20

    def test_slider_thumb_size_signal(self):
        """Slider.thumb_size 支持 Signal"""
        size_signal, set_size = create_signal(18)
        slider = Slider(thumb_size=size_signal)
        assert slider.thumb_size == 18
        set_size(24)
        assert slider.thumb_size == 24

    def test_slider_font_size_signal(self):
        """Slider.font_size 支持 Signal"""
        size_signal, set_size = create_signal(16)
        slider = Slider(font_size=size_signal)
        assert slider.font_size == 16
        set_size(22)
        assert slider.font_size == 22

    def test_badge_color_signal(self):
        """Badge.color 支持 Signal"""
        from tiny_gui.ui.display.badge import Badge
        color_signal, set_color = create_signal("#409EFF")
        badge = Badge(color=color_signal, value=5)
        assert badge.color == "#409EFF"
        set_color("#E6A23C")
        assert badge.color == "#E6A23C"

    def test_badge_font_size_signal(self):
        """Badge.font_size 支持 Signal"""
        from tiny_gui.ui.display.badge import Badge
        size_signal, set_size = create_signal(12)
        badge = Badge(font_size=size_signal, value=5)
        assert badge.font_size == 12
        set_size(18)
        assert badge.font_size == 18

    def test_input_padding_x_signal(self):
        """Input.padding_x 支持 Signal"""
        from tiny_gui.ui.form.input import Input
        pad_signal, set_pad = create_signal(10)
        inp = Input(padding_x=pad_signal)
        assert inp.padding_x == 10
        set_pad(20)
        assert inp.padding_x == 20

    def test_input_font_size_signal(self):
        """Input.font_size 支持 Signal"""
        from tiny_gui.ui.form.input import Input
        size_signal, set_size = create_signal(14)
        inp = Input(font_size=size_signal)
        assert inp.font_size == 14
        set_size(18)
        assert inp.font_size == 18

    def test_button_only_text_signal(self):
        """Button.only_text 支持 Signal"""
        flag_signal, set_flag = create_signal(False)
        btn = Button(only_text=flag_signal)
        assert btn.only_text is False
        set_flag(True)
        assert btn.only_text is True

    def test_button_plain_signal(self):
        """Button.plain 支持 Signal"""
        flag_signal, set_flag = create_signal(False)
        btn = Button(plain=flag_signal)
        assert btn.plain is False
        set_flag(True)
        assert btn.plain is True

    def test_positioned_top_signal(self):
        """Positioned.top 支持 Signal"""
        from tiny_gui.ui.layouts.stack import Positioned
        top_signal, set_top = create_signal(20)
        pos = Positioned(top=top_signal)
        assert pos.top == 20
        set_top(40)
        assert pos.top == 40

    def test_icon_color_signal(self):
        """Icon.color 支持 Signal"""
        from tiny_gui.ui.display.icon import Icon
        color_signal, set_color = create_signal("#409EFF")
        icon = Icon(color=color_signal)
        assert icon.color == "#409EFF"
        set_color("#67C23A")
        assert icon.color == "#67C23A"

    def test_icon_stroke_width_signal(self):
        """Icon.stroke_width 支持 Signal"""
        from tiny_gui.ui.display.icon import Icon
        width_signal, set_width = create_signal(2.0)
        icon = Icon(stroke_width=width_signal)
        assert icon.stroke_width == 2.0
        set_width(4.0)
        assert icon.stroke_width == 4.0

    def test_loading_overlay_opacity_signal(self):
        """Loading.overlay_opacity 支持 Signal"""
        from tiny_gui.ui.feedback.loading import Loading
        opacity_signal, set_opacity = create_signal(0.3)
        loading = Loading(overlay_opacity=opacity_signal)
        assert loading.overlay_opacity == 0.3
        set_opacity(0.8)
        assert loading.overlay_opacity == 0.8

    def test_avatar_color_signal(self):
        """Avatar.color 支持 Signal"""
        from tiny_gui.ui.display.avatar import Avatar
        color_signal, set_color = create_signal("#409EFF")
        avatar = Avatar(text="A", color=color_signal)
        assert avatar.color == "#409EFF"
        set_color("#E6A23C")
        assert avatar.color == "#E6A23C"

    def test_tooltip_bg_color_signal(self):
        """Tooltip.bg_color 支持 Signal"""
        from tiny_gui.ui.feedback.tooltip import Tooltip
        color_signal, set_color = create_signal("#303133")
        tooltip = Tooltip(content="tip", color=color_signal)
        assert tooltip.bg_color == "#303133"
        set_color("#409EFF")
        assert tooltip.bg_color == "#409EFF"

    def test_runtime_binding_cleanup_on_unmount(self):
        """运行时创建的绑定在卸载时也被清理"""
        text_comp = Text(text="静态")

        text_signal, set_text = create_signal("动态")
        text_comp.text = text_signal
        assert "text" in text_comp._reactive_binding_map

        text_comp.unmount()
        assert len(text_comp._reactive_subscriptions) == 0
        assert len(text_comp._reactive_binding_map) == 0
