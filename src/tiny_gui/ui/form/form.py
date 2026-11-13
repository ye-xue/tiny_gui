"""Form / FormItem 表单体系（对齐 Ant Design）。

- 值收集：字段控件（Input / Select / DatePicker / Checkbox / Switch / ...）由
  ``FormItem(name=..., child=...)`` 托管，控件 ``on_change`` 后自动回写表单值。
- 校验：``required`` / ``pattern`` / ``min`` / ``max`` / ``len`` / ``type`` /
  ``enum`` / ``whitespace`` / ``validator``（同步或 async）。
- 联动：``dependencies``（依赖字段变化时重新校验）、``should_update``
  （值变化后的刷新谓词）、``Form.on_values_change``。
- 控件校验态：``FormItem.validate_status`` 与规则结果会同步到控件的 ``status``
  （Input / Select / DatePicker 等支持 error / warning 边框）。

异步校验：``validator`` 返回 awaitable 时在后台线程执行（``run_in_background``），
完成后回到主线程更新状态。无事件循环（未挂载 / 纯单元测试）时退化为同步执行。
"""

import asyncio
import copy
import inspect
import re
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence, Tuple, Union

from ...core.background import run_in_background
from ...core.logger import logger
from ...theme import theme_manager
from ..core import BoxConstraints, Component
from ..display import Text
from ..enums import (
    ComponentSize,
    CrossAxisAlignment,
    FormLayout,
    MainAxisAlignment,
    MainAxisSize,
    ValidateStatus,
)
from ..layouts import Column, Container, Expanded, Row
from ..layouts.container import ContainerAlignment

__all__ = ["Form", "FormItem", "FormInstance", "use_form"]

Rule = Union[Mapping[str, Any], Callable[[Any], Any]]

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_URL_RE = re.compile(r"^(https?|ftp)://[^\s/$.?#].[^\s]*$", re.IGNORECASE)

def cast_optional_str(value: Any) -> Optional[str]:
    return None if value is None else str(value)


def _normalize_validator_result(result: Any) -> Optional[str]:
    """validator 返回值 → 错误消息（None/True 视为通过）。"""
    if result is None or result is True:
        return None
    if result is False:
        return "校验失败"
    if isinstance(result, str):
        return result
    if isinstance(result, (list, tuple)):
        return str(result[0]) if result else "校验失败"
    return str(result) if result else None


def _run_awaitable(awaitable: Any, on_result: Callable[[Any], None], on_error: Callable[[BaseException], None], loop: Any) -> None:
    def _worker():
        return asyncio.run(awaitable)

    if loop is None:
        try:
            on_result(asyncio.run(awaitable))
        except Exception as exc:  # noqa: BLE001 - 校验异常统一转错误消息
            on_error(exc)
        return
    run_in_background(_worker, on_complete=on_result, on_error=on_error, event_loop=loop)


def _rule_message(rule: Mapping[str, Any], fallback: str) -> str:
    message = rule.get("message")
    return str(message) if message is not None else fallback


def _is_empty(value: Any) -> bool:
    if value is None:
        return True
    if isinstance(value, str):
        return value.strip() == ""
    if isinstance(value, (list, tuple)):
        return len(value) == 0 or all(_is_empty(item) for item in value)
    if isinstance(value, (dict, set)):
        return len(value) == 0
    return False


def _evaluate_rule(rule: Rule, value: Any) -> Union[None, str, Any]:
    """执行单条规则：返回 None（通过）/ 错误消息 / awaitable（异步 validator）。"""
    if callable(rule) and not isinstance(rule, Mapping):
        return rule(value)

    validator = rule.get("validator")
    required = bool(rule.get("required", False))

    if required and _is_empty(value):
        return _rule_message(rule, "该字段为必填项")

    if not _is_empty(value):
        if "whitespace" in rule and rule.get("whitespace") and isinstance(value, str) and not value.strip():
            return _rule_message(rule, "内容不能为空白字符")

        pattern = rule.get("pattern")
        if pattern is not None:
            regex = pattern if hasattr(pattern, "search") else re.compile(str(pattern))
            if not regex.search(str(value)):
                return _rule_message(rule, "格式不正确")

        enum_values = rule.get("enum")
        if enum_values is not None and value not in enum_values:
            return _rule_message(rule, "值不在允许范围内")

        rule_type = rule.get("type")
        if rule_type is not None and not _check_type(str(rule_type), value):
            return _rule_message(rule, f"类型应为 {rule_type}")

        if "len" in rule:
            try:
                length = len(value)
            except TypeError:
                length = None
            if length is not None and length != int(rule["len"]):
                return _rule_message(rule, f"长度必须为 {rule['len']}")

        if "min" in rule:
            bound = rule["min"]
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                if value < bound:
                    return _rule_message(rule, f"不能小于 {bound}")
            else:
                try:
                    if len(value) < int(bound):
                        return _rule_message(rule, f"长度不能小于 {bound}")
                except TypeError:
                    pass

        if "max" in rule:
            bound = rule["max"]
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                if value > bound:
                    return _rule_message(rule, f"不能大于 {bound}")
            else:
                try:
                    if len(value) > int(bound):
                        return _rule_message(rule, f"长度不能大于 {bound}")
                except TypeError:
                    pass

    if validator is not None:
        if not callable(validator):
            raise TypeError("rules 的 validator 必须是可调用对象")
        return validator(value)

    return None


