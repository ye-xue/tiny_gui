"""
Windows GDI 字体回退 (Font Fallback) 工具
使用 GDI API 检测字体字形支持，实现跨字体的智能文本分段
"""
import ctypes
from ctypes import wintypes, windll, byref, c_void_p

from .rendering import Font, DEFAULT_FALLBACK_FAMILIES

user32 = windll.user32
gdi32 = windll.gdi32

_glyph_cache = {}
_fallback_hfont_cache = {}
_screen_dc_for_glyph = None


def _get_screen_dc():
    global _screen_dc_for_glyph
    if _screen_dc_for_glyph is None:
        _screen_dc_for_glyph = user32.GetDC(0)
    return _screen_dc_for_glyph


def _create_check_hfont(family: str, weight: int, italic: bool) -> int:
    key = (family, weight, italic, 134)
    existing = _fallback_hfont_cache.get(key)
    if existing is not None:
        return existing

    w = weight if weight >= 100 else 400
    it = 1 if italic else 0
    font_size = -12

    hfont = gdi32.CreateFontW(font_size, 0, 0, 0, w, it, 0, 0, 134, 0, 0, 0, 0, family)
    if not hfont:
        hfont = gdi32.CreateFontW(font_size, 0, 0, 0, w, it, 0, 0, 0, 0, 0, 0, 0, family)
    if hfont:
        _fallback_hfont_cache[key] = hfont
    return hfont or 0


def _font_has_glyph(family: str, char: str, weight: int = 400, italic: bool = False) -> bool:
    if not char or not family:
        return False

    cache_key = (family, weight, italic, char)
    cached = _glyph_cache.get(cache_key)
    if cached is not None:
        return cached

    hfont = _create_check_hfont(family, weight, italic)
    if not hfont:
        _glyph_cache[cache_key] = False
        return False

    screen_dc = _get_screen_dc()
    gdi32.SaveDC(c_void_p(screen_dc))
    try:
        gdi32.SelectObject(c_void_p(screen_dc), c_void_p(hfont))

        glyph_index = ctypes.c_uint()
        result = gdi32.GetGlyphIndicesW(
            c_void_p(screen_dc),
            ctypes.c_wchar_p(char),
            1,
            ctypes.byref(glyph_index),
            0x0001
        )
        if result == 0xFFFFFFFF:
            has_glyph = False
        else:
            has_glyph = (glyph_index.value != 0xFFFF)

        _glyph_cache[cache_key] = has_glyph
        return has_glyph
    finally:
        gdi32.RestoreDC(c_void_p(screen_dc), -1)


def _get_fallback_chain(font: Font) -> tuple:
    if font.fallback_families:
        return tuple(font.fallback_families)
    return DEFAULT_FALLBACK_FAMILIES


def _split_text_by_font(text: str, font: Font) -> list:
    if not text:
        return []

    primary_family = font.family
    fallback_chain = _get_fallback_chain(font)
    weight = font.weight
    italic = font.italic

    segments = []
    current_family = primary_family
    current_segment = ""

    for char in text:
        if _font_has_glyph(current_family, char, weight, italic):
            current_segment += char
            continue

        if current_segment:
            segments.append((current_family, current_segment))
            current_segment = ""

        found = False
        for fb_family in fallback_chain:
            if _font_has_glyph(fb_family, char, weight, italic):
                current_family = fb_family
                current_segment = char
                found = True
                break

        if not found:
            current_family = primary_family
            current_segment = char

    if current_segment:
        segments.append((current_family, current_segment))

    return segments


def _cleanup_glyph_cache():
    global _glyph_cache, _fallback_hfont_cache, _screen_dc_for_glyph
    _glyph_cache.clear()
    for hfont in _fallback_hfont_cache.values():
        if hfont:
            gdi32.DeleteObject(c_void_p(hfont))
    _fallback_hfont_cache.clear()
    if _screen_dc_for_glyph is not None:
        user32.ReleaseDC(0, _screen_dc_for_glyph)
        _screen_dc_for_glyph = None