# 《模拟人生4》简体中文字体修正

修正《模拟人生4》简体中文界面的字体：笔画更清晰，字形与标点符合简体中文规范，字重与英文原版对应。

（至少）适配游戏版本 1.130.87。仅影响简体中文。

## 修正的问题

- **字重过细**：原版所有文字共用同一款细体，笔画大约只有英文的一半粗，小字发虚，标题与正文也没有粗细之分。
- **字形**：原版使用繁体字形，现改为简体中文的规范字形。
- **标点**：逗号、句号等不再居中，破折号不再从中间断开，省略号居中显示。

## 使用的字体

| 用途 | 游戏样式 | 英文字体 | 中文字体 |
|---|---|---|---|
| 主菜单 | `$BoldHeadlineFont` | The Sims Sans Bold | 抖音美好体 |
| 窗口标题、载入提示 | `$HeadlineFont` | The Sims Sans | 思源黑体 500 |
| 场景介绍等 | `$SubtitleFont` | BentonSans Bold | 思源黑体 700 |
| 按钮、列表 | `$TextFont` | BentonSans Medium | 思源黑体 500 |
| 弹窗正文 | `$BodyFont` | BentonSans Regular | 思源黑体 375 |

英文字母与数字仍使用游戏原有字体。

![英文原版、中文原版与修正后的对比 / English, original Chinese, and fixed](comparison.jpg)

---

# The Sims 4 Simplified Chinese Font Fix

Fixes the fonts of the Simplified Chinese interface: clearer strokes, correct glyph forms and punctuation, and weights that match the English original.

Compatible with game version 1.130.87 (at least). Only Simplified Chinese is affected.

## What it fixes

- **Weight**: the original uses a single light font for all text, with strokes about half as thick as the English ones. Small text looks blurry, and headings do not stand out from body text.
- **Glyphs**: the original uses Traditional Chinese glyph forms. They are replaced with standard Simplified Chinese forms.
- **Punctuation**: commas and full stops are no longer centered, dashes are no longer broken in the middle, and ellipses are vertically centered.

## Fonts

| Used for | Game style | English font | Chinese font |
|---|---|---|---|
| Main menu | `$BoldHeadlineFont` | The Sims Sans Bold | Douyin Sans |
| Window titles, loading tips | `$HeadlineFont` | The Sims Sans | Source Han Sans SC 500 |
| Scenario descriptions, etc. | `$SubtitleFont` | BentonSans Bold | Source Han Sans SC 700 |
| Buttons, lists | `$TextFont` | BentonSans Medium | Source Han Sans SC 500 |
| Dialog text | `$BodyFont` | BentonSans Regular | Source Han Sans SC 375 |

Latin letters and digits keep the original game fonts.

## How it works

The package contains two resources:

- `ts4_zhcn_ui_fontlib`: a Scaleform GFx font library with the Chinese fonts listed above.
- `fontconfig`: the game's font configuration, modified to load that library and assign its fonts to the text styles for `zh-cn`.

The mod therefore conflicts with any other mod that overrides `fontconfig`.

## Building

1. Install [uv](https://docs.astral.sh/uv/).
2. Download the following fonts into the `fonts` directory:

   | File | Font |
   |---|---|
   | [`SourceHanSansSC-VF.ttf`](https://github.com/adobe-fonts/source-han-sans/raw/release/Variable/TTF/SourceHanSansSC-VF.ttf) | Source Han Sans SC 2.005 |
   | [`DouyinSansBold.ttf`](https://github.com/bytedance/fonts/raw/main/DouyinSans/DouyinSansBold.ttf) | Douyin Sans |

3. Run:

   ```
   uv run build.py "D:\Games\The Sims 4"
   ```

The output is `dist/TS4_zhCN_FontFix.package`.

## License

[MIT License](LICENSE)

---

The generated package contains modified versions of Source Han Sans SC and Douyin Sans, which are licensed under the [SIL Open Font License 1.1](https://openfontlicense.org).

The compact font format is based on the definitions in [JPEXS Free Flash Decompiler](https://github.com/jindrapetrik/jpexs-decompiler).

This project is not affiliated with Electronic Arts or Maxis.
