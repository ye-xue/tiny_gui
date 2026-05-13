import sys
import os
import traceback

sys.stdout.reconfigure(encoding='utf-8')
sys.stderr.reconfigure(encoding='utf-8')
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from ctypes import *
import ctypes

user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32

WM_DESTROY = 0x0002
WM_PAINT = 0x000F
WS_OVERLAPPEDWINDOW = 0x00CF0000
SW_SHOW = 5

WNDPROC = WINFUNCTYPE(c_long, c_void_p, c_uint, c_uint, c_uint)

g_render_done = False

@WNDPROC
def wnd_proc(hwnd, msg, wparam, lparam):
    global g_render_done
    if msg == WM_DESTROY:
        user32.PostQuitMessage(0)
        return 0
    if msg == WM_PAINT and not g_render_done:
        g_render_done = True
        print('WM_PAINT received, will render...')
    return user32.DefWindowProcW(hwnd, msg, wparam, lparam)

hInstance = kernel32.GetModuleHandleW(None)

class WNDCLASSEX(Structure):
    _fields_ = [
        ('cbSize', c_uint), ('style', c_uint), ('lpfnWndProc', WNDPROC),
        ('cbClsExtra', c_int), ('cbWndExtra', c_int), ('hInstance', c_void_p),
        ('hIcon', c_void_p), ('hCursor', c_void_p), ('hbrBackground', c_void_p),
        ('lpszMenuName', c_wchar_p), ('lpszClassName', c_wchar_p), ('hIconSm', c_void_p)
    ]

wc = WNDCLASSEX()
wc.cbSize = sizeof(WNDCLASSEX)
wc.lpfnWndProc = wnd_proc
wc.hInstance = hInstance
wc.lpszClassName = 'D2DTextTestWnd'
user32.RegisterClassExW(byref(wc))

hwnd = user32.CreateWindowExW(0, 'D2DTextTestWnd', 'D2D Text Test',
                               WS_OVERLAPPEDWINDOW, 100, 100, 600, 400,
                               None, None, hInstance, None)
print('hwnd:', hwnd)
user32.ShowWindow(hwnd, SW_SHOW)

from tiny_gui.platform import d2d_renderer as d
d.initialize_direct2d()

from tiny_gui.platform.d2d_renderer import (
    D2D1_RENDER_TARGET_PROPERTIES, D2D1_HWND_RENDER_TARGET_PROPERTIES,
    D2D1_SIZE_U, D2D1_RECT_F, D2D1_COLOR_F, D2D1_PIXEL_FORMAT,
    d2d_factory_create_hwnd_render_target,
    d2d_rt_begin_draw, d2d_rt_end_draw,
    d2d_rt_clear, d2d_rt_draw_text,
    d2d_rt_create_solid_brush,
    dw_factory_create_text_format,
    dw_text_format_set_text_alignment,
    dw_text_format_set_paragraph_alignment,
    dw_text_format_set_word_wrapping,
    com_release,
    D2D1_DRAW_TEXT_OPTIONS_ENABLE_COLOR_FONT,
    DWRITE_MEASURING_MODE_NATURAL,
    D2D1_ALPHA_MODE_PREMULTIPLIED,
    D2D1_RENDER_TARGET_TYPE_DEFAULT,
    _call_com, VTable,
)

pixel_format = D2D1_PIXEL_FORMAT(87, D2D1_ALPHA_MODE_PREMULTIPLIED)
rt_props = D2D1_RENDER_TARGET_PROPERTIES(
    D2D1_RENDER_TARGET_TYPE_DEFAULT, pixel_format, 96.0, 96.0, 0, 0
)
hwnd_props = D2D1_HWND_RENDER_TARGET_PROPERTIES(hwnd, D2D1_SIZE_U(600, 400), 0)

rt = c_void_p()
hr = d2d_factory_create_hwnd_render_target(d._d2d_factory, rt_props, hwnd_props, rt)
print('CreateRenderTarget hr:', hex(hr & 0xFFFFFFFF), 'rt:', rt.value)

if hr != 0 or not rt.value:
    print('FATAL: Cannot create render target')
    sys.exit(1)

tf = c_void_p()
hr = dw_factory_create_text_format(d._dwrite_factory, 'Microsoft YaHei', None, 400, 0, 5, 24.0, 'en-US', tf)
print('CreateTextFormat hr:', hex(hr & 0xFFFFFFFF), 'tf:', tf.value)

if hr != 0 or not tf.value:
    print('FATAL: Cannot create text format')
    sys.exit(1)

dw_text_format_set_text_alignment(tf, 0)
dw_text_format_set_paragraph_alignment(tf, 0)
dw_text_format_set_word_wrapping(tf, 1)

color = D2D1_COLOR_F(1.0, 1.0, 1.0, 1.0)
brush = c_void_p()
hr = d2d_rt_create_solid_brush(rt, color, brush)
print('CreateBrush hr:', hex(hr & 0xFFFFFFFF), 'brush:', brush.value)

d2d_rt_begin_draw(rt)

bg_color = D2D1_COLOR_F(0.2, 0.2, 0.3, 1.0)
d2d_rt_clear(rt, bg_color)

rect1 = D2D1_RECT_F(50.0, 50.0, 550.0, 100.0)
print('Drawing text in rect1: left=%s top=%s right=%s bottom=%s' % (rect1.left, rect1.top, rect1.right, rect1.bottom))
d2d_rt_draw_text(rt, 'Hello World - Wide Rect', 23, tf, rect1, brush,
                D2D1_DRAW_TEXT_OPTIONS_ENABLE_COLOR_FONT, DWRITE_MEASURING_MODE_NATURAL)

rect2 = D2D1_RECT_F(50.0, 120.0, 550.0, 170.0)
d2d_rt_draw_text(rt, 'Second line of text', 20, tf, rect2, brush,
                D2D1_DRAW_TEXT_OPTIONS_ENABLE_COLOR_FONT, DWRITE_MEASURING_MODE_NATURAL)

hr = d2d_rt_end_draw(rt)
print('EndDraw hr:', hex(hr & 0xFFFFFFFF))

print('Entering message loop...')
msg = MSG()
while user32.GetMessageW(byref(msg), None, 0, 0):
    user32.TranslateMessage(byref(msg))
    user32.DispatchMessageW(byref(msg))

com_release(brush)
com_release(tf)
com_release(rt)
d.shutdown_direct2d()
print('Window closed.')
