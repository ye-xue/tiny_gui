"""Message / Notification / Dialog 共享的类型 → 图标映射。"""

from typing import Callable, Dict, Optional

from ..display.icon import Icon
from ..display.icons import CheckCircle, CloseCircle, ExclamationCircle, InfoCircle, QuestionCircle
from ..enums import ComponentType

_TYPE_ICONS: Dict[ComponentType, Callable[..., Icon]] = {
    ComponentType.SUCCESS: CheckCircle,
    ComponentType.WARNING: ExclamationCircle,
    ComponentType.ERROR: CloseCircle,
    ComponentType.INFO: InfoCircle,
    ComponentType.CONFIRM: QuestionCircle,
}


def icon_for_type(
    component_type: ComponentType,
    *,
    default: Optional[Callable[..., Icon]] = InfoCircle,
) -> Optional[Callable[..., Icon]]:
    """类型 → 图标工厂；未识别类型返回 ``default``（默认 InfoCircle）。"""
    return _TYPE_ICONS.get(component_type, default)
