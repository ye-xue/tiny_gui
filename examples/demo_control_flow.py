"""
响应式控制流组件示例

展示如何使用 Show、Switch、ForEach 组件实现动态渲染。
这些组件会订阅响应式状态，当数据变化时自动更新 UI。

注意：控制流组件直接实例化使用！
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))
from tiny_gui.ui.control_flow import Show, Switch, ForEach
from tiny_gui.ui import Window, Column, Row, Text, Button, SizedBox
from tiny_gui.core import create_signal, create_computed



def example_1_show():
    """示例 1: Show 组件 - 条件渲染"""

    print("\n" + "=" * 60)
    print("示例 1: Show 组件（条件渲染）")
    print("=" * 60)

    show_details, set_show_details = create_signal(False)
    count, set_count = create_signal(0)

    window = Window(
        title="Show 组件示例",
        width=500,
        height=400,
        children=[
            Column(
                padding=30,
                children=[
                    Text(text="🎭 Show 组件 - 条件渲染", font_size=20, bold=True),
                    SizedBox(height=20),

                    # ✅ 直接使用 Show 组件
                    Show(
                        when=show_details,  # 直接传入 Signal getter
                        child=Column(
                            children=[
                                Text(text="这是详细信息",
                                  type="info", font_size=16),
                                SizedBox(height=10),
                                Text(
                                  text=lambda: f"当前计数: {count()}", font_size=18),
                            ]
                        )
                    ),

                    SizedBox(height=20),

                    Row(
                        children=[
                            Button(
                                text=lambda: "隐藏详情" if show_details() else "显示详情",
                                on_click=lambda: set_show_details(
                                    not show_details())
                              ),
                            SizedBox(width=10),
                            Button(
                                text="+1",
                                on_click=lambda: set_count(count() + 1)
                              ),
                        ]
                      ),
                ]
              )
        ]
    )

    return window


def example_2_switch():
    """示例 2: Switch 组件 - 多分支条件渲染"""

    print("\n" + "=" * 60)
    print("示例 2: Switch 组件（多分支）")
    print("=" * 60)

    status, set_status = create_signal("loading")
    
    # 使用 Computed 包装条件表达式
    is_loading = create_computed(lambda: status() == "loading")
    is_success = create_computed(lambda: status() == "success")
    is_error = create_computed(lambda: status() == "error")

    def simulate_loading():
        set_status("loading")
        import threading

        def load():
            import time
            time.sleep(2)
            # 模拟随机成功/失败
            import random
            set_status("success" if random.random() > 0.3 else "error")
        threading.Thread(target=load, daemon=True).start()

    window = Window(
               title="Switch 组件示例",
               width=500,
               height=400,
               children=[
                   Column(
                     padding=30,
                     children=[
                         Text(text="🔄 Switch 组件 - 多分支",
                           font_size=20, bold=True),
                         SizedBox(height=20),

                         # ✅ 直接使用 Switch 组件
                         Switch(
                             cases=[
                                 (is_loading, [  # 直接传入 Computed getter
                                     Text(text="⏳ 加载中...",
                                       type="info", font_size=18),
                                 ]),
                                 (is_success, [  # 直接传入 Computed getter
                                     Text(text="✅ 加载成功！",
                                       type="success", font_size=18),
                                 ]),
                                 (is_error, [  # 直接传入 Computed getter
                                     Text(text="❌ 加载失败",
                                       type="danger", font_size=18),
                                 ]),
                                 (None, [  # else 分支
                                     Text(text="未知状态",
                                       type="warning", font_size=18),
                                 ]),
                             ]
                         ),

                         SizedBox(height=20),

                         Text(text=lambda: f"当前状态: {status()}", font_size=14),
                         SizedBox(height=10),

                         Button(
                           text="重新加载",
                           on_click=simulate_loading
                           ),
                     ]
                     )
               ]
               )

    # 启动时模拟加载
    simulate_loading()

    return window


def example_3_foreach():
    """示例 3: ForEach 组件 - 列表渲染"""

    print("\n" + "=" * 60)
    print("示例 3: ForEach 组件（列表渲染）")
    print("=" * 60)

    todos, set_todos = create_signal([
        {"id": 1, "text": "学习 Tiny GUI", "done": False},
        {"id": 2, "text": "写文档", "done": True},
        {"id": 3, "text": "发布 v1.0", "done": False},
    ])

    def add_todo():
        new_id = max([t['id'] for t in todos()], default=0) + 1
        set_todos(
            todos() + [{"id": new_id, "text": f"新任务 {new_id}", "done": False}])

    def toggle_todo(todo_id):
        updated = []
        for todo in todos():
            if todo['id'] == todo_id:
                updated.append({**todo, 'done': not todo['done']})
            else:
                updated.append(todo)
        set_todos(updated)

    def remove_completed():
        set_todos([t for t in todos() if not t['done']])

    window = Window(
               title="ForEach 组件示例",
               width=500,
               height=500,
               children=[
                   Column(
                     padding=30,
                     children=[
                         Text(text="📋 ForEach 组件 - 列表渲染",
                           font_size=20, bold=True),
                         SizedBox(height=20),

                         # ✅ 直接使用 ForEach 组件
                         ForEach(
                             each=todos,  # 直接传入 Signal getter
                             key=lambda item: item['id'],
                             render=lambda item: Row(
                                 children=[
                                     Text(
                                       text=lambda: f"{'✓' if item['done'] else '○'} {item['text']}",
                                       font_size=16
                                       ),
                                 ]
                             )
                         ),

                         SizedBox(height=20),

                         Text(text=lambda: f"共 {len(todos())} 个任务",
                           font_size=14, type="info"),
                         SizedBox(height=10),

                         Row(
                           children=[
                               Button(text="添加任务", on_click=add_todo),
                               SizedBox(width=10),
                               Button(text="删除已完成", on_click=remove_completed),
                           ]
                           ),
                     ]
                     )
               ]
               )

    return window


def example_4_nested_control_flow():
    """示例 4: 嵌套控制流"""

    print("\n" + "=" * 60)
    print("示例 4: 嵌套控制流")
    print("=" * 60)

    show_list, set_show_list = create_signal(True)
    filter_type, set_filter_type = create_signal(
        "all")  # all, active, completed

    items, set_items = create_signal([
        {"id": 1, "text": "Item 1", "done": False},
        {"id": 2, "text": "Item 2", "done": True},
        {"id": 3, "text": "Item 3", "done": False},
        {"id": 4, "text": "Item 4", "done": True},
    ])

    # 使用 Computed 包装过滤逻辑
    filtered_items = create_computed(lambda: [
        item for item in items()
        if filter_type() == "all" or
        (filter_type() == "active" and not item['done']) or
        (filter_type() == "completed" and item['done'])
    ])

    window = Window(
               title="嵌套控制流示例",
               width=500,
               height=500,
               children=[
                   Column(
                     padding=30,
                     children=[
                         Text(text="🎯 嵌套控制流", font_size=20, bold=True),
                         SizedBox(height=20),

                         # 外层：条件显示列表
                         Show(
                             when=show_list,  # 直接传入 Signal getter
                             children=[
                                 # 内层：过滤和渲染列表
                                 ForEach(
                                     each=filtered_items,
                                     key=lambda item: item['id'],
                                     render=lambda item: Text(
                                         text=lambda: f"{'✓' if item['done'] else '○'} {item['text']}"
                                     )
                                 ),
                             ]
                         ),

                         SizedBox(height=20),

                         Row(
                           children=[
                               Button(
                                 text=lambda: "隐藏列表" if show_list() else "显示列表",
                                 on_click=lambda: set_show_list(
                                     not show_list())
                                 ),
                               SizedBox(width=10),
                               Button(text="全部",
                                   on_click=lambda: set_filter_type("all")),
                               Button(text="未完成",
                                   on_click=lambda: set_filter_type("active")),
                               Button(text="已完成",
                                   on_click=lambda: set_filter_type("completed")),
                           ]
                           ),

                         SizedBox(height=10),
                         Text(
                           text=lambda: f"显示 {len(filtered_items())} / {len(items())} 项",
                           font_size=14,
                           type="info"
                           ),
                     ]
                     )
               ]
               )

    return window


def main():
    """主函数 - 选择要运行的示例"""
    print("\n" + "=" * 60)
    print("Tiny GUI 响应式控制流组件示例")
    print("=" * 60)
    print("\n请选择示例：")
    print("1. Show 组件（条件渲染）")
    print("2. Switch 组件（多分支）")
    print("3. ForEach 组件（列表渲染）")
    print("4. 嵌套控制流")
    print("\n提示：关闭窗口后可以选择下一个示例\n")

    choice = input("请输入选项 (1/2/3/4，默认1): ").strip()

    if choice == "2":
        example_2_switch().run()
    elif choice == "3":
        example_3_foreach().run()
    elif choice == "4":
        example_4_nested_control_flow().run()
    else:
        example_1_show().run()


if __name__ == "__main__":
    main()
