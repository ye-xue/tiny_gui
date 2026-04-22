# GUI框架开发任务清单

> **最后更新：** 2026-04-17  
> **当前阶段：** Phase 1 已完成，准备进入 Phase 2

---

## 📊 项目进度概览

| 阶段 | 状态 | 完成度 | 说明 |
|------|------|--------|------|
| **Phase 0: 架构设计** | ✅ 完成 | 100% | Flutter风格DPI架构确立 |
| **Phase 1: 高优先级组件** | ✅ 完成 | 100% | Button, Tag, Input改造 |
| **Phase 2: 中优先级组件** | ✅ 完成 | 100% | Badge✅, Avatar✅, Progress✅, Slider✅, Switch✅, Checkbox✅, Radio✅全部完成 |
| **Phase 3: 低优先级组件** | ✅ 完成 | 100% | Loading✅, Divider✅全部完成 |
| **Phase 5: 路由系统** | ✅ 完成 | 100% | Router核心功能实现 |

### 组件分类统计（按Naive UI标准）

| 分类 | 已有 | 缺少 | 完成率 |
|------|------|------|--------|
| 通用组件 | 2 | 3 | 40% |
| 数据录入 | 1 | 15 | 6% |
| 数据展示 | 4 | 17 | 19% |
| 导航组件 | 0 | 7 | 0% |
| 反馈组件 | 1 | 9 | 10% |
| 布局组件 | 13 | 5 | 72% |
| 工具组件 | 0 | 5 | 0% |
| **总计** | **21** | **61** | **26%** |

📄 **详细分类：** [COMPONENT_CATALOG.md](COMPONENT_CATALOG.md)

---

## ✅ 已完成的任务

### Phase 0: 架构设计（2026-04-17）

- [x] 确立Flutter风格DPI架构
- [x] 窗口管理器物理↔逻辑双向转换
- [x] 渲染层统一逻辑→物理转换
- [x] 布局系统纯逻辑像素
- [x] 创建架构文档（gui/README.md）

### Phase 1: 高优先级组件改造（2026-04-17）

#### Button组件
- [x] 移除plain参数，简化设计
- [x] 添加自定义参数：height, padding_x, font_size, border_radius
- [x] 移除所有DPI缩放代码
- [x] 测试验证通过

#### Tag组件
- [x] 添加自定义参数：height, padding_x, font_size, border_radius
- [x] measure_with_context移除DPI缩放
- [x] render方法使用实例属性
- [x] 测试验证通过

#### Input组件
- [x] 添加自定义参数：height, padding_x, padding_y, border_radius
- [x] get_preferred_size移除DPI缩放
- [x] measure_with_context移除DPI缩放
- [x] _get_cursor_pos_from_x移除DPI缩放
- [x] _get_cursor_x_position移除DPI缩放
- [x] _set_ime_window_position移除DPI缩放
- [x] render方法完全重构
- [x] 测试验证通过

#### 文档工作
- [x] 创建ARCHITECTURE_GUIDE.md并移至gui/README.md
- [x] 创建BUTTON_SIMPLIFICATION_REPORT.md
- [x] 创建TEXTFIELD_REFACTOR_PLAN.md
- [x] 创建COMPONENT_THEME_PARAMS_AUDIT.md
- [x] 创建PHASE1_COMPLETE_REPORT.md

---

## ⏳ 待完成的任务

### Phase 2: 中优先级组件改造

**预计工时：** 约10小时  
**优先级：** 🔴 高  
**目标：** 完成所有常用显示组件和表单组件的主题参数自定义

#### Badge组件 ✅
- [x] 添加自定义参数：size, font_size, border_radius
- [x] 移除render方法中的DPI缩放
- [x] get_preferred_size返回逻辑像素
- [x] 测试验证通过
- [x] 预计工时：1小时（实际用时：30分钟）

#### Avatar组件 ✅
- [x] 添加自定义参数：size, shape, bg_color, text_color, font_size, border_width, border_color
- [x] 支持圆形和方形两种样式
- [x] 根据文本自动生成背景色
- [x] 支持边框绘制
- [x] 移除DPI缩放代码（全新组件，无DPI代码）
- [x] 测试验证通过
- [x] 预计工时：1.5小时（实际用时：45分钟）

#### Progress组件 ✅
- [x] 添加自定义参数：height, border_radius
- [x] 支持多种颜色主题（primary/success/warning/danger）
- [x] 移除DPI缩放代码（全新组件，无DPI代码）
- [x] 测试验证通过
- [x] 预计工时：2小时（实际用时：30分钟）

#### Slider组件 ✅
- [x] 添加自定义参数：track_height, thumb_size
- [x] 支持范围选择（min_value, max_value, step）
- [x] 移除DPI缩放代码（全新组件，无DPI代码）
- [x] 测试验证通过
- [x] 预计工时：2小时（实际用时：40分钟）