def _check_type(rule_type: str, value: Any) -> bool:
    normalized = rule_type.strip().lower()
    if normalized == "email":
        return bool(_EMAIL_RE.match(str(value)))
    if normalized == "url":
        return bool(_URL_RE.match(str(value)))
    if normalized == "number":
        if isinstance(value, bool):
            return False
        if isinstance(value, (int, float)):
            return True
        try:
            float(str(value))
            return True
        except ValueError:
            return False
    if normalized == "integer":
        if isinstance(value, bool):
            return False
        if isinstance(value, int):
            return True
        try:
            int(str(value))
            return True
        except ValueError:
            return False
    if normalized == "array":
        return isinstance(value, (list, tuple, set))
    if normalized == "string":
        return isinstance(value, str)
    return True


def _validate_rules(
    value: Any,
    rules: Sequence[Rule],
    done: Callable[[Optional[str]], None],
    loop: Any,
) -> None:
    """顺序执行规则；遇到异步 validator 时挂起并在完成后继续。"""
    index = 0

    def step() -> None:
        nonlocal index
        while index < len(rules):
            rule = rules[index]
            index += 1
            try:
                outcome = _evaluate_rule(rule, value)
            except Exception as exc:  # noqa: BLE001 - 规则内部异常视为校验失败
                message = _rule_message(rule, str(exc)) if isinstance(rule, Mapping) else str(exc)
                done(message)
                return

            if inspect.isawaitable(outcome):
                rule_ref = rule

                def _on_result(result: Any, _rule: Rule = rule_ref) -> None:
                    message = _normalize_validator_result(result)
                    if message:
                        done(message)
                    else:
                        step()

                def _on_error(exc: BaseException, _rule: Rule = rule_ref) -> None:
                    fallback = str(exc) if str(exc) else "校验失败"
                    done(_rule_message(_rule, fallback) if isinstance(_rule, Mapping) else fallback)

                _run_awaitable(outcome, _on_result, _on_error, loop)
                return

            error = _normalize_validator_result(outcome)
            if error:
                done(error)
                return
        done(None)

    step()


class FormInstance:
    """表单实例：值读写 / 重置 / 校验 / 提交（``use_form()`` 创建）。"""

    def __init__(self) -> None:
        self._form: Optional["Form"] = None

    @property
    def is_attached(self) -> bool:
        return self._form is not None

    @property
    def values(self) -> Dict[str, Any]:
        return self._form.values if self._form is not None else {}

    def get_field_value(self, name: str) -> Any:
        if self._form is None:
            return None
        return self._form.get_field_value(name)

    def get_fields_value(self, names: Optional[Union[str, Sequence[str]]] = None) -> Dict[str, Any]:
        if self._form is None:
            return {}
        return self._form.get_fields_value(names)

    def set_field_value(self, name: str, value: Any) -> None:
        if self._form is not None:
            self._form.set_field_value(name, value)

    def set_fields_value(self, values: Mapping[str, Any]) -> None:
        if self._form is not None:
            self._form.set_fields_value(values)

    def reset_fields(self, names: Optional[Union[str, Sequence[str]]] = None) -> None:
        if self._form is not None:
            self._form.reset_fields(names)

    def validate_fields(
        self,
        names: Optional[Union[str, Sequence[str]]] = None,
        on_complete: Optional[Callable[[Dict[str, str]], None]] = None,
    ) -> Optional[Dict[str, str]]:
        if self._form is None:
            if on_complete is not None:
                on_complete({})
            return {}
        return self._form.validate_fields(names, on_complete)

    def submit(self) -> None:
        if self._form is not None:
            self._form.submit()

    def _attach(self, form: "Form") -> None:
        if self._form is not None and self._form is not form:
            raise RuntimeError("FormInstance 已绑定到另一个 Form")
        self._form = form

    def _detach(self, form: "Form") -> None:
        if self._form is form:
            self._form = None


