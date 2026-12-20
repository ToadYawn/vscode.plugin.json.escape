"""生成 VS Code 插件图标 images/icon.png。

画面内容为 `Esc \"json\"`：
- `Esc` 绘制为复古拟物风格的实体键盘按键，键帽为米白色，三个字符同色
- 键帽表面有强烈的斜向光影与明暗分界，Esc 刻字沟壑内带对应光影高光
- 下方 `\"json\"` 中，两处 `\"` 同色，`json` 同色
依赖：Python 3 + Pillow（使用 Windows 自带的 Consolas Bold 字体）。
"""

from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ROOT / "images" / "icon.png"
FONT_PATH = Path(r"C:\Windows\Fonts\consolab.ttf")

CANVAS = 1024
FINAL_SIZE = 128

ESC_TEXT = "Esc"
BOTTOM_TEXT = '\\"json\\"'

ESC_COLOR = "#3A2A1A"      # Esc 三个字符的基准色（实际按局部光照微调）
QUOTE_COLOR = "#FBBF24"    # 两处 \" 
JSON_COLOR = "#38BDF8"     # json 四个字符
BOTTOM_COLORS = [QUOTE_COLOR] * 2 + [JSON_COLOR] * 4 + [QUOTE_COLOR] * 2


def mix(color_a: tuple[int, int, int], color_b: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    t = max(0.0, min(1.0, t))
    return tuple(round(color_a[i] + (color_b[i] - color_a[i]) * t) for i in range(3))


def smoothstep(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def vertical_gradient(width: int, height: int, top: tuple[int, int, int], bottom: tuple[int, int, int]) -> Image.Image:
    image = Image.new("RGB", (width, height))
    draw = ImageDraw.Draw(image)
    for y in range(height):
        t = y / max(height - 1, 1)
        draw.line((0, y, width, y), fill=mix(top, bottom, t))
    return image


def fill_rounded_gradient(
    layer: Image.Image,
    box: tuple[int, int, int, int],
    radius: int,
    top_color: tuple[int, int, int],
    bottom_color: tuple[int, int, int],
    outline: tuple[int, int, int, int] | None = None,
    width: int = 0,
) -> None:
    """在 layer 上绘制带圆角蒙版的垂直渐变矩形，并可附加描边。"""
    left, top, right, bottom = box
    width_px, height_px = right - left, bottom - top
    gradient = vertical_gradient(width_px, height_px, top_color, bottom_color).convert("RGBA")
    mask = Image.new("L", (width_px, height_px), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, width_px - 1, height_px - 1), radius=radius, fill=255)
    layer.paste(gradient, (left, top), mask)
    if outline is not None and width > 0:
        ImageDraw.Draw(layer).rounded_rectangle(box, radius=radius, outline=outline, width=width)


def text_width(font: ImageFont.FreeTypeFont, text: str) -> float:
    return sum(font.getlength(ch) for ch in text)


def draw_colored_line(
    draw: ImageDraw.ImageDraw,
    text: str,
    colors: list[str],
    font: ImageFont.FreeTypeFont,
    center_y: float,
) -> None:
    total_width = text_width(font, text)
    bbox = font.getbbox(text, anchor="ls")
    baseline_y = center_y - (bbox[1] + bbox[3]) / 2
    pen_x = (CANVAS - total_width) / 2
    for ch, color in zip(text, colors):
        draw.text((pen_x, baseline_y), ch, font=font, fill=color, anchor="ls")
        pen_x += font.getlength(ch)


def light_field(width: int, height: int) -> list[list[float]]:
    """从左上(0)到右下(1)的斜向光照坐标，光从左上角射入。"""
    return [
        [0.62 * (x / max(width - 1, 1)) + 0.38 * (y / max(height - 1, 1)) for x in range(width)]
        for y in range(height)
    ]


def lit_factor(s: float) -> float:
    """把光照坐标转换为 0(阴影)~1(受光) 的系数，在明暗分界处快速过渡。"""
    return 1.0 - smoothstep((s - 0.455) / (0.535 - 0.455))


def surface_color(s: float) -> tuple[int, int, int]:
    """键帽顶面的光照颜色：米白色受光面，经清晰的明暗分界进入中性灰米色阴影面。"""
    if s <= 0.455:
        # 受光面：米白色，左上角最亮，向分界线略微变暖
        return mix((255, 253, 245), (250, 245, 232), s / 0.455)
    if s < 0.535:
        # 明暗分界：较窄的过渡带，形成明确的光影切割
        t = smoothstep((s - 0.455) / (0.535 - 0.455))
        return mix((250, 245, 232), (214, 206, 189), t)
    # 阴影面：米白按键的灰米色暗部，越靠近右下角越深（保持米白基调，不偏棕）
    t = (s - 0.535) / 0.465
    return mix((214, 206, 189), (172, 163, 146), t)


def composite_with_mask(base: Image.Image, overlay: Image.Image, mask: Image.Image) -> None:
    """把 overlay 按 mask 作为透明度合成到 base 上（原地修改）。"""
    alpha = ImageChops.multiply(overlay.getchannel("A"), mask)
    overlay.putalpha(alpha)
    base.alpha_composite(overlay)


def draw_retro_keycap(layer: Image.Image, esc_font: ImageFont.FreeTypeFont) -> None:
    """绘制复古拟物风格的实体 Esc 键帽：米色键帽 + 强斜向光影 + 刻字沟壑。"""
    left, top, right, bottom = 214, 128, 810, 466
    edge = 56          # 键帽底部裙边高度：更厚的侧壁带来实体键帽的厚重感
    radius = 86
    face_w, face_h = right - left, bottom - top

    # 1. 键帽投射在背景上的柔和阴影
    shadow = Image.new("RGBA", layer.size, (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle(
        (left + 6, top + 66, right + 6, bottom + edge + 52), radius=radius, fill=(0, 0, 0, 225)
    )
    shadow = shadow.filter(ImageFilter.GaussianBlur(24))
    layer.alpha_composite(shadow)

    # 2. 键帽侧面（厚底裙边），做出实体塑料件的厚度
    fill_rounded_gradient(
        layer,
        (left, top + edge, right, bottom + edge),
        radius,
        (208, 200, 184),      # 上部较亮的米白色侧壁
        (112, 105, 93),       # 底部暖灰收边
        outline=(46, 42, 37, 255),
        width=12,
    )
    # 侧壁中部的塑料分模棱线，增强复古键帽的层叠结构
    ImageDraw.Draw(layer).rounded_rectangle(
        (left + 24, top + edge + 18, right - 24, bottom + edge - 10),
        radius=radius - 24,
        outline=(84, 78, 69, 190),
        width=8,
    )

    # 3. 键帽顶面：整块平面，不再做内凹碟面；使用斜向光照场绘制明暗
    grid = light_field(face_w, face_h)
    base = Image.new("RGB", (face_w, face_h))
    base.putdata([surface_color(s) for row in grid for s in row])
    face = base.convert("RGBA")

    face_mask = Image.new("L", (face_w, face_h), 0)
    ImageDraw.Draw(face_mask).rounded_rectangle(
        (0, 0, face_w - 1, face_h - 1), radius=radius, fill=255
    )

    # 3a. 左上角强烈高光：斜向散射光斑 + 贴近边缘的镜面亮斑
    specular = Image.new("RGBA", (face_w, face_h), (0, 0, 0, 0))
    spec_draw = ImageDraw.Draw(specular)
    spec_draw.polygon(
        [(0, 0.02 * face_h), (0.42 * face_w, 0), (0.64 * face_w, 0), (0, 0.34 * face_h)],
        fill=(255, 252, 242, 140),
    )
    specular = specular.filter(ImageFilter.GaussianBlur(20))
    spec_draw = ImageDraw.Draw(specular)
    spec_draw.ellipse(
        (0.05 * face_w, 0.075 * face_h, 0.37 * face_w, 0.125 * face_h),
        fill=(255, 253, 246, 190),
    )
    specular = specular.filter(ImageFilter.GaussianBlur(9))
    composite_with_mask(face, specular, face_mask)

    # 3b. 顶面四周的内沿压暗，模拟键帽边缘的厚度与遮蔽
    inner_ao = Image.new("RGBA", (face_w, face_h), (0, 0, 0, 0))
    ImageDraw.Draw(inner_ao).rounded_rectangle(
        (2, 2, face_w - 3, face_h - 3),
        radius=radius,
        outline=(102, 95, 84, 85),
        width=40,
    )
    inner_ao = inner_ao.filter(ImageFilter.GaussianBlur(18))
    composite_with_mask(face, inner_ao, face_mask)

    # 3c. 右下暗部的暖灰收边，强化阴影面
    dark_edge = Image.new("RGBA", (face_w, face_h), (0, 0, 0, 0))
    ImageDraw.Draw(dark_edge).polygon(
        [(face_w, 0.36 * face_h), (face_w, face_h), (0.28 * face_w, face_h)],
        fill=(80, 74, 65, 95),
    )
    dark_edge = dark_edge.filter(ImageFilter.GaussianBlur(26))
    composite_with_mask(face, dark_edge, face_mask)

    # 4. Esc 刻字沟壑：先做整体字模，再分别生成暗部、受光沟壁和沟底
    bbox = esc_font.getbbox(ESC_TEXT, anchor="ls")
    text_center_y = (top + bottom) / 2 - 2
    baseline_y = text_center_y - (bbox[1] + bbox[3]) / 2
    pen_x = (CANVAS - text_width(esc_font, ESC_TEXT)) / 2

    glyph_mask = Image.new("L", (face_w, face_h), 0)
    glyph_draw = ImageDraw.Draw(glyph_mask)
    for ch in ESC_TEXT:
        glyph_draw.text((pen_x - left, baseline_y - top), ch, font=esc_font, fill=255, anchor="ls")
        pen_x += esc_font.getlength(ch)

    # 4a. 刻字周围的柔和暗影，让沟壑有下陷的体量感
    groove_halo = Image.new("RGBA", (face_w, face_h), (58, 54, 48, 0))
    groove_halo.putalpha(glyph_mask.filter(ImageFilter.GaussianBlur(6)).point(lambda a: int(a * 0.50)))
    composite_with_mask(face, groove_halo, face_mask)

    # 4b. 沟壑右下侧压在键帽表面的受光棱：受光处亮白，暗部减为灰米色
    highlight_mask = ImageChops.offset(glyph_mask, 8, 10)
    highlight_pixels = []
    for row in grid:
        for s in row:
            lit = lit_factor(s)
            highlight_pixels.append(mix((202, 195, 182), (255, 255, 250), lit))
    highlight_color = Image.new("RGB", (face_w, face_h))
    highlight_color.putdata(highlight_pixels)
    highlight_layer = highlight_color.convert("RGBA")
    highlight_layer.putalpha(highlight_mask)
    composite_with_mask(face, highlight_layer, face_mask)

    # 4c. 沟底填色：随局部光照变化，受光处近黑深灰，阴影处略浅的中性深灰
    groove_pixels = []
    for row in grid:
        for s in row:
            lit = lit_factor(s)
            groove_pixels.append(mix((82, 76, 68), (36, 33, 29), lit))
    groove_color = Image.new("RGB", (face_w, face_h))
    groove_color.putdata(groove_pixels)
    groove_layer = groove_color.convert("RGBA")
    groove_layer.putalpha(glyph_mask)
    composite_with_mask(face, groove_layer, face_mask)

    # 4d. 沟壑内壁的条状高光：沿每个笔画右下内沿留出一条亮边
    inner_highlight_mask = ImageChops.subtract(glyph_mask, ImageChops.offset(glyph_mask, -6, -8))
    inner_highlight_mask = inner_highlight_mask.point(lambda a: int(a * 0.95))
    inner_pixels = []
    for row in grid:
        for s in row:
            lit = lit_factor(s)
            inner_pixels.append(mix((195, 188, 175), (255, 255, 250), lit))
    inner_color = Image.new("RGB", (face_w, face_h))
    inner_color.putdata(inner_pixels)
    inner_layer = inner_color.convert("RGBA")
    inner_layer.putalpha(inner_highlight_mask)
    composite_with_mask(face, inner_layer, face_mask)

    # 5. 把键帽顶面贴到图层上
    layer.paste(face, (left, top), face_mask)

    # 6. 键帽倒角边框：暗色外轮廓 + 光照侧的亮边 + 背光侧的中性灰暗边
    draw = ImageDraw.Draw(layer)
    draw.rounded_rectangle(
        (left, top, right, bottom),
        radius=radius,
        outline=(48, 44, 39, 255),
        width=12,
    )

    # 顶部亮边：左侧受光更亮，向右逐渐减弱
    split_x = left + int(0.56 * face_w)
    top_edge_y = top + 13
    draw.line((left + radius - 12, top_edge_y, split_x, top_edge_y), fill=(255, 254, 248, 245), width=9)
    draw.line((split_x, top_edge_y, right - radius + 12, top_edge_y), fill=(206, 199, 186, 220), width=9)

    # 左上圆角高光
    draw.arc(
        (left + 12, top + 12, left + 2 * radius - 10, top + 2 * radius - 10),
        start=180,
        end=270,
        fill=(255, 254, 250, 248),
        width=11,
    )
    # 左侧亮边，向下逐渐衰减
    left_edge_x = left + 13
    draw.line((left_edge_x, top + radius - 12, left_edge_x, top + int(0.60 * face_h)), fill=(253, 249, 240, 225), width=9)
    draw.line((left_edge_x, top + int(0.60 * face_h), left_edge_x, bottom - radius + 12), fill=(190, 183, 168, 205), width=9)

    # 右侧与底部的暗边（背光侧倒角，暖灰而非棕色）
    right_edge_x = right - 13
    draw.line((right_edge_x, top + radius - 12, right_edge_x, bottom - radius + 12), fill=(126, 119, 107, 230), width=10)
    bottom_edge_y = bottom - 13
    draw.line((left + radius - 12, bottom_edge_y, right - radius + 12, bottom_edge_y), fill=(104, 98, 88, 235), width=10)
    draw.arc(
        (right - 2 * radius + 10, bottom - 2 * radius + 10, right - 12, bottom - 12),
        start=0,
        end=90,
        fill=(90, 84, 75, 240),
        width=12,
    )


def main() -> None:
    if not FONT_PATH.exists():
        raise SystemExit(f"找不到字体：{FONT_PATH}")

    background = vertical_gradient(CANVAS, CANVAS, (30, 38, 62), (11, 14, 24)).convert("RGBA")

    # 中心柔光，让复古键帽与彩色文字更醒目
    glow = Image.new("RGBA", (CANVAS, CANVAS), (0, 0, 0, 0))
    glow_draw = ImageDraw.Draw(glow)
    glow_draw.ellipse((120, 40, 904, 824), fill=(200, 205, 214, 42))
    glow_draw.ellipse((240, 420, 784, 904), fill=(56, 130, 246, 55))
    glow = glow.filter(ImageFilter.GaussianBlur(170))
    background.alpha_composite(glow)

    esc_font = ImageFont.truetype(str(FONT_PATH), 176)
    bottom_font = ImageFont.truetype(str(FONT_PATH), 176)

    # 下方彩色文字阴影
    shadow = Image.new("RGBA", (CANVAS, CANVAS), (0, 0, 0, 0))
    draw_colored_line(
        ImageDraw.Draw(shadow), BOTTOM_TEXT, ["#000000"] * len(BOTTOM_TEXT), bottom_font, 710
    )
    shadow = shadow.filter(ImageFilter.GaussianBlur(14))
    shadow.putalpha(shadow.getchannel("A").point(lambda a: int(a * 0.55)))
    background.alpha_composite(shadow, dest=(0, 12))

    # 复古实体 Esc 键帽
    draw_retro_keycap(background, esc_font)

    # 下方 `\"json\"`：两处 \" 同色，json 同色
    text_layer = Image.new("RGBA", (CANVAS, CANVAS), (0, 0, 0, 0))
    draw_colored_line(ImageDraw.Draw(text_layer), BOTTOM_TEXT, BOTTOM_COLORS, bottom_font, 710)
    background.alpha_composite(text_layer)

    # 圆角矩形裁切
    mask = Image.new("L", (CANVAS, CANVAS), 0)
    ImageDraw.Draw(mask).rounded_rectangle((20, 20, CANVAS - 20, CANVAS - 20), radius=200, fill=255)
    icon = Image.new("RGBA", (CANVAS, CANVAS), (0, 0, 0, 0))
    icon.paste(background, (0, 0), mask)

    # 细描边
    border = Image.new("RGBA", (CANVAS, CANVAS), (0, 0, 0, 0))
    ImageDraw.Draw(border).rounded_rectangle(
        (36, 36, CANVAS - 36, CANVAS - 36),
        radius=186,
        outline=(148, 163, 184, 110),
        width=10,
    )
    icon.alpha_composite(border)

    final = icon.resize((FINAL_SIZE, FINAL_SIZE), Image.Resampling.LANCZOS)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    final.save(OUTPUT, format="PNG", optimize=True)
    print(f"icon written: {OUTPUT} ({final.size[0]}x{final.size[1]})")


if __name__ == "__main__":
    main()