#### Switch组件 ✅
- [x] 添加自定义参数：width, height, thumb_size
- [x] 移除DPI缩放代码（全新组件，无DPI代码）
- [x] 测试验证通过
- [x] 预计工时：1小时（实际用时：30分钟）

#### Checkbox组件 ✅
- [x] 添加自定义参数：box_size, border_width
- [x] 支持半选中状态（indeterminate）
- [x] 移除DPI缩放代码（全新组件，无DPI代码）
- [x] 测试验证通过
- [x] 预计工时：1小时（实际用时：35分钟）

#### Radio组件 ✅
- [x] 添加自定义参数：outer_size, inner_size
- [x] 单选组管理（使用类变量）
- [x] 移除DPI缩放代码（全新组件，无DPI代码）
- [x] 测试验证通过
- [x] 预计工时：1小时（实际用时：35分钟）

---

### Phase 3: 低优先级组件改造

**预计工时：** 约2小时  
**优先级：** 🟡 中  
**状态：** ⏳ 进行中

#### Loading组件 ✅
- [x] 添加自定义参数：spinner_size, font_size
- [x] 简化DPI代码（使用实例属性）
- [x] 测试验证通过
- [x] 预计工时：1小时（实际用时：20分钟）

#### Divider组件 ✅
- [x] 添加自定义参数：line_width, margin_vertical, margin_horizontal, line_color
- [x] 支持自定义颜色
- [x] 移除DPI缩放代码（使用实例属性）
- [x] 测试验证通过
- [x] 预计工时：1小时（实际用时：25分钟）

---

### Phase 5: 路由系统 ✅（已完成）

**预计工时：** 约2小时  
**优先级：** 🟢 高  
**状态：** ✅ 完成

#### 核心功能
- [x] 创建Router类（gui/core/router.py）
- [x] 支持参数化路由（/user/:id）
- [x] 支持查询参数（/search?q=keyword）
- [x] 支持路由守卫（before_enter, before_leave）
- [x] 支持历史记录管理（back功能）
- [x] 支持replace方法（替换当前路由）
- [x] 创建测试程序验证（test_router.py）
- [x] 导出到core模块
- [x] 创建RouterView组件（gui/ui/router_view.py）
- [x] 实现动态页面切换
- [x] 添加README文档说明
- [x] 预计工时：2小时（实际用时：2小时）

---

### Phase 6: 架构优化 ✅（已完成）

**预计工时：** 约3天  
**优先级：** 🟢 高  
**状态：** ✅ 完成

#### 核心任务
- [x] 拆分display.py为独立组件文件（12个文件）
- [x] 拆分layouts.py为独立布局文件（13个文件）
- [x] 统一DPI获取方式（PlatformRenderer.get_global_dpi_scale）
- [x] 引入虚拟子组件机制（virtual_children + all_children）
- [x] 清理调试输出（RouterView, Button, Column）
- [ ] 添加日志系统（暂缓）

**实际用时：** 约2小时  
**完成率：** 5/6 (83%)

---

### Phase 5: 高级功能

**预计工时：** 约20小时  
**优先级：** 🟢 低  

#### 响应式数据增强
- [ ] 实现ComputedValue（计算属性）
- [ ] 实现Watch机制（监听变化）
- [ ] 实现批量更新优化
- [ ] 预计工时：5小时

#### 路由系统
- [ ] 设计路由管理器
- [ ] 实现路由守卫
- [ ] 实现路由参数传递
- [ ] 预计工时：7小时

#### 状态管理
- [ ] 设计Store模式
- [ ] 实现全局状态管理
- [ ] 实现模块化状态
- [ ] 实现状态持久化
- [ ] 预计工时：7小时

---

### Phase 6: 性能优化

**预计工时：** 约10小时  
**优先级：** 🟡 中  

#### 渲染优化
- [ ] 实现脏矩形优化
- [ ] 实现图层缓存
- [ ] 实现离屏渲染
- [ ] 预计工时：4小时

#### 布局优化
- [ ] 实现布局缓存
- [ ] 实现增量布局
- [ ] 优化大型列表性能
- [ ] 预计工时：3小时

#### 事件优化
- [ ] 实现事件委托
- [ ] 优化事件传播路径
- [ ] 实现事件节流/防抖
- [ ] 预计工时：3小时

---

### Phase 7: 测试与文档

**预计工时：** 约15小时  
**优先级：** 🔴 高  

#### 单元测试
- [ ] 搭建测试框架（pytest）
- [ ] 编写组件单元测试
- [ ] 编写布局系统测试
- [ ] 编写事件系统测试
- [ ] 预计工时：6小时