def use_form() -> FormInstance:
    """创建一个可传给 ``Form(instance=...)`` 的表单实例。"""
    return FormInstance()


class FormItem(Component):
    """表单项：label + 控件 + 校验反馈。

    用法::

        FormItem(
            name="username",
            label="用户名",
            rules=[{"required": True, "message": "请输入用户名"}],
            child=Input(placeholder="用户名"),
        )
    """

    def __init__(
        self,
        child: Optional[Component] = None,
        name: Optional[str] = None,
        label: Optional[str] = None,
        rules: Optional[Sequence[Rule]] = None,
        help: Optional[str] = None,
        extra: Optional[str] = None,
        validate_status: Optional[Union[ValidateStatus, str]] = None,
        required: Optional[bool] = None,
        dependencies: Optional[Sequence[str]] = None,
        should_update: Optional[Callable[[Dict[str, Any]], bool]] = None,
        layout: Optional[Union[FormLayout, str]] = None,
        label_width: Optional[int] = None,
        value_prop: Optional[str] = None,
        validate_on_change: bool = False,
        **kwargs,
    ):
        """
        Args:
            child: 被托管的控件（Input / Select / DatePicker / Checkbox / Switch 等）
            name: 字段名（收集到 ``Form.values``；None 时纯展示、不参与校验收集）
            label: 标签文本
            rules: 校验规则列表（dict 或 validator 函数）
            help: 自定义帮助/错误文本（优先于规则消息）
            extra: 常驻辅助说明文本
            validate_status: 显式校验状态（success / warning / error / validating）
            required: 是否显示必填星号（None 时由 rules 的 required 推导）
            dependencies: 依赖字段名列表（依赖变化时重新校验本项）
            should_update: 值变化后的刷新谓词；返回 True 时刷新本项反馈
            layout: 布局（None 时继承 Form.form_layout）
            label_width: 水平布局标签宽度（None 时继承 Form.label_width）
            value_prop: 控件值属性名（None 自动识别 value / checked）
            validate_on_change: 用户修改后是否立即校验（默认 False，提交时校验）
        """
        super().__init__(**kwargs)

        # 手写 property 依赖字段（super 后、首次 setter 前初始化）
        self._name: Optional[str] = None
        self._label: Optional[str] = None
        self._rules: List[Rule] = []
        self._help: Optional[str] = None
        self._extra: Optional[str] = None
        self._validate_status: Optional[ValidateStatus] = None
        self._required_override: Optional[bool] = None
        self._dependencies: List[str] = []
        self._should_update: Optional[Callable[[Dict[str, Any]], bool]] = None
        self._layout: Optional[FormLayout] = None
        self._label_width: Optional[int] = None
        self._value_prop = value_prop
        self._validate_on_change = bool(validate_on_change)

        # 内部状态
        self._control = child
        self._form: Optional[Form] = None
        self._registered = False
        self._rule_error: Optional[str] = None
        self._rule_status: Optional[ValidateStatus] = None
        self._touched = False
        self._validated_once = False
        self._pending = 0
        self._initial_value: Any = None
        self._initial_captured = False
        self._original_on_change: Optional[Callable] = None
        self._original_on_change_bound = False
        self._built_signature: Optional[Tuple[Any, ...]] = None

        # label / 反馈文本（重建 root 时复用，保留当前消息与状态）
        self._label_text = Text(text="")
        self._required_mark = Text(text="*", color="error")  # type: ignore[arg-type]
        self._required_mark.visible = False
        self._help_text = Text(text="", size=ComponentSize.SMALL, color="secondary", wrap=True)  # type: ignore[arg-type]
        self._help_text.visible = False
        self._extra_text = Text(text="", size=ComponentSize.SMALL, color="secondary", wrap=True)  # type: ignore[arg-type]
        self._extra_text.visible = False

        self.name = name
        self.label = label
        self.help = help
        self.extra = extra
        self.validate_status = (
            self.convert_enum(validate_status, ValidateStatus) if validate_status is not None else None
        )
        self._required_override = None if required is None else bool(required)
        self.dependencies = list(dependencies) if dependencies else []
        self.should_update = should_update
        self.form_layout = self.convert_enum(layout, FormLayout) if layout is not None else None
        self.label_width = label_width
        self.rules = list(rules) if rules else []

        self._root = self._build_root()
        self.add_child(self._root)

    # ==================== 公开属性 ====================

    @property
    def name(self) -> Optional[str]:
        return self._name

    @name.setter
    def name(self, value: Optional[str]):
        value = str(value) if value is not None else None
        if self._name == value:
            return
        old = self._name
        if self._registered and self._form is not None:
            self._form._rename_item(self, old, value)  # noqa: SLF001 - 同一模块协作
        self._name = value

    @property
    def label(self) -> Optional[str]:
        return self._label

    @label.setter
    def label(self, value: Optional[str]):
        value = str(value) if value is not None else None
        if self._label == value:
            return
        self._label = value
        self._label_text.text = value or ""
        self.request_layout()

    @property
    def rules(self) -> List[Rule]:
        return list(self._rules)

    @rules.setter
    def rules(self, value: Optional[Sequence[Rule]]):
        normalized = list(value) if value is not None else []
        self._rules = normalized
        self._refresh_required_mark()
        self._rule_error = None
        self._rule_status = None
        self._refresh_feedback()
        self._apply_control_status()

    @property
    def help(self) -> Optional[str]:
        return self._help

    @help.setter
    def help(self, value: Optional[str]):
        value = str(value) if value is not None else None
        if self._help == value:
            return
        self._help = value
        self._refresh_feedback()

    @property
    def extra(self) -> Optional[str]:
        return self._extra

    @extra.setter
    def extra(self, value: Optional[str]):
        value = str(value) if value is not None else None
        if self._extra == value:
            return
        self._extra = value
        self._extra_text.text = value or ""
        self._extra_text.visible = bool(value)
        self.request_layout()

    @property
    def validate_status(self) -> Optional[ValidateStatus]:
        return self._validate_status

    @validate_status.setter
    def validate_status(self, value: Optional[Union[ValidateStatus, str]]):
        converted = self.convert_enum(value, ValidateStatus) if value is not None else None
        if self._validate_status == converted:
            return
        self._validate_status = converted
        self._refresh_feedback()
        self._apply_control_status()

    @property
    def required(self) -> bool:
        if self._required_override is not None:
            return self._required_override
        return any(isinstance(rule, Mapping) and bool(rule.get("required")) for rule in self._rules)

    @required.setter
    def required(self, value: Optional[bool]):
        normalized = None if value is None else bool(value)
        if self._required_override == normalized:
            return
        self._required_override = normalized
        self._refresh_required_mark()

    @property
    def dependencies(self) -> List[str]:
        return list(self._dependencies)

    @dependencies.setter
    def dependencies(self, value: Optional[Sequence[str]]):
        self._dependencies = [str(name) for name in value] if value else []

    @property
    def should_update(self) -> Optional[Callable[[Dict[str, Any]], bool]]:
        return self._should_update

    @should_update.setter
    def should_update(self, value: Optional[Callable[[Dict[str, Any]], bool]]):
        if value is not None and not callable(value):
            raise TypeError("should_update 必须是接收 values 字典的谓词函数")
        self._should_update = value

    @property
    def form_layout(self) -> Optional[FormLayout]:
        """布局配置（构造参数 ``layout=``；避免与 ``Component.layout()`` 同名）。"""
        return self._layout

    @form_layout.setter
    def form_layout(self, value: Optional[Union[FormLayout, str]]):
        converted = self.convert_enum(value, FormLayout) if value is not None else None
        if self._layout == converted:
            return
        self._layout = converted
        self._rebuild_root_if_needed()

    @property
    def label_width(self) -> Optional[int]:
        return self._label_width

    @label_width.setter
    def label_width(self, value: Optional[int]):
        normalized = int(value) if value is not None else None
        if self._label_width == normalized:
            return
        self._label_width = normalized
        self._rebuild_root_if_needed()

    @property
    def validate_on_change(self) -> bool:
        return self._validate_on_change

    @validate_on_change.setter
    def validate_on_change(self, value: bool):
        self._validate_on_change = bool(value)

    @property
    def control(self) -> Optional[Component]:
        return self._control

    @property
    def value(self) -> Any:
        """当前控件值（无控件 / 未识别值属性时为 None）。"""
        if self._control is None:
            return None
        prop = self._resolve_value_prop()
        if prop is None:
            return None
        return getattr(self._control, prop, None)

    @value.setter
    def value(self, value: Any):
        self.set_value(value)

    @property
    def error_message(self) -> Optional[str]:
        return self._help if self._help is not None else self._rule_error

    @property
    def is_validating(self) -> bool:
        return self._pending > 0

    # ==================== 值 ====================

    def _resolve_value_prop(self) -> Optional[str]:
        if self._control is None:
            return None
        if self._value_prop is not None:
            return self._value_prop
        if hasattr(self._control, "value"):
            return "value"
        if hasattr(self._control, "checked"):
            return "checked"
        return None

    def set_value(self, value: Any) -> None:
        if self._control is None:
            return
        prop = self._resolve_value_prop()
        if prop is None:
            return
        setattr(self._control, prop, value)

    def reset(self) -> None:
        self.set_value(copy.deepcopy(self._initial_value))
        self._touched = False
        self._validated_once = False
        self._rule_error = None
        self._rule_status = None
        self._refresh_feedback()
        self._apply_control_status()

    # ==================== 校验 ====================

    def validate(self, on_complete: Optional[Callable[[Optional[str]], None]] = None) -> Optional[str]:
        """校验本项。同步返回错误消息（None = 通过）；异步校验时返回 None 并回调。"""
        result: Dict[str, Any] = {"done": False, "message": None}

        def done(message: Optional[str]) -> None:
            result["done"] = True
            result["message"] = message
            if on_complete is not None:
                on_complete(message)

        self._run_validation(done, self._form_event_loop())
        if result["done"]:
            return cast_optional_str(result["message"])
        return None

    def _run_validation(self, done: Callable[[Optional[str]], None], loop: Any) -> None:
        self._validated_once = True
        if not self._rules:
            self._set_rule_error(None)
            done(None)
            return
        self._pending += 1
        self._refresh_feedback()

        def finish(message: Optional[str]) -> None:
            self._pending = max(0, self._pending - 1)
            self._set_rule_error(message)
            done(message)

        _validate_rules(self.value, self._rules, finish, loop)

    def _set_rule_error(self, message: Optional[str]) -> None:
        self._rule_error = message
        self._rule_status = ValidateStatus.ERROR if message else None
        self._refresh_feedback()
        self._apply_control_status()

    def _form_event_loop(self) -> Any:
        window = self.get_root_window()
        return getattr(window, "event_loop", None) if window is not None else None

    def _effective_status(self) -> Optional[ValidateStatus]:
        if self._validate_status is not None:
            return self._validate_status
        return self._rule_status

    def _apply_control_status(self) -> None:
        if self._control is None:
            return
        from ...core.binding import get_attr_setter

        if get_attr_setter(type(self._control), "status") is None:
            return
        status = self._effective_status()
        try:
            self._control.status = status  # type: ignore[attr-defined]
        except (AttributeError, TypeError, ValueError):
            logger.debug("[FormItem] 控件 status 赋值失败，忽略", exc_info=True)

    # ==================== 反馈展示 ====================

    def _refresh_required_mark(self) -> None:
        show = self.required and self._label is not None
        self._required_mark.visible = show
        self.request_layout()

    def _refresh_feedback(self) -> None:
        status = self._effective_status()
        message = self._help if self._help is not None else self._rule_error
        self._help_text.text = message or ""
        if message:
            if status == ValidateStatus.ERROR:
                color = "error"
            elif status == ValidateStatus.WARNING:
                color = "warning"
            elif status == ValidateStatus.SUCCESS:
                color = "success"
            else:
                color = "secondary"
            self._help_text.color = color
        self._help_text.visible = bool(message)
        self.request_layout()

    # ==================== 布局结构 ====================

    def _current_layout(self) -> FormLayout:
        if self._layout is not None:
            return self._layout
        if self._form is not None:
            return self._form.form_layout
        return FormLayout.VERTICAL

    def _current_label_width(self) -> int:
        if self._label_width is not None:
            return self._label_width
        if self._form is not None:
            return self._form.label_width
        return 96

    def _structure_signature(self) -> Tuple[Any, ...]:
        return (self._current_layout(), self._current_label_width())

    def _build_root(self) -> Component:
        signature = self._structure_signature()
        self._built_signature = signature
        layout, label_width = signature

        self._label_text.text = self._label or ""
        self._required_mark.visible = self.required and self._label is not None
        label_row = Row(
            children=[self._required_mark, self._label_text],
            spacing=theme_manager.current_theme.spacing_xxs,
            main_axis_size=MainAxisSize.MIN,
            cross_axis_align=CrossAxisAlignment.CENTER,
        )
        label_row.visible = self._label is not None

        self._body = Column(
            children=[child for child in (self._control, self._help_text, self._extra_text) if child is not None],
            spacing=theme_manager.current_theme.spacing_xxs,
            cross_axis_align=CrossAxisAlignment.STRETCH,
            main_axis_size=MainAxisSize.MIN,
        )

        if layout == FormLayout.VERTICAL:
            return Column(
                children=[label_row, self._body],
                spacing=theme_manager.current_theme.spacing_xs,
                cross_axis_align=CrossAxisAlignment.STRETCH,
                main_axis_size=MainAxisSize.MIN,
            )

        if layout == FormLayout.INLINE:
            return Row(
                children=[label_row, self._body],
                spacing=theme_manager.current_theme.spacing_sm,
                cross_axis_align=CrossAxisAlignment.START,
                main_axis_size=MainAxisSize.MIN,
            )

        label_box = Container(
            child=label_row,
            width=label_width,
            alignment=ContainerAlignment.TOP_RIGHT,
        )
        return Row(
            children=[label_box, Expanded(child=self._body)],
            spacing=theme_manager.current_theme.spacing_sm,
            cross_axis_align=CrossAxisAlignment.START,
            main_axis_size=MainAxisSize.MAX,
        )

    def _rebuild_root_if_needed(self) -> None:
        if not hasattr(self, "_root"):
            # 构造期：属性 setter 先于首次 build_root 执行，结构在 __init__ 末尾统一构建
            self._built_signature = None
            return
        if self._structure_signature() == self._built_signature:
            self.request_layout()
            return
        old_root = self._root
        for piece in (self._control, self._help_text, self._extra_text, self._label_text, self._required_mark):
            if piece is not None and piece.parent is not None:
                piece.parent.detach_child(piece)
        self._root = self._build_root()
        self.replace_child(old_root, self._root)
        self.request_layout()

    def get_preferred_size(self) -> Tuple[float, float]:
        return self._root.get_preferred_size()

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        width, height = self._root.layout(constraints)
        self._root.set_bounds_internal(0, 0, width, height)
        self.width, self.height = constraints.constrain(width, height)
        return (self.width, self.height)

    def render(self, context) -> None:
        self._root.paint(context)

    # ==================== 生命周期 ====================

    def on_mount(self) -> None:
        super().on_mount()
        form = self._find_form()
        if form is not None:
            form._register_item(self)  # noqa: SLF001 - 同一模块协作
        self._bind_control_change()
        self._apply_control_status()

    def on_unmount(self) -> None:
        self._unbind_control_change()
        if self._form is not None:
            self._form._unregister_item(self)  # noqa: SLF001
        super().on_unmount()

    def _find_form(self) -> Optional["Form"]:
        node = self.parent
        while node is not None:
            if isinstance(node, Form):
                return node
            node = node.parent
        return None

    def _bind_control_change(self) -> None:
        if self._control is None or self._original_on_change_bound:
            return
        original = getattr(self._control, "on_change", None)
        if not hasattr(type(self._control), "on_change"):
            return
        self._original_on_change = original
        self._control.on_change = self._handle_control_change  # type: ignore[attr-defined]
        self._original_on_change_bound = True

    def _unbind_control_change(self) -> None:
        if self._control is None or not self._original_on_change_bound:
            return
        if getattr(self._control, "on_change", None) is self._handle_control_change:
            self._control.on_change = self._original_on_change  # type: ignore[attr-defined]
        self._original_on_change = None
        self._original_on_change_bound = False

    def _handle_control_change(self, *args: Any) -> None:
        if self._original_on_change is not None:
            self._original_on_change(*args)
        self._touched = True
        if self._form is not None:
            if self._validate_on_change or self._validated_once:
                self._run_validation(lambda _message: None, self._form_event_loop())
            else:
                self._set_rule_error(None)  # 用户修改后清除旧错误，提交时再校验
            self._form._on_field_value_changed(self)  # noqa: SLF001

    def _on_form_defaults_changed(self) -> None:
        self._rebuild_root_if_needed()

    def _refresh_from_values(self) -> None:
        self._refresh_feedback()
        self._apply_control_status()
        self.request_layout()


