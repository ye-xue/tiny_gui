"""测试枚举定义"""

from tiny_gui.ui.enums import (
    ComponentType,
    ComponentSize,
    DividerDirection,
    MessageType,
    MessagePosition,
    InputType,
    MainAxisAlignment,
    CrossAxisAlignment,
    MainAxisSize,
    StackFit,
    StackAlignment,
    WrapAlignment,
    FlexFit,
    ContainerAlignment,
    ScrollDirection,
    ScrollPhysics,
    DialogType,
    CheckState,
    SliderStyle,
    DrawerDirection,
    StepsDirection,
    ImageFit,
    TooltipPosition,
    PopoverPosition,
    MenuMode,
    TriggerMode,
    TableColumnAlign,
    NotificationPosition,
    SortOrder,
    ScrollbarMode,
)


def test_component_type_values():
    assert ComponentType.DEFAULT.value == "default"
    assert ComponentType.PRIMARY.value == "primary"
    assert ComponentType.SUCCESS.value == "success"
    assert ComponentType.WARNING.value == "warning"
    assert ComponentType.DANGER.value == "danger"
    assert ComponentType.INFO.value == "info"


def test_component_size_values():
    assert ComponentSize.SMALL.value == "small"
    assert ComponentSize.DEFAULT.value == "default"
    assert ComponentSize.LARGE.value == "large"


def test_divider_direction_values():
    assert DividerDirection.HORIZONTAL.value == "horizontal"
    assert DividerDirection.VERTICAL.value == "vertical"


def test_message_type_values():
    assert MessageType.SUCCESS.value == "success"
    assert MessageType.WARNING.value == "warning"
    assert MessageType.ERROR.value == "error"
    assert MessageType.INFO.value == "info"


def test_message_position_values():
    assert MessagePosition.TOP.value == "top"
    assert MessagePosition.BOTTOM.value == "bottom"


def test_input_type_values():
    assert InputType.TEXT.value == "text"
    assert InputType.PASSWORD.value == "password"
    assert InputType.TEXTAREA.value == "textarea"


def test_main_axis_alignment_values():
    assert MainAxisAlignment.START.value == "start"
    assert MainAxisAlignment.CENTER.value == "center"
    assert MainAxisAlignment.END.value == "end"
    assert MainAxisAlignment.SPACE_BETWEEN.value == "space_between"
    assert MainAxisAlignment.SPACE_AROUND.value == "space_around"
    assert MainAxisAlignment.SPACE_EVENLY.value == "space_evenly"


def test_cross_axis_alignment_values():
    assert CrossAxisAlignment.START.value == "start"
    assert CrossAxisAlignment.CENTER.value == "center"
    assert CrossAxisAlignment.END.value == "end"
    assert CrossAxisAlignment.STRETCH.value == "stretch"


def test_main_axis_size_values():
    assert MainAxisSize.MIN.value == "min"
    assert MainAxisSize.MAX.value == "max"


def test_stack_fit_values():
    assert StackFit.LOOSE.value == "loose"
    assert StackFit.EXPAND.value == "expand"


def test_scroll_direction_values():
    assert ScrollDirection.VERTICAL.value == "vertical"
    assert ScrollDirection.HORIZONTAL.value == "horizontal"


def test_scroll_physics_values():
    assert ScrollPhysics.CLAMPING.value == "clamping"


def test_dialog_type_values():
    assert DialogType.INFO.value == "info"
    assert DialogType.SUCCESS.value == "success"
    assert DialogType.WARNING.value == "warning"
    assert DialogType.ERROR.value == "error"
    assert DialogType.CONFIRM.value == "confirm"


def test_check_state_values():
    assert CheckState.UNCHECKED.value == "unchecked"
    assert CheckState.CHECKED.value == "checked"
    assert CheckState.INDETERMINATE.value == "indeterminate"


def test_drawer_direction_values():
    assert DrawerDirection.LEFT.value == "left"
    assert DrawerDirection.RIGHT.value == "right"
    assert DrawerDirection.TOP.value == "top"
    assert DrawerDirection.BOTTOM.value == "bottom"


def test_tooltip_position_values():
    assert TooltipPosition.TOP.value == "top"
    assert TooltipPosition.BOTTOM.value == "bottom"
    assert TooltipPosition.LEFT.value == "left"
    assert TooltipPosition.RIGHT.value == "right"


def test_notification_position_values():
    assert NotificationPosition.TOP_LEFT.value == "top_left"
    assert NotificationPosition.TOP_RIGHT.value == "top_right"
    assert NotificationPosition.BOTTOM_LEFT.value == "bottom_left"
    assert NotificationPosition.BOTTOM_RIGHT.value == "bottom_right"


def test_menu_mode_values():
    assert MenuMode.VERTICAL.value == "vertical"
    assert MenuMode.HORIZONTAL.value == "horizontal"


def test_trigger_mode_values():
    assert TriggerMode.HOVER.value == "hover"
    assert TriggerMode.CLICK.value == "click"


def test_table_column_align_values():
    assert TableColumnAlign.LEFT.value == "left"
    assert TableColumnAlign.CENTER.value == "center"
    assert TableColumnAlign.RIGHT.value == "right"


def test_sort_order_values():
    assert SortOrder.ASC.value == "asc"
    assert SortOrder.DESC.value == "desc"


def test_steps_direction_values():
    assert StepsDirection.HORIZONTAL.value == "horizontal"
    assert StepsDirection.VERTICAL.value == "vertical"


def test_image_fit_values():
    assert ImageFit.FILL.value == "fill"
    assert ImageFit.CONTAIN.value == "contain"
    assert ImageFit.COVER.value == "cover"
    assert ImageFit.NONE.value == "none"


def test_scrollbar_mode_values():
    assert ScrollbarMode.ALWAYS.value == "always"
    assert ScrollbarMode.AUTO.value == "auto"
    assert ScrollbarMode.HOVER.value == "hover"
    assert ScrollbarMode.THUMB_ONLY.value == "thumb_only"
    assert ScrollbarMode.NEVER.value == "never"


def test_slider_style_values():
    assert SliderStyle.DEFAULT.value == "default"
    assert SliderStyle.BAR.value == "bar"


def test_popover_position_values():
    assert PopoverPosition.TOP.value == "top"
    assert PopoverPosition.BOTTOM.value == "bottom"
    assert PopoverPosition.LEFT.value == "left"
    assert PopoverPosition.RIGHT.value == "right"
