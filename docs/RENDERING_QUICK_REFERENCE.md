# 渲染系统能力速查

> **最后校验：** 2026-10-25（tiny_gui 0.7.0） | **后端：** Windows DirectComposition（分层，默认）/ Direct2D（单层回退） + Headless（测试/CI）
> 本文反映代码实际能力，接口权威定义见 [`platform/rendering.py`](../src/tiny_gui/platform/rendering.py)。

## 目录

- [后端与抽象](#后端与抽象)
- [接口能力矩阵](#接口能力矩阵)
- [已知限制](#已知限制)
- [常用示例](#常用示例)
- [相关文档](#相关文档)

---

## 后端与抽象

| 项 | 说明 |
|:---|:---|
| `IRenderer` | 渲染器（生命周期 / 文本与图像测量 / DPI 缩放 / 性能统计） |
| `IGraphicsContext` | 绘制上下文（图形 / 文本 / 图像 / 渐变 / 变换 / 裁剪 / 效果 / 位图缓存） |
| `Path` | 路径构建接口（ABC；仅接受本后端 `create_path()` 产出的实例，异构 Path 抛 `TypeError`） |

- **Windows / DirectComposition（默认）**：`DCompRenderer` 分层合成，按脏层局部重绘；
  `TINY_GUI_RENDERER=dcomp` 可强制，不可用时显式报错。
- **Windows / Direct2D（回退）**：`D2DRenderer` DC Render Target 单层整窗重绘，Win7 兼容；
  `TINY_GUI_RENDERER=d2d` 可强制（排查合成问题）。auto 模式在 DComp 不可用时自动回退。
- **Headless**：`TINY_GUI_BACKEND=headless` 显式启用（测试/CI 用）。所有绘制调用被记录（可断言），
  文本测量为确定性公式（不依赖系统字体），图像仅解析文件头尺寸；不产生像素输出。
  搭配 `HeadlessRunner` 驱动帧与事件。`HeadlessLayeredRenderer` 是分层协议的测试模拟器
  （`supports_layers=True`），仅用于一致性矩阵，不是生产后端。
- **一致性矩阵**：`tests/platform/conformance/` 将同一组接口契约断言参数化跑
  `headless` / `headless_layered` / `d2d`（D2D 仅在 win32 且 `DIRECT2D_AVAILABLE` 时参与）。
- **后端选择与扩展流程**：见 [README 平台支持现状](../README.md#-平台支持现状)。

---

## 接口能力矩阵

### 基础图形

| 方法 | 能力 | D2D | Headless | 典型消费组件 |
|:---|:---|:---:|:---:|:---|
| `clear(color)` | 清空背景 | ✅ | 记录 | Window |
| `draw_rectangle(rect, fill, border, width, radius, dash)` | 直角/圆角矩形、填充、边框、虚线 | ✅ | 记录 | Button、Card、Input、Tag、Timeline… |
| `draw_ellipse(rect, fill, border)` | 椭圆/圆 | ✅ | 记录 | Badge、Avatar、Steps、Chart |
| `draw_arc(rect, start, sweep, color, width)` | 弧线（角度制） | ✅ | 记录 | Spinner、Progress |
| `draw_line(x1, y1, x2, y2, color, width)` | 直线 | ✅ | 记录 | Divider、Checkbox、Tabs、Chart |
| `draw_polygon(points, fill, border, width)` | 多边形 | ✅ | 记录 | Input 密码眼睛图标等 |
| `draw_bezier(start, c1, c2, end, color, width)` | 三次贝塞尔 | ✅ | 记录 | 自定义图形 |

### 文本

| 方法 / 能力 | 说明 | D2D | Headless |
|:---|:---|:---:|:---:|
| `draw_text(text, rect, font, color)` | 文本绘制；组件负责精确位置，渲染器只画到给定 rect | ✅ | 记录 |
| `measure_text(text, font)` | 返回 `(float, float)`（逻辑像素） | ✅ | ✅ 确定性公式 |
| `measure_text_cumulative(text, font)` | 每个字符位置的累积宽度列表 | ✅ | ✅ |
| 字体回退链 | `Font(fallback_families=(...))`，按字形可用性分段渲染/测量 | ✅ | —（不涉及字形） |
| UTF-16 / Emoji | `len()` 由渲染层按 UTF-16 代码单元换算（含 emoji 序列） | ✅ | — |
| `Font.underline` / `Font.strikeout` | 装饰线随 layout 生效，参与 layout 缓存 key | ✅ | 记录 `Font` 字段 |
| `Font.weight` / `Font.italic` | 字重 / 斜体 | ✅ | 记录 |

### 图像

| 方法 / 能力 | 说明 | D2D | Headless |
|:---|:---|:---:|:---:|
| `draw_image(image_data, rect, opacity)` | `image_data` 支持文件路径 `str` 或字节流 `bytes` | ✅ | 记录 |
| 解码格式 | **PNG / JPEG / BMP / GIF（首帧）/ TIFF**（Windows 7+ 系统组件 WIC，无第三方依赖） | ✅ | 仅记录 |
| 像素格式 | 统一解码为预乘 BGRA，匹配 `D2D1_ALPHA_MODE_PREMULTIPLIED` | ✅ | — |
| 图像缓存 | 路径按 `(abspath, mtime, size)`、bytes 按内容指纹（blake2b，身份记忆防重复哈希） | ✅ | — |
| 位图缓存失效 | RT 重建 / DPI 变化 / `cleanup` / `shutdown` 时统一释放 | ✅ | — |
| `IRenderer.measure_image(image_data)` | 图像自然尺寸（布局阶段安全调用，仅读头/尺寸，结果缓存） | ✅ WIC | ✅ 纯 Python 头解析 |
| `Image` 组件自然尺寸 | 无显式尺寸时使用自然尺寸（约束内 clamp）；显式 `width`/`height` 优先且保持宽高比 | ✅ | ✅ |

### 渐变

| 方法 | 能力 | D2D | Headless |
|:---|:---|:---:|:---:|
| `draw_gradient_rect(rect, start_color, end_color, horizontal, radius)` | 双色线性渐变 + 圆角 | ✅ | 记录 |
| `draw_gradient_rect(..., colors=[...], angle=45)` | 多色等距 stop / 任意角度 | ✅ | 记录 |
| `draw_radial_gradient(rect, center, outer, cx_ratio, cy_ratio)` | 径向渐变（支持偏心） | ✅ | 记录 |

### 状态与变换

| 方法 | 说明 | D2D | Headless |
|:---|:---|:---:|:---:|
| `save()` / `restore()` | 绘制状态（含变换、透明度）栈 | ✅ | 记录 + 栈深度断言 |
| `rotate(angle, cx, cy)` | 旋转（度，y 向下顺时针） | ✅ | 记录 |
| `translate(dx, dy)` / `scale(sx, sy)` | 平移 / 缩放 | ✅ | 记录 |
| `set_transform(a, b, c, d, e, f)` | 直接设置 2D 仿射矩阵（SVG/D2D 3x2） | ✅ | 记录 |
| `set_opacity(opacity)` | 全局透明度（应配合 save/restore） | ✅ | 记录 |

### 裁剪

| 方法 | 说明 | D2D | Headless |
|:---|:---|:---:|:---:|
| `save_clip()` / `restore_clip()` | 裁剪栈 | ✅ | 记录 |
| `clip_rect(x, y, w, h)` | 矩形裁剪 | ✅ | 记录 |
| `clip_path(path)` | **任意形状裁剪**（基于路径 layer） | ✅ | 记录 |

### 效果与缓存

| 方法 | 说明 | D2D | Headless |
|:---|:---|:---:|:---:|
| `draw_shadow(rect, color, ox, oy, blur)` | 阴影（径向渐变近似，非真高斯） | ✅ | 记录 |
| `draw_blurred_rect(rect, blur, color)` | 毛玻璃近似（内部转 `draw_shadow`） | ✅ | 记录 |
| `draw_glow_effect(cx, cy, radius, color, intensity)` | 发光（径向渐变实现） | ✅ | 记录 |
| `create_bitmap_cache(id, w, h, draw_fn)` | 离屏位图缓存（避免重复路径构建/光栅化） | ✅ | ❌ 返回 `False`，组件自动回退直接渲染 |
| `draw_bitmap_cache(id, rect, opacity)` | 绘制缓存位图 | ✅ | ❌ 返回 `False` |
| `invalidate_bitmap_cache(id?)` | 显式失效位图缓存（`None` = 全部） | ✅ | no-op |

---

## 已知限制

| 限制 | 说明 |
|:---|:---|
| 无混合模式 | 仅支持 alpha 混合；无 multiply/screen 等 blend mode |
| 模糊为近似 | `draw_blurred_rect` / `draw_shadow` / `draw_glow_effect` 用径向渐变近似，非真高斯模糊 |
| 无离屏/读回 API | 无截图、像素读回、任意离屏渲染目标（`create_bitmap_cache` 仅服务组件内部缓存） |
| `draw_image` 无源矩形 | 不支持 src rect / 九宫格 / 采样质量控制；缩放由目标矩形决定（线性插值） |
| 无富文本 runs | `draw_text` 单次调用单字体；混排由字体回退分段或组件自行拆分处理 |
| 换行在组件层 | 渲染层不自动换行（`WORD_WRAPPING_NO_WRAP`），Text 组件自行分行 |
| dash 仅限矩形 | `draw_rectangle(dash=True)`；`draw_line` / `draw_path` 无虚线参数 |
| 单圆角半径 | 矩形每角使用同一 `radius`，不支持四角独立圆角 |
| Headless 变换不参与记录坐标 | transform/clip/opacity 仅记录调用，不改变后续记录的绘制坐标（断言渲染参数足够，但无法断言变换后坐标） |
| Headless 无像素输出 | 记录调用而不光栅化；D2D conformance context 使用 `D2DGraphicsContext(None)`，绘制为安全 no-op。像素正确性需真实窗口测试（T5.3） |
| Headless 分层协议为模拟 | `HeadlessRenderer` 保持单层；`HeadlessLayeredRenderer` 只模拟视觉组 diff / 脏状态 / 提交计数，不模拟表面合成、脏区局部更新与设备丢失（真实 DComp 路径由 Windows 测试覆盖） |
| Headless DPI 只传播不缩放记录坐标 | `HeadlessRunner.set_dpi_scale` 贯穿 runner → window → renderer → context；逻辑尺寸稳定、`get_size`/`get_client_rect` 返回物理像素，绘制记录仍为逻辑坐标 |

---

## 常用示例

### 绘制圆角按钮

```python
context.draw_rectangle(
    rect=Rect(10, 10, 100, 40),
    fill_color=theme_manager.current_theme.primary,
    border_color=theme_manager.current_theme.primary,
    border_width=1.0,
    radius=6.0,
)
```

### 绘制文本（含装饰线）

```python
font = Font(family="Microsoft YaHei", size=14, weight=700, underline=True)
context.draw_text("Hello World 💡", Rect(10, 10, 200, 30), font, color)
```

### 绘制多格式图像

```python
context.draw_image("photo.png", Rect(100, 100, 200, 150), opacity=0.6)   # 路径（PNG/JPEG/BMP/GIF/TIFF）
context.draw_image(png_bytes, Rect(100, 300, 200, 150))                  # 字节流
```

### 测量图像自然尺寸（布局阶段）

```python
width, height = self.renderer.measure_image(self._src)   # 返回 (0.0, 0.0) 表示无法识别
```

### 任意形状裁剪

```python
context.save_clip()
path = context.create_path()
path.add_ellipse(Rect(0, 0, 80, 80))
context.clip_path(path)
child.paint(context)
context.restore_clip()
path.dispose()
```

### 阴影 + 卡片

```python
context.draw_shadow(Rect(100, 100, 200, 120), Color(r=0, g=0, b=0, a=60), offset_x=3, offset_y=3, blur_radius=5)
context.draw_rectangle(Rect(100, 100, 200, 120), fill_color=theme_manager.current_theme.bg_container, radius=6.0)
```

---

## 相关文档

- [渲染流程指南](GUIDE_rendering.md) — 帧调度与单层/分层绘制（D2D / DComp）
- [布局指南](GUIDE_layout.md) — Flutter 风格约束布局
- [动画指南](GUIDE_animation.md) — 帧调度与隐式动画
- [README · 平台支持现状](../README.md#-平台支持现状) — 后端选择与扩展流程
- [一致性矩阵](../tests/platform/conformance/) — 双后端接口契约测试（`IGraphicsContext` / `IRenderer` / `ISystem` / `IWindow`）
- 接口源码：[`IRenderer` / `IGraphicsContext` / `Path`](../src/tiny_gui/platform/rendering.py)

---

**最后校验：** 2026-10-25（tiny_gui 0.7.0）
**维护者：** tiny_gui Team
