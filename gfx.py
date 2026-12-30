import struct
from typing import NamedTuple

EM_SIZE = 256
FONT_HEADER = "<HHhhhII"
FONT_TAG = 1005

# 边的类型及各分量位数，下标为格式中的类型编号
EDGE_FORMATS = [
    ("H", 12), ("H", 20),
    ("V", 12), ("V", 20),
    ("L", 6), ("L", 10), ("L", 14), ("L", 18),
    ("Q", 5), ("Q", 7), ("Q", 9), ("Q", 11), ("Q", 13), ("Q", 15), ("Q", 17), ("Q", 19),
]  # fmt: skip


class Glyph(NamedTuple):
    advance: int
    bounds: tuple  # (左, 上, 右, 下)，Y 轴向下
    # [(起点 x, 起点 y, 边)]，边的分量为相对前一点的位移：
    #   水平线 ("H", dx)，垂直线 ("V", dy)，斜线 ("L", dx, dy)
    #   二次曲线 ("Q", cx, cy, ax, ay)，(ax, ay) 相对于控制点
    contours: list


def read_codepoints(library, font_name):
    bits = library[8] >> 3  # 画面尺寸为变长结构，前 5 位为各分量位数
    position = 8 + (5 + bits * 4 + 7) // 8 + 4
    while position < len(library):
        (head,) = struct.unpack_from("<H", library, position)
        position += 2
        code, length = head >> 6, head & 63
        if length == 63:
            (length,) = struct.unpack_from("<I", library, position)
            position += 4
        name = font_name.encode() + b"\0"
        if code == FONT_TAG and library.startswith(name, position + 2):
            start = position + 2 + len(name)
            *_, count, data_size = struct.unpack_from(FONT_HEADER, library, start)
            table = start + struct.calcsize(FONT_HEADER) + data_size
            return {struct.unpack_from("<H", library, table + 8 * i)[0] for i in range(count)}
        position += length
    raise KeyError(font_name)


def encode_font(name, glyphs):
    name = name.encode() + b"\0"
    data_start = len(name) + struct.calcsize(FONT_HEADER)
    data, table = bytearray(), bytearray()
    for codepoint, glyph in glyphs.items():
        table += struct.pack("<HhI", codepoint, glyph.advance, data_start + len(data))
        data += _encode_glyph(glyph)
    # 标志、上下高度与行距取自原中文字体，以保持文字位置
    header = struct.pack(FONT_HEADER, 0x6000, EM_SIZE, 225, 31, 0, len(glyphs), len(data))
    return name + header + data + table + _u30(0)  # 字距对数量


def _encode_glyph(glyph):
    out = b"".join(map(_s15, glyph.bounds)) + _u15(len(glyph.contours))
    for x, y, edges in glyph.contours:
        out += _s15(x) + _s15(y)
        out += _u30(len(edges) << 1)  # 最低位：是否引用其他轮廓
        out += b"".join(map(_encode_edge, edges))
    return out


def _encode_edge(edge):
    kind, *values = edge
    number, bits = next(
        (number, bits)
        for number, (candidate, bits) in enumerate(EDGE_FORMATS)
        if candidate == kind and all(-1 << (bits - 1) <= v < 1 << (bits - 1) for v in values)
    )
    packed, shift = number, 4
    for value in values:
        packed |= (value & ((1 << bits) - 1)) << shift
        shift += bits
    return packed.to_bytes((shift + 7) // 8, "little")


def _s15(value):
    if -64 <= value < 64:
        return bytes([value << 1 & 0xFF])
    return bytes([value << 1 & 0xFF | 1, value >> 7 & 0xFF])


def _u15(value):
    if value < 128:
        return bytes([value << 1])
    return bytes([value << 1 & 0xFF | 1, value >> 7])


def _u30(value):
    size = next(n for n in range(1, 5) if value < 1 << (8 * n - 2))
    return (value << 2 | (size - 1)).to_bytes(size, "little")


def build_library(name, fonts):
    exporter_info = struct.pack("<HIHBB", 0x0401, 0, 13, 0, len(name)) + name.encode() + b"\0\0"
    body = _tag(1000, exporter_info)
    body += _tag(69, struct.pack("<I", 8))  # ActionScript 3
    body += _tag(9, b"\xff\xff\xff")  # 背景色
    body += _tag(86, b"\x01\x00Scene 1\x00\x00")
    for font_id, font in enumerate(fonts, 1):
        body += _tag(FONT_TAG, struct.pack("<H", font_id) + font)
    body += _tag(1, b"") + _tag(0, b"")  # ShowFrame, End
    # 画面尺寸、帧率、帧数
    body = bytes.fromhex("7800055f00000fa000001e0100") + body
    return b"GFX\x0f" + struct.pack("<I", 8 + len(body)) + body


def _tag(code, data):
    if len(data) >= 63:
        return struct.pack("<HI", code << 6 | 63, len(data)) + data
    return struct.pack("<H", code << 6 | len(data)) + data
