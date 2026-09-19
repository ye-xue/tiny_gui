"""测试图像数据生成器（纯 Python 构造，无二进制素材）

供 headless 与 D2D 图像测试共用：
- make_png：合法的最小 PNG（zlib 压缩，8-bit RGBA）
- make_bmp：24bpp 未压缩 BMP
- make_gif：GIF 头（逻辑屏幕宽高）
- make_jpeg_header：含 APP0 + SOF0 的 JPEG 头
"""

import struct
import zlib


def _png_chunk(tag: bytes, data: bytes) -> bytes:
    return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)


def make_png(width: int, height: int) -> bytes:
    """构造合法的最小 PNG（8-bit RGBA，filter 0，红色不透明）。"""
    raw = bytearray()
    row = b"\xff\x00\x00\xff" * width
    for _ in range(height):
        raw.append(0)
        raw.extend(row)
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + _png_chunk(b"IHDR", ihdr)
        + _png_chunk(b"IDAT", zlib.compress(bytes(raw), 6))
        + _png_chunk(b"IEND", b"")
    )


def make_bmp(width: int, height: int) -> bytes:
    """构造 24bpp 未压缩 BMP（红色）。"""
    row = b"\x00\x00\xff" * width
    row += b"\x00" * ((4 - len(row) % 4) % 4)
    pixels = row * height
    file_header = b"BM" + struct.pack("<IHHI", 54 + len(pixels), 0, 0, 54)
    info_header = struct.pack("<IiiHHIIiiII", 40, width, height, 1, 24, 0, len(pixels), 2835, 2835, 0, 0)
    return file_header + info_header + pixels


def make_gif(width: int, height: int) -> bytes:
    """构造 GIF 头（解析器只读取 Logical Screen Descriptor）。"""
    return b"GIF89a" + struct.pack("<HH", width, height) + b"\x00\x00\x00"


def make_jpeg_header(width: int, height: int) -> bytes:
    """构造含 APP0 + SOF0 的 JPEG 头（解析器只读取 SOF0 尺寸）。"""
    app0 = b"\xff\xe0" + struct.pack(">H", 16) + b"JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00"
    sof0 = (
        b"\xff\xc0"
        + struct.pack(">H", 17)
        + b"\x08"
        + struct.pack(">HH", height, width)
        + b"\x03\x01\x11\x00\x02\x11\x01\x03\x11\x01"
    )
    return b"\xff\xd8" + app0 + sof0