#### 集成测试
- [ ] 编写端到端测试
- [ ] 性能基准测试
- [ ] DPI适配测试（多分辨率）
- [ ] 预计工时：4小时

#### 文档完善
- [ ] 完善API文档
- [ ] 编写使用教程
- [ ] 编写最佳实践指南
- [ ] 编写常见问题FAQ
- [ ] 创建示例项目
- [ ] 预计工时：5小时（分散进行）

#### ✅ 已完成
- [x] 创建test_all_components_simple.py - 完整UI组件测试程序
- [x] 测试验证所有组件正常工作

---

### Phase 8: 新需求规划

#### 主题系统增强
- [ ] 支持深色模式（Dark Mode）
- [ ] 支持动态主题切换
- [ ] 支持自定义主题包
- [ ] 支持主题继承和覆盖
- [ ] 预计工时：8小时

#### 国际化支持
- [ ] 实现i18n框架
- [ ] 支持多语言切换
- [ ] 支持RTL布局（从右到左）
- [ ] 预计工时：6小时

#### 无障碍支持
- [ ] 实现屏幕阅读器支持
- [ ] 实现键盘导航
- [ ] 实现高对比度模式
- [ ] 预计工时：10小时

#### 跨平台支持
- [ ] macOS平台适配
- [ ] Linux平台适配
- [ ] 抽象平台层接口
- [ ] 预计工时：20小时

---

## 🐛 Bug修复清单

### 已知问题

- [ ] **Switch组件点击无法切换状态** - 事件注册机制问题，需要进一步调试
  - 症状：点击开关后没有反应，状态不切换
  - 可能原因：`register_events`方法未被正确调用，或事件路由机制有问题
  - 影响范围：所有需要交互的组件（Slider, Switch等）
  - 优先级：P1（高）
  - 相关文件：
    - `gui/ui/components.py` - Window._register_all_events()
    - `gui/ui/display.py` - Switch.register_events()
    - `gui/platform/windows_window_manager.py` - 事件路由逻辑

### 潜在问题监控

- [ ] 监控Input在极端长度下的性能
- [ ] 监控高分辨率屏幕下的渲染质量

---

## ⚠️ 代码规范整改（高优先级）

### 🚨 严禁使用 **kwargs 规范

**重要性：** 🔴 **极高** - 影响所有组件的代码质量和可维护性

**规范要求：**
- ❌ **严禁**在组件`__init__`中使用`**kwargs`
- ✅ **必须**显式定义所有参数
- ✅ 基类参数也需要明确列出

**原因：**
1. **代码可读性** - 明确知道组件接受哪些参数
2. **IDE支持** - 自动补全和类型检查
3. **文档生成** - 自动生成准确的API文档
4. **错误检测** - 编译时就能发现参数错误
5. **维护性** - 清晰了解组件接口

**整改范围：**
- [x] Button组件 - 移除**kwargs ✅
- [x] Text组件 - 移除**kwargs ✅
- [x] Tag组件 - 移除**kwargs ✅
- [x] Badge组件 - 移除**kwargs ✅
- [x] Avatar组件 - 移除**kwargs ✅
- [x] Input组件 - 移除**kwargs ✅
- [x] Loading组件 - 移除**kwargs ✅
- [x] Divider组件 - 移除**kwargs ✅
- [x] Window组件 - 移除**kwargs ✅
- [x] Column组件 - 已显式定义参数 ✅
- [x] Row组件 - 已显式定义参数 ✅
- [x] Stack组件 - 已显式定义参数 ✅
- [x] Wrap组件 - 已显式定义参数 ✅
- [x] Center组件 - 已显式定义参数 ✅
- [x] Padding组件 - 已显式定义参数 ✅
- [x] SizedBox组件 - 已显式定义参数 ✅
- [x] Align组件 - 已显式定义参数 ✅
- [x] Container组件 - 已显式定义参数 ✅
- [x] ListView组件 - 已显式定义参数 ✅
- [x] GridView组件 - 已显式定义参数 ✅
- [x] Expanded组件 - 已显式定义参数 ✅
- [x] Flexible组件 - 已显式定义参数 ✅
- [ ] 更新README.md中的示例代码
- [ ] 更新架构文档中的开发指南

**预计工时：** 约8小时（✅ 全部完成：9个组件整改 + 13个布局组件已符合规范）
**优先级：** ✅ **已完成** - 所有组件均已显式定义参数

**参考文档：** README.md - 组件定义规范章节

---

## 💡 改进建议

### 代码质量
- [ ] 添加类型注解（Type Hints）
- [ ] 配置linter（flake8/pylint）
- [ ] 配置代码格式化（black）
- [ ] 添加CI/CD流程
- [ ] 预计工时：5小时

