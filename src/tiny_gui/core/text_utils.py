"""
跨平台文本处理工具

提供 Unicode 文本簇（grapheme cluster）相关的功能，
用于文本选择、光标移动、删除等操作，确保 emoji 序列不被拆分。

本模块不依赖任何平台特定 API，可在所有平台上使用。
"""

import bisect
from functools import lru_cache

# Emoji 序列中优先使用的字体（跨平台通用）
EMOJI_CAPABLE_FONTS = frozenset(
    {
        "Segoe UI Emoji",
        "Segoe UI Symbol",
        "Apple Color Emoji",
        "Noto Color Emoji",
    }
)


def is_emoji_base(cp: int) -> bool:
    """判断码点是否为 emoji 基础字符（可能后跟变体选择符/ZWJ/肤色修饰符）"""
    return (
        (0x1F600 <= cp <= 0x1F64F)  # Emoticons
        or (0x1F300 <= cp <= 0x1F5FF)  # Misc Symbols and Pictographs
        or (0x1F680 <= cp <= 0x1F6FF)  # Transport and Map
        or (0x1F900 <= cp <= 0x1F9FF)  # Supplemental Symbols and Pictographs
        or (0x1FA00 <= cp <= 0x1FA6F)  # Chess Symbols
        or (0x1FA70 <= cp <= 0x1FAFF)  # Symbols and Pictographs Extended-A
        or (0x2600 <= cp <= 0x26FF)  # Misc Symbols
        or (0x2700 <= cp <= 0x27BF)  # Dingbats
        or (0x1F1E6 <= cp <= 0x1F1FF)  # Regional Indicators
        or (0x00A9 <= cp <= 0x00AE)  # (c) (r)
        or (0x203C <= cp <= 0x3299)  # other emoji range
        or (0x1F000 <= cp <= 0x1F02F)  # Mahjong Tiles
        or (0x1F0A0 <= cp <= 0x1F0FF)  # Playing Cards
        or (0x1F100 <= cp <= 0x1F1AD)  # Enclosed Alphanumeric Supplement
        or (0x1FA80 <= cp <= 0x1FAFF)  # Symbols Extended-A
    )


def split_into_clusters(text: str) -> list:
    """将文本拆分为字形簇，保持 emoji 序列的完整性。

    返回 (cluster_type, cluster_text) 元组列表，
    cluster_type 为 'emoji' 或 'text'。

    处理的 emoji 序列类型：
    - Keycap: <digit/#/*> + FE0F? + 20E3  (e.g. 1️⃣)
    - Flag: regional_indicator x 2  (e.g. 🇨🇳)
    - ZWJ: emoji + 200D + emoji  (e.g. 👨‍👩‍👧)
    - Variation selector: emoji + FE0F  (e.g. ❤️)
    - Skin tone modifier: emoji + FE0F? + skin_tone  (e.g. 👋🏻)
    """
    if not text:
        return []

    clusters = []
    i = 0
    n = len(text)

    while i < n:
        cp = ord(text[i])

        # 1. Keycap sequence: <digit/#/*> + FE0F? + 20E3
        if 0x0030 <= cp <= 0x0039 or cp in (0x0023, 0x002A):
            if i + 2 < n and ord(text[i + 2]) == 0x20E3:
                clusters.append(("emoji", text[i : i + 3]))
                i += 3
                continue
            elif i + 1 < n and ord(text[i + 1]) == 0x20E3:
                clusters.append(("emoji", text[i : i + 2]))
                i += 2
                continue

        # 2. Flag sequence: regional_indicator + regional_indicator
        if 0x1F1E6 <= cp <= 0x1F1FF:
            if i + 1 < n and 0x1F1E6 <= ord(text[i + 1]) <= 0x1F1FF:
                clusters.append(("emoji", text[i : i + 2]))
                i += 2
                continue
            clusters.append(("emoji", text[i]))
            i += 1
            continue

        # 3. Emoji base + possible variation selector / ZWJ / skin tone
        if is_emoji_base(cp):
            start = i
            i += 1

            # consume FE0F/FE0E
            while i < n and ord(text[i]) in (0xFE0F, 0xFE0E):
                i += 1

            # consume skin tone modifier
            if i < n and 0x1F3FB <= ord(text[i]) <= 0x1F3FF:
                i += 1
                while i < n and ord(text[i]) in (0xFE0F, 0xFE0E):
                    i += 1

            # ZWJ sequence: emoji + 200D + emoji (repeatable)
            while i < n and ord(text[i]) == 0x200D:
                i += 1  # consume ZWJ
                if i < n:
                    i += 1  # consume next base char
                while i < n and ord(text[i]) in (0xFE0F, 0xFE0E):
                    i += 1
                if i < n and 0x1F3FB <= ord(text[i]) <= 0x1F3FF:
                    i += 1
                    while i < n and ord(text[i]) in (0xFE0F, 0xFE0E):
                        i += 1

            clusters.append(("emoji", text[start:i]))
            continue

        # 4. Regular char followed by FE0F (request emoji presentation)
        if i + 1 < n and ord(text[i + 1]) == 0xFE0F:
            clusters.append(("emoji", text[i : i + 2]))
            i += 2
            continue

        # 5. Isolated variation selector / ZWJ / combining enclosing keycap
        if cp in (0xFE0F, 0xFE0E, 0x200D, 0x20E3):
            clusters.append(("text", text[i]))
            i += 1
            continue

        # 6. Regular character
        clusters.append(("text", text[i]))
        i += 1

    return clusters


