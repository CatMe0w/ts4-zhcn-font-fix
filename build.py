import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import dbpf
import gfx
from outlines import convert_font

ROOT = Path(__file__).resolve().parent

# (fonts/ 下的文件名, 可变字体字重)
FONTS = {
    "Regular": ("SourceHanSansSC-VF.ttf", 375),
    "Medium": ("SourceHanSansSC-VF.ttf", 500),
    "Bold": ("SourceHanSansSC-VF.ttf", 700),
    "Menu": ("DouyinSansBold.ttf", None),
}

# 按优先级排列，Menu 缺字时回退至 Bold
STYLES = {
    "$BoldHeadlineFont": ["Menu", "Bold"],  # 主菜单
    "$HeadlineFont": ["Medium"],  # 窗口标题、载入提示
    "$SubtitleFont": ["Bold"],  # 场景介绍等
    "$TextFont": ["Medium"],  # 按钮、列表
    "$BodyFont": ["Regular"],  # 弹窗正文
}

# 数值大者优先，游戏原有设置中，西文字体为 110，中文字体为 100
# Punct 仅含破折号与省略号，须高于西文字体，否则将使用西文字形
PRIORITIES = {
    "Menu": 107,
    "Regular": 105,
    "Medium": 105,
    "Bold": 105,
    "Punct Regular": 150,
    "Punct Medium": 150,
    "Punct Bold": 150,
}

# 根据 OFL，不得包含原字体的保留名称（"Source"、"Douyin"、"抖音"、"抖音美好"）
FAMILY = "TS4 zh-CN UI"
LIBRARY = "ts4_zhcn_ui_fontlib"

GFX = 0x62ECC59A
FONTCONFIG = (0x0333406C, 0, dbpf.name_hash("fontconfig"))
EM_DASH, ELLIPSIS = 0x2014, 0x2026


def main(game_dir):
    ui_package = game_dir / "Data/Client/UI.package"
    game_fonts = dbpf.read(ui_package, (GFX, 0, dbpf.name_hash("gfxfontlib")))
    # U+9FA6 起为原字体未收录的基本区汉字
    codepoints = gfx.read_codepoints(game_fonts, "AR HeiU30 Medium") | set(range(0x9FA6, 0xA000))
    cjk_only = {c for c in codepoints if c >= 0x3000}

    with ProcessPoolExecutor(max_workers=4) as pool:
        jobs = {
            name: pool.submit(
                convert_font,
                ROOT / "fonts" / file,
                weight,
                cjk_only if name == "Menu" else codepoints,
            )
            for name, (file, weight) in FONTS.items()
        }
        fonts = {}
        for name, job in jobs.items():
            fonts[name] = job.result()
            if name != "Menu":
                fonts[f"Punct {name}"] = {
                    EM_DASH: join_em_dash(fonts[name][EM_DASH]),
                    ELLIPSIS: fonts[name][ELLIPSIS],
                }

    encoded = [gfx.encode_font(f"{FAMILY} {name}", glyphs) for name, glyphs in fonts.items()]
    library = gfx.build_library(LIBRARY, encoded)
    fontconfig = patch_fontconfig(dbpf.read(ui_package, FONTCONFIG).decode())
    output = ROOT / "dist/TS4_zhCN_FontFix.package"
    output.parent.mkdir(exist_ok=True)
    dbpf.write(
        output,
        {(GFX, 0, dbpf.name_hash(LIBRARY)): library, FONTCONFIG: fontconfig.encode()},
    )


def join_em_dash(glyph):
    """将破折号延长至全宽，使连续两个破折号相接。游戏不支持字体的连字特性。"""
    _, top, _, bottom = glyph.bounds
    width = glyph.advance
    edges = [("H", width), ("V", bottom - top), ("H", -width)]
    return gfx.Glyph(width, (0, top, width, bottom), [(0, top, edges)])


def patch_fontconfig(xml):
    library = '    <library name="gfxfontlib.gfx" />'
    xml = xml.replace(library, f'{library}\r\n    <library name="{LIBRARY}.gfx" />')

    declarations = "    <!-- Simplified Chinese font (mod) -->\r\n"
    for name, priority in PRIORITIES.items():
        declarations += f'    <font name="{FAMILY} {name}">\r\n'
        declarations += f'        <locale name="zh-cn" priority="{priority}" />\r\n'
        declarations += "    </font>\r\n"
    anchor = "    <!-- Japanese font -->"
    xml = xml.replace(anchor, f"{declarations}\r\n{anchor}")

    symbols = '<use font="Sims4 Symbols" />'
    original = '<use font="AR HeiU30 Medium" />'  # 保留作为后备
    for style, names in STYLES.items():
        start = xml.index(f'<alias name="{style}"')
        end = xml.index("</alias>", start)
        punctuation = f'<use font="{FAMILY} Punct {names[-1]}" />'
        chinese = "".join(f'<use font="{FAMILY} {name}" />\r\n        ' for name in names)
        block = xml[start:end]
        block = block.replace(symbols, f"{symbols}\r\n        {punctuation}")
        block = block.replace(original, chinese + original)
        xml = xml[:start] + block + xml[end:]
    return xml


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("用法：uv run build.py <游戏安装目录>")
    main(Path(sys.argv[1]))
