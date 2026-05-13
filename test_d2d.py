import sys
import os
import traceback

if sys.stdout:
    sys.stdout.reconfigure(encoding='utf-8')
if sys.stderr:
    sys.stderr.reconfigure(encoding='utf-8')

sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from tiny_gui.platform import set_renderer_backend
set_renderer_backend('d2d')

from tiny_gui.ui import Window, Column, Text, Button, SizedBox, Container, Row

window = Window(
    title="D2D Backend Test",
    width=600,
    height=400,
    children=[
        Column(
            children=[
                Text(text="Direct2D Backend Test", font_size=24, bold=True),
                SizedBox(height=20),
                Text(text="If you see this, D2D is working!", font_size=16),
                SizedBox(height=20),
                Row(
                    children=[
                        Button(text="Primary", type="primary"),
                        SizedBox(width=10),
                        Button(text="Success", type="success"),
                        SizedBox(width=10),
                        Button(text="Danger", type="danger"),
                    ]
                ),
                SizedBox(height=20),
                Container(
                    width=200, height=100,
                    color="#4A90D9",
                    border_radius=10,
                    child=Text(text="Rounded Rect", font_size=16),
                ),
            ],
            spacing=10
        )
    ]
)

print("Starting D2D window...")
try:
    window.run()
except Exception as e:
    traceback.print_exc()
print("Window closed.")