def is_cjk_char(ch: str) -> bool:
    """判断字符是否为 CJK 统一表意文字（\u4e00-\u9fff）。"""
    return "\u4e00" <= ch <= "\u9fff"


# 单词边界标点（与 Text 组件选词语义一致：空白 + 标点视为词边界）
WORD_BREAK_CHARS = ".,;:!?()[]{}"


def is_word_char(ch: str) -> bool:
    """判断字符是否为单词组成部分（空白与标点为词边界）。"""
    return not ch.isspace() and ch not in WORD_BREAK_CHARS


def select_word_range(text: str, pos: int) -> tuple:
    """返回 ``pos`` 所在单词的 ``[start, end)`` 范围。

    词边界语义统一为「空白 + 标点」（``WORD_BREAK_CHARS``），
    供 Text / Input / Console 等组件的双击选词复用。

    Args:
        text: 全文
        pos: 位置索引（越界时返回空范围）

    Returns:
        (start, end) 闭开区间；``pos`` 越界返回 ``(pos, pos)``
    """
    if not text or pos < 0 or pos > len(text):
        return (pos, pos)

    start = pos
    while start > 0 and is_word_char(text[start - 1]):
        start -= 1

    end = pos
    while end < len(text) and is_word_char(text[end]):
        end += 1

    return (start, end)


def estimate_text_width(text: str, font_size: float, cjk_ratio: float = 0.6) -> float:
    """估算文本显示宽度（无渲染器可用时的降级方案）。

    中文（CJK）字符按全角宽度计 ``font_size``，其他字符按
    ``font_size * cjk_ratio`` 计。
    """
    if not text:
        return 0.0
    chinese_chars = sum(1 for c in text if is_cjk_char(c))
    other_chars = len(text) - chinese_chars
    return chinese_chars * font_size + other_chars * (font_size * cjk_ratio)


@lru_cache(maxsize=256)
def get_cluster_boundaries(text: str) -> tuple:
    """返回文本的有效光标位置列表（在字形簇边界上）。

    用于文本选择：光标只能落在簇边界，不能落在 emoji 序列中间。
    例如 "1️⃣你好" → (0, 3, 4, 5)

    Returns:
        排序后的有效光标位置元组（不可变，支持缓存）
    """
    if not text:
        return (0,)

    clusters = split_into_clusters(text)
    boundaries = [0]
    pos = 0
    for _, cluster_text in clusters:
        pos += len(cluster_text)
        boundaries.append(pos)
    return tuple(boundaries)


def snap_to_cluster_boundary(pos: int, boundaries: tuple) -> int:
    """将光标位置对齐到最近的簇边界。

    Args:
        pos: 原始光标位置
        boundaries: get_cluster_boundaries 返回的边界列表

    Returns:
        对齐后的光标位置
    """
    if not boundaries:
        return pos

    idx = bisect.bisect_left(boundaries, pos)

    if idx == 0:
        return boundaries[0]
    if idx >= len(boundaries):
        return boundaries[-1]
    if boundaries[idx] - pos < pos - boundaries[idx - 1]:
        return boundaries[idx]
    return boundaries[idx - 1]


def find_prev_cluster_boundary(text: str, pos: int) -> int:
    """找到 pos 之前的簇边界（用于光标左移/退格删除）。

    Args:
        text: 文本
        pos: 当前光标位置

    Returns:
        前一个簇边界位置
    """
    if pos <= 0:
        return 0
    boundaries = get_cluster_boundaries(text)
    idx = bisect.bisect_left(boundaries, pos)
    if idx > 0:
        return boundaries[idx - 1]
    return 0


def find_next_cluster_boundary(text: str, pos: int) -> int:
    """找到 pos 之后的簇边界（用于光标右移/Delete删除）。

    Args:
        text: 文本
        pos: 当前光标位置

    Returns:
        后一个簇边界位置
    """
    text_len = len(text)
    if pos >= text_len:
        return text_len
    boundaries = get_cluster_boundaries(text)
    idx = bisect.bisect_right(boundaries, pos)
    if idx < len(boundaries):
        return boundaries[idx]
    return text_len


@lru_cache(maxsize=64)
def find_emoji_font(fallback_chain: tuple, primary_family: str) -> str:
    """从回退链中查找 emoji 优先字体"""
    for fb_family in fallback_chain:
        if fb_family in EMOJI_CAPABLE_FONTS:
            return fb_family
    if primary_family in EMOJI_CAPABLE_FONTS:
        return primary_family
    return fallback_chain[0] if fallback_chain else primary_family