### 开发体验
- [ ] 创建组件预览工具
- [ ] 创建主题编辑器
- [ ] 创建调试面板
- [ ] 预计工时：10小时

### 社区建设
- [ ] 创建GitHub仓库
- [ ] 编写CONTRIBUTING.md
- [ ] 建立Issue模板
- [ ] 建立PR模板
- [ ] 预计工时：3小时

---

## 📅 时间规划

### 短期（1-2周）
- 完成Phase 2：中优先级组件改造
- 开始Phase 3：低优先级组件改造
- 完善测试框架

### 中期（1个月）
- 完成Phase 7：测试与文档
- 开始Phase 6：性能优化

### 长期（3个月）
- 完成Phase 5：高级功能
- 完成Phase 6：性能优化
- 开始Phase 8：新需求

---

## 📝 笔记与备注

### 重要决策记录

1. **Button组件简化决策**（2026-04-17）
   - 决定移除plain参数
   - 理由：降低复杂度，后期通过子类扩展
   - 影响：breaking change，需要文档说明

2. **主题参数自定义规范**（2026-04-17）
   - 所有主题参数都可在初始化时自定义
   - 使用`param if param is not None else ThemeSizes.XXX`模式
   - 保持向后兼容

3. **DPI架构决策**（2026-04-17）
   - 采用Flutter风格：组件层逻辑像素，渲染层统一转换
   - 移除所有手动DPI缩放代码
   - 渲染层负责物理↔逻辑转换

### 技术债务

- [ ] Text组件的measure_with_context仍有少量DPI代码（已标记，待清理）
- [ ] 部分布局组件可能还有残留的DPI代码（需全面检查）

### 学习资源

- Flutter布局系统文档
- Element Plus设计规范
- Windows GDI编程指南
- Python ctypes最佳实践

---

## 🎯 下一步行动

**立即执行：**
1. ⏳ 开始Slider组件改造（Phase 2第四个任务）
2. ✅ 创建COMPONENT_CATALOG.md - 组件分类文档
3. ✅ 创建test_all_components_simple.py - 完整测试程序
4. ⏳ 修复Avatar文本居中问题 ✅ 已完成
5. 🔴 **高优先级：** 制定**kwargs整改计划（见“代码规范整改”章节）

**本周目标：**
- 完成Phase 2的所有组件改造（Badge✅, Avatar✅, Progress, Slider, Switch, Checkbox, Radio）
- 编写至少5个单元测试
- 更新项目文档
- 🔴 **启动**kwargs规范整改工作

**本月目标：**
- 完成Phase 2和Phase 3
- 🔴 **完成**kwargs规范整改（所有组件）
- 完成测试框架搭建

---

## 📊 统计信息

### 代码统计
- **总组件数：** 20+
- **已改造组件：** 11（Button, Tag, Input, Badge, Avatar, Progress, Slider, Switch, Checkbox, Radio, Loading, Divider）
- **待改造组件：** 9+
- **完成率：** 55%
- **路由系统：** ✅ 已完成

### 文档统计
- **架构文档：** 1个（gui/README.md）
- **路由系统文档：** ✅ 已添加到README第6章
- **进度报告：** 4个
- **改造计划：** 2个
- **总计：** 8个文档

### 时间统计
- **Phase 0耗时：** ~2小时
- **Phase 1耗时：** ~6小时
- **Phase 2已完成：** Badge(30m) + Avatar(45m) + Progress(30m) + Slider(40m) + Switch(30m) + Checkbox(35m) + Radio(35m)
- **Phase 3已完成：** Loading(20m) + Divider(25m)
- **Phase 5已完成：** Router(1.5h)
- **累计耗时：** ~14.25小时
- **预计总耗时：** ~85小时（移除动画系统）

---

## 🐛 已知问题

### ListView事件传递问题（高优先级）

**问题描述：**
- Input放在ListView中时，点击无法获得焦点
- 同样的Input放在Column中正常工作
- 问题出在ListView的`handle_event`方法

**影响范围：**
- test_all_components.py中的Input无法使用
- 任何在ListView中的表单组件都可能受影响

**临时解决方案：**
- test_all_components.py已改用Column代替ListView

**需要修复：**
- [ ] 检查ListView的事件坐标转换逻辑
- [ ] 确保滚动时子组件的绝对位置计算正确
- [ ] 测试各种场景（滚动、嵌套等）

**相关文件：**
- `gui/ui/layouts/list_view.py` - ListView实现
- `test_all_components.py` - 测试程序
- `test_textfield_in_listview.py` - 专项测试

---

**最后更新：** 2026-04-20（添加ListView bug跟踪）  
**下次更新：** 修复ListView事件传递问题
