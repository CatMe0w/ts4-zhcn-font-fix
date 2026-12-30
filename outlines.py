import io

import pathops
from fontTools import subset
from fontTools.pens.basePen import BasePen
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

from gfx import EM_SIZE, Glyph

# 游戏不使用的排版数据。抖音美好体的 GSUB 表已损坏，须在解析前移除
UNUSED_TABLES = ("GSUB", "GPOS", "GDEF", "BASE", "vhea", "vmtx", "VVAR")


def convert_font(path, weight, codepoints):
    """返回 {码位: Glyph}。"""
    font = TTFont(path)
    for tag in UNUSED_TABLES:
        if tag in font:
            del font[tag]
    subsetter = subset.Subsetter()
    subsetter.populate(unicodes=codepoints)
    subsetter.subset(font)
    if weight:
        font = instancer.instantiateVariableFont(font, {"wght": weight})
        # 实例化后的坐标为小数，经保存后取整
        buffer = io.BytesIO()
        font.save(buffer)
        font = TTFont(buffer)

    glyph_set = font.getGlyphSet()
    scale = EM_SIZE / font["head"].unitsPerEm
    glyphs = {}
    for codepoint, name in sorted(font.getBestCmap().items()):
        path = pathops.Path()
        glyph_set[name].draw(path.getPen(glyphSet=glyph_set))
        # 合并重叠轮廓，避免渲染为镂空
        path.simplify(fix_winding=True, keep_starting_points=False, clockwise=True)
        pen = ContourPen(scale)
        path.draw(pen)
        glyphs[codepoint] = Glyph(round(glyph_set[name].width * scale), pen.bounds(), pen.contours)
    return glyphs


class ContourPen(BasePen):
    """将绝对坐标取整后再计算位移，避免误差累积。"""

    def __init__(self, scale):
        super().__init__(None)
        self.scale = scale
        self.contours = []
        self.xs, self.ys = [], []

    def bounds(self):
        if not self.contours:
            return 16383, 16383, -16383, -16383
        return min(self.xs), min(self.ys), max(self.xs), max(self.ys)

    def to_grid(self, point):
        return round(point[0] * self.scale), round(-point[1] * self.scale)

    def _moveTo(self, point):
        self.x, self.y = self.start = self.to_grid(point)
        self.edges = []
        self.points = [self.start]

    def _lineTo(self, point):
        x, y = self.to_grid(point)
        dx, dy = x - self.x, y - self.y
        if dx and dy:
            self.edges.append(("L", dx, dy))
        elif dx:
            self.edges.append(("H", dx))
        elif dy:
            self.edges.append(("V", dy))
        self.x, self.y = x, y
        self.points.append((x, y))

    def _qCurveToOne(self, control, end):
        cx, cy = self.to_grid(control)
        x, y = self.to_grid(end)
        c_dx, c_dy, a_dx, a_dy = cx - self.x, cy - self.y, x - cx, y - cy
        # 取整后退化为直线
        if c_dx * a_dy == c_dy * a_dx and c_dx * a_dx >= 0 and c_dy * a_dy >= 0:
            self._lineTo(end)
            return
        self.edges.append(("Q", c_dx, c_dy, a_dx, a_dy))
        self.points.append((curve_extreme(self.x, cx, x), curve_extreme(self.y, cy, y)))
        self.x, self.y = x, y
        self.points.append((x, y))

    def _closePath(self):
        if len(self.edges) > 1:  # 忽略面积为零的轮廓
            self.contours.append((*self.start, self.edges))
            for x, y in self.points:
                self.xs.append(x)
                self.ys.append(y)


def curve_extreme(start, control, end):
    """返回二次曲线在单一坐标轴上的极值，极值位于端点时返回终点。"""
    if min(start, end) <= control <= max(start, end):
        return end
    t = (start - control) / (start - 2 * control + end)
    return round((1 - t) ** 2 * start + 2 * t * (1 - t) * control + t * t * end)
