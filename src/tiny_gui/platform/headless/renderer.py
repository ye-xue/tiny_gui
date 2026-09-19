"""HeadlessRenderer

``IRenderer`` 的纯 Python 桩实现。配合 ``HeadlessGraphicsContext`` 工作，
不依赖任何平台图形 API。

设计要点：
- ``begin_paint`` 返回一个共享的 ``HeadlessGraphicsContext`` 实例，跨帧复用——
  这与 Windows D2D 渲染器在窗口生命周期内复用渲染目标的行为一致。
- ``create_measure_context`` 返回**新的** context，避免测量操作污染绘制记录。
- ``invalidate`` 记录请求，便于测试断言重绘请求触发。
- ``get_client_rect`` 返回配置的逻辑像素矩形，与 ``HeadlessWindow`` 的尺寸保持一致。
"""

from typing import Optional, Tuple

from ...core.graphics import Rect
from ..rendering import IGraphicsContext, IRenderer
from .context import HeadlessGraphicsContext


def _parse_image_size(image_data) -> Tuple[float, float]:
    """从图像文件头解析自然尺寸（PNG / JPEG / BMP / GIF）。

    纯 Python 实现，跨平台确定性，不依赖系统解码器。
    无法识别时返回 ``(0.0, 0.0)``。
    """
    if isinstance(image_data, str):
        try:
            with open(image_data, "rb") as f:
                data = f.read(65536)
        except OSError:
            return (0.0, 0.0)
    elif isinstance(image_data, bytes) and image_data:
        data = image_data
    else:
        return (0.0, 0.0)

    # PNG：签名 + IHDR 宽高（大端）
    if len(data) >= 24 and data.startswith(b"\x89PNG\r\n\x1a\n") and data[12:16] == b"IHDR":
        width = int.from_bytes(data[16:20], "big")
        height = int.from_bytes(data[20:24], "big")
        return (float(width), float(height))

    # BMP：BITMAPINFOHEADER 宽高（小端，高可为负表示 top-down）
    if len(data) >= 26 and data.startswith(b"BM"):
        width = int.from_bytes(data[18:22], "little", signed=True)
        height = abs(int.from_bytes(data[22:26], "little", signed=True))
        return (float(width), float(height))

    # GIF：逻辑屏幕宽高（小端）
    if len(data) >= 10 and data[:6] in (b"GIF87a", b"GIF89a"):
        width = int.from_bytes(data[6:8], "little")
        height = int.from_bytes(data[8:10], "little")
        return (float(width), float(height))

    # JPEG：扫描 SOF 标记（含所有常见 SOF0~SOF15，排除 DHT/JPG 等）
    if len(data) >= 4 and data.startswith(b"\xff\xd8"):
        index = 2
        length = len(data)
        sof_markers = {0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF}
        while index + 9 < length:
            if data[index] != 0xFF:
                index += 1
                continue
            marker = data[index + 1]
            if marker in (0xD8, 0x01) or 0xD0 <= marker <= 0xD7:
                index += 2
                continue
            segment_length = int.from_bytes(data[index + 2 : index + 4], "big")
            if marker in sof_markers:
                height = int.from_bytes(data[index + 5 : index + 7], "big")
                width = int.from_bytes(data[index + 7 : index + 9], "big")
                return (float(width), float(height))
            if segment_length <= 0:
                break
            index += 2 + segment_length

    return (0.0, 0.0)


class HeadlessRenderer(IRenderer):
    """``IRenderer`` 的桩实现。

    用法::

        renderer = HeadlessRenderer(width=400, height=300)
        ctx = renderer.begin_paint(hwnd)
        # ... 组件调用 ctx.draw_* ...
        renderer.end_paint(hwnd, ctx)

        # 断言渲染输出
        assert ctx.method_count("draw_text") == 1
    """

    def __init__(
        self,
        width: float = 800,
        height: float = 600,
        dpi_scale: float = 1.0,
        refresh_rate: int = 60,
    ):
        self._width = width
        self._height = height
        self._dpi_scale = dpi_scale
        self._refresh_rate = refresh_rate
        # 共享绘制 context（begin_paint 复用）
        self._paint_context = HeadlessGraphicsContext()
        # 内部测量 context（measure_text 委托）
        self._measure_context = HeadlessGraphicsContext()
        # 调用记录
        self.invalidate_calls = []
        self.scale_factor_calls = []
        self._cleaned_up = False
        self._shutdown = False

    @property
    def paint_context(self) -> HeadlessGraphicsContext:
        """暴露共享绘制 context，便于测试在 end_paint 后直接访问。"""
        return self._paint_context

    # ==================== IRenderer 抽象方法实现 ====================

    def begin_paint(self, window_handle) -> HeadlessGraphicsContext:
        """开始绘制，返回共享绘制 context。

        注意：不清空 ``calls``，由调用方在适当的时候调用 ``context.reset()``。
        这与 D2D 渲染器一致——同一渲染目标跨帧复用，避免每帧分配。
        """
        return self._paint_context

    def end_paint(self, window_handle, context: IGraphicsContext):
        """结束绘制（no-op）。"""
        # 桩实现：不需要将内存 DC 复制到屏幕
        pass

    def invalidate(self, window_handle, rect: Optional[Rect] = None):
        """记录重绘请求。"""
        self.invalidate_calls.append({"hwnd": window_handle, "rect": rect})

    def get_client_rect(self, window_handle) -> Rect:
        """返回配置的客户区矩形（逻辑像素）。"""
        return Rect(0, 0, self._width, self._height)

    def cleanup(self, window_handle):
        """清理指定窗口资源（no-op，仅标记）。"""
        self._cleaned_up = True

    def shutdown(self):
        """关闭渲染器（no-op，仅标记）。"""
        self._shutdown = True

    def get_performance_stats(self) -> dict:
        """返回默认性能统计。"""
        return {
            "fps": float(self._refresh_rate),
            "frame_time_ms": 0.0,
            "draw_calls": len(self._paint_context.calls),
        }

    def set_window_scale_factor(self, window_handle, scale: float):
        """记录窗口缩放因子变化。"""
        self.scale_factor_calls.append({"hwnd": window_handle, "scale": scale})

    def measure_text(self, text: str, font) -> tuple:
        """测量文本尺寸（委托给内部测量 context）。"""
        return self._measure_context.measure_text(text, font)

    def measure_image(self, image_data) -> tuple:
        """解析图像头部获得自然尺寸（确定性，不依赖系统解码器）。

        支持 PNG / JPEG / BMP / GIF 文件头解析，其余格式返回 (0.0, 0.0)。
        """
        return _parse_image_size(image_data)

    def create_measure_context(self, window_handle) -> HeadlessGraphicsContext:
        """创建测量专用 context（独立记录，避免污染绘制）。"""
        return HeadlessGraphicsContext()

    def release_measure_context(self, window_handle, context: IGraphicsContext):
        """释放测量 context。"""
        if hasattr(context, "dispose"):
            context.dispose()

    # ==================== 配置访问 ====================

    @property
    def width(self) -> float:
        return self._width

    @property
    def height(self) -> float:
        return self._height

    @property
    def dpi_scale(self) -> float:
        return self._dpi_scale

    @property
    def refresh_rate(self) -> int:
        return self._refresh_rate

    def resize(self, width: float, height: float):
        """更新渲染目标尺寸（供 HeadlessRunner.resize 调用）。"""
        self._width = width
        self._height = height
