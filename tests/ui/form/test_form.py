"""Form / FormItem / FormInstance 测试。"""

import time

from tiny_gui.platform.headless import HeadlessRunner
from tiny_gui.ui import (
    DatePicker,
    Form,
    FormItem,
    Input,
    Select,
    ValidateStatus,
    Window,
    use_form,
)


def _mount(root):
    win = Window(title="t", width=520, height=420, child=root)
    runner = HeadlessRunner(win)
    runner.setup()
    return win, runner


def _pump_until(win, predicate, timeout=2.0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        win.event_loop.process_events()
        if predicate():
            return True
        time.sleep(0.01)
    return False


class TestFormValues:
    def test_initial_values_and_live_values(self):
        item = FormItem(name="username", label="用户名", child=Input())
        form = Form(initial_values={"username": "admin"}, children=[item])
        _, runner = _mount(form)
        try:
            runner.pump_frame()
            assert form.values == {"username": "admin"}
            item.control.value = "guest"
            # 程序化赋值不触发 on_change，但读取实时值
            assert form.values == {"username": "guest"}
            assert form.get_field_value("username") == "guest"
        finally:
            runner.teardown()

    def test_control_change_updates_values_and_on_values_change(self):
        changes = []
        item = FormItem(name="username", child=Input())
        form = Form(
            on_values_change=lambda changed, values: changes.append((changed, values)),
            children=[item],
        )
        _, runner = _mount(form)
        try:
            runner.pump_frame()
            item.control.value = "abc"
            item.control.on_change("abc")
            assert changes == [({"username": "abc"}, {"username": "abc"})]
        finally:
            runner.teardown()

    def test_initial_value_captured_from_control(self):
        item = FormItem(name="age", child=Input(value="18"))
        form = Form(children=[item])
        _, runner = _mount(form)
        try:
            runner.pump_frame()
            form.set_field_value("age", "20")
            form.reset_fields()
            assert item.value == "18"
        finally:
            runner.teardown()


class TestFormValidation:
    def test_required_and_pattern(self):
        name_item = FormItem(
            name="username",
            label="用户名",
            rules=[
                {"required": True, "message": "请输入用户名"},
                {"pattern": r"^[a-zA-Z]{3,}$", "message": "用户名须为 3 位以上字母"},
            ],
            child=Input(),
        )
        form = Form(children=[name_item])
        _, runner = _mount(form)
        try:
            runner.pump_frame()
            errors = form.validate_fields()
            assert errors == {"username": "请输入用户名"}
            assert name_item.control.status == ValidateStatus.ERROR
            assert name_item.error_message == "请输入用户名"

            form.set_field_value("username", "ab")
            assert form.validate_fields() == {"username": "用户名须为 3 位以上字母"}

            form.set_field_value("username", "abc")
            assert form.validate_fields() == {}
            assert name_item.control.status is None
            assert name_item.error_message is None
        finally:
            runner.teardown()

    def test_validator_and_type_rules(self):
        async_ok = FormItem(name="email", rules=[{"type": "email", "message": "邮箱格式错误"}], child=Input())
        fail_item = FormItem(
            name="age",
            rules=[{"validator": lambda value: None if value != "0" else "年龄不能为 0"}],
            child=Input(),
        )
        form = Form(children=[async_ok, fail_item])
        _, runner = _mount(form)
        try:
            runner.pump_frame()
            form.set_field_value("email", "not-an-email")
            assert form.validate_fields("email") == {"email": "邮箱格式错误"}
            form.set_field_value("email", "a@b.com")
            assert form.validate_fields("email") == {}

            form.set_field_value("age", "0")
            assert form.validate_fields("age") == {"age": "年龄不能为 0"}
        finally:
            runner.teardown()

    def test_required_derived_mark_and_custom_help(self):
        item = FormItem(name="f", label="字段", rules=[{"required": True}], help="固定帮助", child=Input())
        form = Form(children=[item])
        _, runner = _mount(form)
        try:
            ctx = runner.pump_frame()
            assert "*" in ctx.texts()
            assert "固定帮助" in ctx.texts()
            assert item.required is True
        finally:
            runner.teardown()

    def test_validate_status_override_sets_control_status(self):
        item = FormItem(name="f", label="字段", validate_status="warning", child=Input())
        form = Form(children=[item])
        _, runner = _mount(form)
        try:
            runner.pump_frame()
            assert item.control.status == ValidateStatus.WARNING
            item.validate_status = None
            assert item.control.status is None
        finally:
            runner.teardown()

    def test_validate_on_change(self):
        item = FormItem(
            name="code",
            rules=[{"required": True, "message": "必填"}],
            validate_on_change=True,
            child=Input(),
        )
        form = Form(children=[item])
        _, runner = _mount(form)
        try:
            runner.pump_frame()
            item.control.on_change("")
            assert item.control.status == ValidateStatus.ERROR
            item.control.value = "x"
            item.control.on_change("x")
            assert item.control.status is None
        finally:
            runner.teardown()

    def test_async_validator(self):
        async def check(value):
            return None if value == "ok" else "异步校验失败"

        item = FormItem(name="code", rules=[{"validator": check}], child=Input())
        form = Form(children=[item])
        win, runner = _mount(form)
        try:
            runner.pump_frame()
            results = []
            form.set_field_value("code", "bad")
            assert form.validate_fields(on_complete=results.append) is None
            assert _pump_until(win, lambda: bool(results))
            assert results == [{"code": "异步校验失败"}]
            assert item.control.status == ValidateStatus.ERROR

            results.clear()
            form.set_field_value("code", "ok")
            form.validate_fields(on_complete=results.append)
            assert _pump_until(win, lambda: bool(results))
            assert results == [{}]
            assert item.control.status is None
        finally:
            runner.teardown()

    def test_submit_callbacks(self):
        item = FormItem(name="username", rules=[{"required": True, "message": "必填"}], child=Input())
        finished = []
        failed = []
        form = Form(
            on_finish=finished.append,
            on_finish_failed=failed.append,
            children=[item],
        )
        _, runner = _mount(form)
        try:
            runner.pump_frame()
            form.submit()
            assert failed == [{"username": "必填"}]
            assert finished == []

            form.set_field_value("username", "admin")
            form.submit()
            assert finished == [{"username": "admin"}]
        finally:
            runner.teardown()


class TestFormItemLinkage:
    def test_dependencies_revalidate(self):
        password = FormItem(name="password", rules=[{"required": True, "message": "请输入密码"}], child=Input())
        confirm = FormItem(
            name="confirm",
            dependencies=["password"],
            rules=[{"validator": lambda value: "两次密码不一致" if value != password.value else None}],
            child=Input(),
        )
        form = Form(children=[password, confirm])
        _, runner = _mount(form)
        try:
            runner.pump_frame()
            form.set_field_value("password", "123")
            form.set_field_value("confirm", "456")
            assert form.validate_fields("confirm") == {"confirm": "两次密码不一致"}

            # 依赖字段变化后重新校验（已校验过的项）
            form.set_field_value("password", "456")
            confirm.control.on_change("456")
            assert form.validate_fields("confirm") == {}
        finally:
            runner.teardown()

    def test_should_update_predicate(self):
        calls = []

        def predicate(values):
            calls.append(values)
            return values.get("trigger") == "go"

        target = FormItem(name="target", should_update=predicate, child=Input())
        trigger = FormItem(name="trigger", child=Input())
        form = Form(children=[trigger, target])
        _, runner = _mount(form)
        try:
            runner.pump_frame()
            trigger.control.value = "stop"
            trigger.control.on_change("stop")
            assert calls[-1] == {"trigger": "stop", "target": ""}
            trigger.control.value = "go"
            trigger.control.on_change("go")
            assert calls[-1] == {"trigger": "go", "target": ""}
        finally:
            runner.teardown()


class TestFormInstance:
    def test_use_form_delegates(self):
        instance = use_form()
        item = FormItem(name="username", rules=[{"required": True, "message": "必填"}], child=Input())
        form = Form(form=instance, initial_values={"username": "admin"}, children=[item])
        _, runner = _mount(form)
        try:
            runner.pump_frame()
            assert instance.is_attached
            assert instance.values == {"username": "admin"}
            assert instance.validate_fields() == {}
            instance.set_field_value("username", "")
            assert instance.validate_fields() == {"username": "必填"}
            instance.reset_fields()
            assert instance.values == {"username": "admin"}
        finally:
            runner.teardown()
        assert not instance.is_attached


class TestControlStatus:
    def test_input_status_accepts_string(self):
        inp = Input()
        inp.status = "error"
        assert inp.status == ValidateStatus.ERROR
        inp.status = "warning"
        assert inp.status == ValidateStatus.WARNING
        inp.status = None
        assert inp.status is None

    def test_select_and_datepicker_status(self):
        sel = Select(options=[{"label": "A", "value": "a"}])
        sel.status = "error"
        assert sel.status == ValidateStatus.ERROR

        picker = DatePicker()
        picker.status = "warning"
        assert picker.status == ValidateStatus.WARNING
        assert picker._trigger_input.status == ValidateStatus.WARNING

    def test_invalid_status_rejected(self):
        inp = Input()
        try:
            inp.status = "nonsense"
        except ValueError:
            pass
        else:  # pragma: no cover
            raise AssertionError("非法 status 应抛 ValueError")


class TestFormGridColumns:
    def test_form_form_instance_param(self):
        instance = use_form()
        form = Form(form=instance, children=[FormItem(name="a", child=Input())])
        _, runner = _mount(form)
        try:
            runner.pump_frame()
            assert form.form is instance
            assert instance.is_attached
        finally:
            runner.teardown()

    def test_old_form_params_removed(self):
        for kwargs in ({"instance": use_form()}, {"label_width": 96}):
            try:
                Form(**kwargs)
            except (ValueError, TypeError):
                pass
            else:  # pragma: no cover
                raise AssertionError(f"旧参数 {sorted(kwargs)} 应报错")

    def test_label_col_int_and_dict(self):
        item = FormItem(name="a", label="A", label_col=4, wrapper_col={"span": 18, "offset": 2})
        assert item.label_col == 4
        assert item.wrapper_col == {"span": 18, "offset": 2}

    def test_invalid_cols_rejected(self):
        for kwargs in ({"label_col": 25}, {"label_col": {"span": 20, "offset": 10}}, {"label_col": {"offset": 2}}, {"label_col": True}):
            try:
                FormItem(name="a", label="A", **kwargs)
            except (ValueError, TypeError):
                pass
            else:  # pragma: no cover
                raise AssertionError(f"非法栅格 {kwargs} 应报错")
        try:
            FormItem(name="a", label="A", label_col=16, wrapper_col=16)
        except ValueError:
            pass
        else:  # pragma: no cover
            raise AssertionError("label_col + wrapper_col 超过 24 栅格应抛 ValueError")

    def test_horizontal_grid_widths(self):
        item = FormItem(name="a", label="标签", label_col=6, wrapper_col=18, child=Input())
        form = Form(layout="horizontal", children=[item])
        _, runner = _mount(form)
        try:
            runner.pump_frame()
            root = item._root
            label_box = root._label
            body = root._body
            assert root.width > 0
            assert abs(label_box.width - root.width * 6 / 24) < 1
            assert abs(body.width - root.width * 18 / 24) < 1
            assert body.offset_x >= label_box.offset_x + label_box.width - 0.5
        finally:
            runner.teardown()

    def test_form_level_cols_inherited(self):
        item = FormItem(name="a", label="标签", child=Input())
        form = Form(layout="horizontal", label_col=8, wrapper_col=16, children=[item])
        _, runner = _mount(form)
        try:
            runner.pump_frame()
            assert abs(item._root._label.width - item._root.width * 8 / 24) < 1
        finally:
            runner.teardown()

    def test_vertical_ignores_cols(self):
        item = FormItem(name="a", label="标签", label_col=6, wrapper_col=18, child=Input())
        form = Form(layout="vertical", children=[item])
        _, runner = _mount(form)
        try:
            runner.pump_frame()
            root = item._root
            # vertical 结构的根是 VBox（非栅格行），控件占满整行
            assert item._body.width == root.width
        finally:
            runner.teardown()

    def test_inline_layout_applies_grid(self):
        item = FormItem(name="a", label="标签", label_col=4, wrapper_col=12, child=Input())
        form = Form(layout="inline", children=[item])
        _, runner = _mount(form)
        try:
            runner.pump_frame()
            root = item._root
            assert abs(root._label.width - root.width * 4 / 24) < 1
            assert abs(root._body.width - root.width * 12 / 24) < 1
        finally:
            runner.teardown()