class Form(Column):
    """表单容器：值收集 / 校验 / 联动（对齐 Ant Design Form）。

    用法::

        form = Form(
            layout="horizontal",
            initial_values={"username": "admin"},
            on_values_change=lambda changed, values: ...,
            on_finish=lambda values: ...,
            children=[
                FormItem(name="username", label="用户名", rules=[{"required": True}],
                         child=Input()),
            ],
        )
    """

    def __init__(
        self,
        children: Optional[List[Component]] = None,
        initial_values: Optional[Mapping[str, Any]] = None,
        layout: Union[FormLayout, str] = FormLayout.VERTICAL,
        label_width: int = 96,
        required_mark: bool = True,
        on_values_change: Optional[Callable[[Dict[str, Any], Dict[str, Any]], None]] = None,
        on_finish: Optional[Callable[[Dict[str, Any]], None]] = None,
        on_finish_failed: Optional[Callable[[Dict[str, str]], None]] = None,
        instance: Optional[FormInstance] = None,
        spacing: Optional[int] = None,
        padding: int = 0,
        key=None,
    ):
        """
        Args:
            children: FormItem 列表
            initial_values: 字段初始值（首次注册时写入对应控件）
            layout: 表单布局（vertical / horizontal / inline）
            label_width: horizontal 布局的标签宽度
            required_mark: 是否显示必填星号
            on_values_change: 用户修改字段后的回调，参数为 (changed, all_values)
            on_finish: ``submit()`` 校验通过后的回调，参数为 values
            on_finish_failed: ``submit()`` 校验失败后的回调，参数为 {name: message}
            instance: use_form() 创建的表单实例（None 时自动创建）
            spacing: 表单项间距（None 使用主题 spacing_lg）
            padding: 内边距
            key: 组件标识
        """
        super().__init__(
            children=None,
            main_axis_align=MainAxisAlignment.START,
            cross_axis_align=CrossAxisAlignment.STRETCH,
            main_axis_size=MainAxisSize.MAX,
            spacing=spacing if spacing is not None else theme_manager.current_theme.spacing_lg,
            padding=padding,
            key=key,
        )

        self._items: List[FormItem] = []
        self._fields: Dict[str, FormItem] = {}
        self._initial_values: Dict[str, Any] = dict(initial_values) if initial_values else {}
        self._layout = self.convert_enum(layout, FormLayout)
        self._label_width = int(label_width)
        self._required_mark = bool(required_mark)
        self._on_values_change = on_values_change
        self._on_finish = on_finish
        self._on_finish_failed = on_finish_failed

        self._instance = instance if instance is not None else FormInstance()
        self._instance._attach(self)  # noqa: SLF001 - 同一模块协作

        if children:
            for child in children:
                self.add_child(child)

    # ==================== 配置 ====================

    @property
    def instance(self) -> FormInstance:
        return self._instance

    @property
    def form_layout(self) -> FormLayout:
        """表单布局（构造参数 ``layout=``；避免与 ``Component.layout()`` 同名）。"""
        return self._layout

    @form_layout.setter
    def form_layout(self, value: Union[FormLayout, str]):
        converted = self.convert_enum(value, FormLayout)
        if self._layout == converted:
            return
        self._layout = converted
        for item in self._items:
            item._on_form_defaults_changed()  # noqa: SLF001
        self.request_layout()

    @property
    def label_width(self) -> int:
        return self._label_width

    @label_width.setter
    def label_width(self, value: int):
        normalized = int(value)
        if self._label_width == normalized:
            return
        self._label_width = normalized
        for item in self._items:
            item._on_form_defaults_changed()  # noqa: SLF001
        self.request_layout()

    @property
    def required_mark(self) -> bool:
        return self._required_mark

    @required_mark.setter
    def required_mark(self, value: bool):
        self._required_mark = bool(value)

    @property
    def on_values_change(self) -> Optional[Callable[[Dict[str, Any], Dict[str, Any]], None]]:
        return self._on_values_change

    @on_values_change.setter
    def on_values_change(self, value: Optional[Callable[[Dict[str, Any], Dict[str, Any]], None]]):
        self._on_values_change = value

    @property
    def on_finish(self) -> Optional[Callable[[Dict[str, Any]], None]]:
        return self._on_finish

    @on_finish.setter
    def on_finish(self, value: Optional[Callable[[Dict[str, Any]], None]]):
        self._on_finish = value

    @property
    def on_finish_failed(self) -> Optional[Callable[[Dict[str, str]], None]]:
        return self._on_finish_failed

    @on_finish_failed.setter
    def on_finish_failed(self, value: Optional[Callable[[Dict[str, str]], None]]):
        self._on_finish_failed = value

    # ==================== 注册 ====================

    def _register_item(self, item: FormItem) -> None:
        if item._registered:  # noqa: SLF001
            return
        item._form = self  # noqa: SLF001
        item._registered = True  # noqa: SLF001
        self._items.append(item)
        if item.name is not None:
            if item.name in self._fields and self._fields[item.name] is not item:
                raise ValueError(f"Form 字段名重复: {item.name!r}")
            self._fields[item.name] = item
            if item.name in self._initial_values and not item._initial_captured:  # noqa: SLF001
                item.set_value(copy.deepcopy(self._initial_values[item.name]))
        if not item._initial_captured:  # noqa: SLF001
            item._initial_value = copy.deepcopy(item.value)  # noqa: SLF001
            item._initial_captured = True  # noqa: SLF001
        item._on_form_defaults_changed()  # noqa: SLF001

    def _unregister_item(self, item: FormItem) -> None:
        if not item._registered:  # noqa: SLF001
            return
        item._registered = False  # noqa: SLF001
        item._form = None  # noqa: SLF001
        if item in self._items:
            self._items.remove(item)
        if item.name is not None and self._fields.get(item.name) is item:
            del self._fields[item.name]

    def _rename_item(self, item: FormItem, old: Optional[str], new: Optional[str]) -> None:
        if old is not None and self._fields.get(old) is item:
            del self._fields[old]
        if new is not None:
            if new in self._fields and self._fields[new] is not item:
                raise ValueError(f"Form 字段名重复: {new!r}")
            self._fields[new] = item

    # ==================== 值 ====================

    @property
    def values(self) -> Dict[str, Any]:
        return {name: item.value for name, item in self._fields.items()}

    def get_field_value(self, name: str) -> Any:
        item = self._fields.get(name)
        if item is None:
            return None
        return item.value

    def get_fields_value(self, names: Optional[Union[str, Sequence[str]]] = None) -> Dict[str, Any]:
        if names is None:
            return self.values
        if isinstance(names, str):
            names = [names]
        return {name: self._fields[name].value for name in names if name in self._fields}

    def set_field_value(self, name: str, value: Any) -> None:
        item = self._fields.get(name)
        if item is None:
            raise KeyError(f"Form 不存在字段 {name!r}")
        item.set_value(value)

    def set_fields_value(self, values: Mapping[str, Any]) -> None:
        for name, value in values.items():
            self.set_field_value(name, value)

    def reset_fields(self, names: Optional[Union[str, Sequence[str]]] = None) -> None:
        if names is None:
            targets = list(self._fields.values())
        else:
            if isinstance(names, str):
                names = [names]
            targets = [self._fields[name] for name in names if name in self._fields]
        for item in targets:
            item.reset()

    # ==================== 校验 ====================

    def validate_fields(
        self,
        names: Optional[Union[str, Sequence[str]]] = None,
        on_complete: Optional[Callable[[Dict[str, str]], None]] = None,
    ) -> Optional[Dict[str, str]]:
        """校验字段；同步完成时返回 {name: message}（空字典 = 通过）。

        存在异步 validator 时返回 None，结果在全部完成后通过 ``on_complete``
        回调（``Form.submit()`` 走同一管线）。
        """
        if names is None:
            targets = [item for item in self._fields.values() if item.name is not None]
        else:
            if isinstance(names, str):
                names = [names]
            targets = [self._fields[name] for name in names if name in self._fields]

        state: Dict[str, Any] = {"pending": 0, "errors": {}, "finalized": False}

        def finalize() -> None:
            if state["finalized"]:
                return
            state["finalized"] = True
            if on_complete is not None:
                on_complete(dict(state["errors"]))

        if not targets:
            finalize()
            return {}

        loop = self._form_event_loop()
        for item in targets:
            state["pending"] += 1

            def done(message: Optional[str], _item: FormItem = item) -> None:
                state["pending"] -= 1
                if message:
                    state["errors"][_item.name] = message
                if state["pending"] == 0:
                    finalize()

            item._run_validation(done, loop)  # noqa: SLF001

        if state["finalized"]:
            return dict(state["errors"])
        return None

    def _form_event_loop(self) -> Any:
        window = self.get_root_window()
        return getattr(window, "event_loop", None) if window is not None else None

    def submit(self) -> None:
        """校验全部字段；通过则 ``on_finish(values)``，否则 ``on_finish_failed(errors)``。"""

        def done(errors: Dict[str, str]) -> None:
            if errors:
                if self._on_finish_failed is not None:
                    self._on_finish_failed(errors)
            elif self._on_finish is not None:
                self._on_finish(self.values)

        self.validate_fields(on_complete=done)

    # ==================== 联动 ====================

    def on_mount(self) -> None:
        super().on_mount()
        self._instance._attach(self)  # noqa: SLF001 - 重新挂载时恢复实例绑定

    def _on_field_value_changed(self, item: FormItem) -> None:
        changed = {item.name: item.value} if item.name is not None else {}
        if changed and self._on_values_change is not None:
            try:
                self._on_values_change(changed, self.values)
            except Exception:
                logger.exception("[Form] on_values_change 回调异常")

        for other in list(self._items):
            if other is item:
                continue
            try:
                if item.name is not None and item.name in other.dependencies:
                    if other._validated_once or other._validate_on_change:  # noqa: SLF001
                        other._run_validation(lambda _message: None, self._form_event_loop())  # noqa: SLF001
                    else:
                        other._refresh_from_values()  # noqa: SLF001
                elif other.should_update is not None:
                    if other.should_update(self.values):
                        other._refresh_from_values()  # noqa: SLF001
            except Exception:
                logger.exception("[Form] 字段联动刷新异常（%s）", type(other).__name__)

    def unmount(self) -> None:
        super().unmount()
        self._instance._detach(self)  # noqa: SLF001
