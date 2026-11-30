"""Procedural castle art: one RGBA atlas per level theme.

Everything is drawn with Pillow, so the project ships no binary image
dependencies.  The atlas is a 1024x1024 grid of 128 px tiles.  Wall, floor,
ceiling, glass and water tiles are opaque (water is translucent); characters,
birds, apples and particles are alpha-cut sprites.

The three themes are deliberately distinct:
    rose  - Rose Cloister dawn, pink marble and gold
    star  - Starlit Clocktower, navy stone and brass
    candy - Sugared Mirror Lake, mint/lilac candy marble
"""

from __future__ import annotations

import math
import os
import random

from PIL import Image, ImageDraw, ImageFilter, ImageFont

TILE = 128
GRID = 8
ATLAS = TILE * GRID
ATLAS_VERSION = 25  #中文 图集版本，改美术后必须加一 English atlas version; bump it after art changes
ASSET_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "assets")


# ---------------------------------------------------------------------------
# colour helpers
# ---------------------------------------------------------------------------
def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def shade(c, k):
    return tuple(max(0, min(255, int(v * k))) for v in c)


def alpha(c, a):
    return (c[0], c[1], c[2], int(a))


def _font(size):
    for name in ("georgia.ttf", "constantia.ttf", "arial.ttf"):
        try:
            return ImageFont.truetype(os.path.join("C:/Windows/Fonts", name), size)
        except Exception:
            pass
    return ImageFont.load_default()


def _canvas(rgb=(0, 0, 0, 0), size=256):
    return Image.new("RGBA", (size, size), rgb)


def _down(img):
    return img.resize((TILE, TILE), Image.LANCZOS)


def _noise(draw, rng, size, count, colours):
    for _ in range(count):
        x, y = rng.randrange(size), rng.randrange(size)
        draw.point((x, y), fill=rng.choice(colours))


# ---------------------------------------------------------------------------
# large surfaces
# ---------------------------------------------------------------------------
def _wall_marble(theme, variant=0):
    size = 256
    base = theme["wall"] if variant == 0 else theme["wall2"]
    vein = theme["vein"]
    gold = theme["gold"]
    img = _canvas(base + (255,), size)
    d = ImageDraw.Draw(img)
    # soft marble clouds / veins
    rng = random.Random(theme["seed"] + 11 + variant)
    for _ in range(15):
        x = rng.uniform(0, size)
        pts = []
        for y in range(-10, size + 10, 10):
            x += rng.uniform(-8, 8)
            pts.append((x, y))
        d.line(pts, fill=mix(vein, base, rng.uniform(0.25, 0.55)) + (90,), width=rng.choice((1, 2)))
    # dressed stone courses
    for y in range(0, size, 64):
        d.line([(0, y), (size, y)], fill=shade(base, 0.84) + (255,), width=3)
        d.line([(0, y + 2), (size, y + 2)], fill=shade(base, 1.12) + (255,), width=1)
    for row, y in enumerate(range(0, size, 64)):
        off = 0 if row % 2 == 0 else 64
        for x in range(-64, size, 128):
            d.line([(x + off, y), (x + off, y + 64)], fill=shade(base, 0.86) + (255,), width=2)
            d.line([(x + off + 1, y + 3), (x + off + 1, y + 61)], fill=shade(base, 1.1) + (255,), width=1)
    # carved wainscot + gold rails
    d.rectangle([0, 194, size, 255], fill=shade(base, 0.76) + (255,))
    d.line([(0, 193), (size, 193)], fill=gold + (255,), width=4)
    d.line([(0, 252), (size, 252)], fill=shade(gold, 0.75) + (255,), width=3)
    for y in (208, 228):
        d.line([(0, y), (size, y)], fill=shade(base, 0.62) + (255,), width=1)
    # gold corner fillets
    for x in (18, 220):
        d.line([(x, 0), (x, 188)], fill=gold + (120,), width=2)
    # tiny rose boss
    cx, cy = 64, 116
    for r, c in ((21, theme["rose_dark"]), (15, theme["rose"]), (9, theme["rose_light"]), (4, gold)):
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=c + (255,), width=3)
    d.arc([cx - 22, cy - 22, cx + 22, cy + 22], 210, 330, fill=gold + (255,), width=2)
    _noise(d, rng, size, 600, [shade(base, 0.9) + (80,), shade(base, 1.08) + (80,)])
    return _down(img)


def _wall_star(theme, variant=0):
    size = 256
    base = theme["wall"] if variant == 0 else theme["wall2"]
    img = _canvas(base + (255,), size)
    d = ImageDraw.Draw(img)
    rng = random.Random(theme["seed"] + 23)
    # uneven night masonry
    for row, y in enumerate(range(0, size, 42)):
        off = (row * 21) % 42
        for x in range(-42, size, 84):
            xx = x + off
            col = shade(base, rng.uniform(0.78, 1.08))
            d.rectangle([xx + 2, y + 2, xx + 80, y + 38], fill=col + (255,))
            d.line([(xx + 3, y + 3), (xx + 79, y + 3)], fill=shade(col, 1.22) + (255,), width=1)
            d.line([(xx + 3, y + 37), (xx + 79, y + 37)], fill=shade(base, 0.66) + (255,), width=2)
    # brass horizontal band
    d.rectangle([0, 196, size, 215], fill=theme["gold"] + (255,))
    d.line([(0, 198), (size, 198)], fill=shade(theme["gold"], 1.35) + (255,), width=2)
    d.line([(0, 213), (size, 213)], fill=shade(theme["gold"], 0.56) + (255,), width=2)
    # constellation inlay
    pts = [(34, 54), (66, 38), (92, 62), (122, 44), (156, 70), (198, 52), (222, 88)]
    for i in range(len(pts) - 1):
        d.line([pts[i], pts[i + 1]], fill=mix(theme["vein"], theme["gold"], 0.35) + (150,), width=1)
    for x, y in pts:
        d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=theme["gold"] + (255,))
    # moon boss: a pale gilded medallion rather than a dark night disc
    d.ellipse([44, 98, 100, 154], fill=mix(base, theme["glass"], 0.30) + (255,), outline=theme["gold"] + (255,), width=3)
    d.ellipse([58, 104, 110, 156], fill=base + (255,))
    # pin stars
    for _ in range(40):
        x, y = rng.randrange(4, 252), rng.randrange(4, 188)
        r = rng.choice((1, 1, 2))
        d.rectangle([x, y, x + r, y + r], fill=theme["gold"] + (210,))
    return _down(img)


def _wall_candy(theme, variant=0):
    size = 256
    base = theme["wall"] if variant == 0 else theme["wall2"]
    accent = theme["vein"]
    img = _canvas(base + (255,), size)
    d = ImageDraw.Draw(img)
    # swirled candy marble
    rng = random.Random(theme["seed"] + 31 + variant)
    for i in range(9):
        y0 = i * 30 + rng.randint(-8, 8)
        pts = []
        for x in range(-10, size + 20, 14):
            pts.append((x, y0 + int(12 * math.sin(x / 38 + i))))
        d.line(pts, fill=mix(accent, base, rng.uniform(0.35, 0.65)) + (150,), width=rng.choice((4, 6, 9)))
    # glossy vertical panels
    for x in range(0, size, 64):
        d.line([(x + 2, 0), (x + 2, size)], fill=(255, 255, 255, 60), width=2)
        d.line([(x + 62, 0), (x + 62, size)], fill=shade(base, 0.82) + (255,), width=3)
    # pearl pilasters
    for x in (0, 224):
        d.rectangle([x, 0, x + 30, size], fill=mix(base, (255, 255, 255), 0.5) + (255,))
        for y in range(12, size, 26):
            d.ellipse([x + 9, y, x + 21, y + 12], fill=theme["gold"] + (255,))
    # ribbon border
    d.rectangle([0, 202, size, 215], fill=theme["gold"] + (255,))
    d.rectangle([0, 221, size, 226], fill=theme["rose"] + (255,))
    d.line([(0, 200), (size, 200)], fill=(255, 255, 255, 180), width=2)
    return _down(img)


def _floor_blocks(theme, four=False):
    """Plain square tiles with grout, bevels and a soft marble grain.

    The rose hall uses the classic two-colour pink / ivory checker; the two
    later halls use four closely related pastel tones so the floor reads as
    colour-blocked stone rather than a repeating picture.
    """
    size = 256
    base, trim = theme["floor"], theme["floor2"]
    if four:
        palette = [base, trim,
                   mix(base, theme["glass"], 0.14),
                   mix(trim, (255, 255, 255), 0.30)]
    else:
        palette = [base, trim]
    img = _canvas(shade(base, 0.82) + (255,), size)
    d = ImageDraw.Draw(img)
    for row, yy in enumerate(range(0, size, 64)):
        for col, xx in enumerate(range(0, size, 64)):
            if four:
                c = palette[(row + 2 * col) % 4]
            else:
                c = palette[(row + col) % 2]
            d.rectangle([xx + 3, yy + 3, xx + 60, yy + 60], fill=c + (255,))
            d.line([(xx + 4, yy + 4), (xx + 59, yy + 4)], fill=shade(c, 1.12) + (255,), width=2)
            d.line([(xx + 4, yy + 4), (xx + 4, yy + 59)], fill=shade(c, 1.12) + (255,), width=2)
            d.line([(xx + 4, yy + 58), (xx + 58, yy + 58)], fill=shade(c, 0.84) + (255,), width=2)
            d.line([(xx + 58, yy + 4), (xx + 58, yy + 58)], fill=shade(c, 0.88) + (255,), width=1)
    rng = random.Random(theme["seed"] + 40)
    _noise(d, rng, size, 420, [shade(base, 0.94) + (50,), shade(trim, 1.05) + (40,)])
    return _down(img)


def _floor_rose(theme):
    return _floor_blocks(theme, four=False)


def _floor_star(theme):
    return _floor_blocks(theme, four=True)


def _floor_mirror(theme):
    return _floor_blocks(theme, four=True)


def _ceiling_vault(theme, starry=False):
    size = 256
    base = theme["ceil"]
    img = _canvas(base + (255,), size)
    d = ImageDraw.Draw(img)
    rng = random.Random(theme["seed"] + 56)
    if starry:
        for _ in range(220):
            x, y = rng.randrange(size), rng.randrange(size)
            r = rng.choice((0, 0, 1, 1, 2))
            d.ellipse([x - r, y - r, x + r, y + r],
                      fill=rng.choice([mix(base, theme["gold"], 0.62) + (255,),
                                       mix(base, theme["glass"], 0.55) + (255,),
                                       shade(theme["gold"], 1.05) + (255,)]))
        d.ellipse([150, 20, 218, 88], fill=mix(base, theme["gold"], 0.55) + (255,))
        d.ellipse([158, 26, 226, 94], fill=base + (255,))
    else:
        for y in range(0, size + 1, 64):
            d.line([(0, y), (size, y)], fill=theme["gold"] + (150,), width=3)
        for x in range(0, size + 1, 64):
            d.line([(x, 0), (x, size)], fill=theme["gold"] + (150,), width=3)
        for yy in range(32, size, 64):
            for xx in range(32, size, 64):
                d.ellipse([xx - 7, yy - 7, xx + 7, yy + 7], fill=theme["glass"] + (255,))
                d.ellipse([xx - 3, yy - 3, xx + 3, yy + 3], fill=(255, 255, 255, 255))
        # rose trellis
        for yy in range(0, size, 64):
            for xx in range(0, size, 64):
                d.arc([xx + 8, yy + 8, xx + 56, yy + 56], 10, 170, fill=theme["rose"] + (80,), width=2)
    return _down(img)


def _glass(theme):
    size = 256
    img = _canvas((18, 18, 30, 255), size)
    d = ImageDraw.Draw(img)
    # pointed arch frame
    d.rectangle([24, 40, 232, 242], fill=theme["gold"] + (255,))
    d.polygon([(24, 78), (128, 6), (232, 78)], fill=theme["gold"] + (255,))
    d.rectangle([34, 52, 222, 234], fill=(20, 20, 40, 255))
    d.polygon([(34, 86), (128, 22), (222, 86)], fill=(20, 20, 40, 255))
    cols = 4
    for i in range(cols):
        x0 = 36 + i * 46
        col = mix(theme["glass"], (255, 255, 255), 0.12 + 0.08 * i)
        d.polygon([(x0, 88), (x0 + 22, 46), (x0 + 44, 88), (x0 + 44, 232), (x0, 232)], fill=col + (255,))
        d.line([(x0 + 22, 46), (x0 + 22, 232)], fill=(24, 22, 44, 255), width=3)
    for y in range(100, 232, 26):
        d.line([(36, y), (220, y)], fill=(24, 22, 44, 255), width=3)
    # rose roundel
    d.ellipse([84, 98, 172, 186], fill=theme["gold"] + (255,))
    for r, c in ((38, theme["rose_dark"]), (30, theme["rose"]), (22, theme["rose_light"]), (12, theme["glass"]), (5, (255, 255, 255))):
        d.ellipse([128 - r, 142 - r, 128 + r, 142 + r], fill=c + (255,))
    # bright leading highlights
    for x in (40, 216):
        d.line([(x, 80), (x, 234)], fill=(255, 246, 220, 255), width=2)
    return _down(img)


def _water(theme):
    size = 256
    img = _canvas((0, 0, 0, 0), size)
    d = ImageDraw.Draw(img)
    c = theme["water"]
    rim = theme["water_rim"]
    d.ellipse([4, 26, 252, 230], fill=alpha(rim, 170))
    d.ellipse([13, 35, 243, 221], fill=alpha(c, 210))
    d.ellipse([24, 48, 232, 208], fill=alpha(mix(c, (255, 255, 255), 0.2), 160))
    # ripples
    for i, r in enumerate((38, 64, 90)):
        d.arc([128 - r, 128 - r // 2 - 8, 128 + r, 128 + r // 2 + 8], 200, 340,
              fill=(255, 255, 255, 150 - i * 30), width=2)
    # highlight glints
    d.arc([54, 78, 128, 152], 205, 330, fill=(255, 255, 255, 230), width=4)
    d.arc([126, 92, 190, 156], 210, 320, fill=(255, 255, 255, 170), width=2)
    return _down(img)


def _trim(theme):
    size = 128
    img = _canvas(theme["gold"] + (255,), size)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, size, size], fill=theme["gold"] + (255,))
    d.line([(0, 6), (size, 6)], fill=shade(theme["gold"], 1.3) + (255,), width=4)
    d.line([(0, size - 8), (size, size - 8)], fill=shade(theme["gold"], 0.6) + (255,), width=5)
    for x in range(0, size, 16):
        d.line([(x, 16), (x + 8, 54), (x + 16, 16)], fill=shade(theme["gold"], 0.75) + (255,), width=2)
    return img


def _carpet(theme):
    size = 128
    img = _canvas(theme["rose_dark"] + (255,), size)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, size, size], fill=theme["rose_dark"] + (255,))
    d.rectangle([8, 0, size - 8, size], fill=theme["rose"] + (255,))
    d.rectangle([18, 0, size - 18, size], fill=theme["rose_dark"] + (255,))
    d.rectangle([26, 0, size - 26, size], fill=theme["rose"] + (255,))
    for y in range(8, size, 20):
        d.ellipse([60, y, 68, y + 8], fill=theme["gold"] + (255,))
    d.line([(0, 6), (size, 6)], fill=theme["gold"] + (255,), width=3)
    d.line([(0, size - 6), (size, size - 6)], fill=theme["gold"] + (255,), width=3)
    return img


def _column(theme):
    size = 128
    img = _canvas(theme["column"] + (255,), size)
    d = ImageDraw.Draw(img)
    for x in range(8, size, 18):
        d.line([(x, 0), (x, size)], fill=shade(theme["column"], 0.84) + (255,), width=2)
        d.line([(x + 2, 0), (x + 2, size)], fill=shade(theme["column"], 1.1) + (150,), width=1)
    d.rectangle([0, 0, size, 12], fill=theme["gold"] + (255,))
    d.rectangle([0, size - 14, size, size], fill=theme["gold"] + (255,))
    d.line([(0, 12), (size, 12)], fill=(255, 255, 255, 100), width=2)
    return img


# ---------------------------------------------------------------------------
# sprites
# ---------------------------------------------------------------------------
def _worm_body(theme):
    S = 256
    img = _canvas((0, 0, 0, 0), S)
    d = ImageDraw.Draw(img)
    cream = theme["worm"]
    pink = theme["worm2"]
    # rounded body with ring stripes
    for i, (x0, y0, x1, y1) in enumerate(((55, 82, 201, 234), (46, 106, 210, 246))):
        d.ellipse([x0, y0, x1, y1], fill=cream + (255,))
    for k in range(4):
        y = 108 + k * 27
        d.arc([52, y - 10, 202, y + 18], 200, 340, fill=pink + (255,), width=5)
    # warm highlight (never white, so the worm keeps its colour)
    d.arc([64, 88, 190, 218], 195, 315, fill=shade(cream, 1.12) + (200,), width=8)
    d.arc([55, 82, 201, 234], 0, 360, fill=shade(pink, 0.8) + (255,), width=3)
    return _down(img)


def _worm_head(theme):
    S = 256
    img = _canvas((0, 0, 0, 0), S)
    d = ImageDraw.Draw(img)
    cream = theme["worm"]
    pink = theme["worm2"]
    # A plain, small round head: no eyes, mouth, blush or antennae.  The inner
    # disc is a lighter tint of the same lavender, never white.
    d.ellipse([56, 56, 200, 200], fill=cream + (255,))
    d.ellipse([68, 68, 188, 188], fill=shade(cream, 1.06) + (255,))
    # soft highlight and a deep plum outline keep it readable at a distance
    d.arc([86, 86, 170, 170], 200, 320, fill=shade(cream, 1.16) + (210,), width=7)
    d.arc([56, 56, 200, 200], 0, 360, fill=shade(pink, 0.85) + (255,), width=3)
    return _down(img)


def _bird(theme, frame=0):
    S = 256
    img = _canvas((0, 0, 0, 0), S)
    d = ImageDraw.Draw(img)
    body = theme["bird"]
    wing = theme["bird2"]
    gold = theme["gold"]
    lift = (-22, 8, 34)[frame % 3]
    # tail
    d.polygon([(68, 150), (24, 116), (38, 170)], fill=wing + (255,))
    d.polygon([(68, 150), (20, 174), (54, 188)], fill=shade(wing, 0.8) + (255,))
    # wings
    d.polygon([(92, 116), (120, 34 + lift), (146, 118)], fill=wing + (255,))
    d.polygon([(146, 116), (194, 46 + lift), (198, 140)], fill=wing + (255,))
    d.line([(122, 112), (122, 42 + lift)], fill=shade(wing, 1.2) + (255,), width=3)
    # body
    d.ellipse([70, 92, 204, 218], fill=body + (255,))
    d.ellipse([88, 108, 186, 200], fill=shade(body, 1.08) + (255,))
    # head
    d.ellipse([124, 46, 206, 126], fill=body + (255,))
    # beak
    d.polygon([(196, 78), (244, 92), (196, 106)], fill=gold + (255,))
    # eye
    d.ellipse([168, 70, 190, 94], fill=(255, 255, 255, 255))
    d.ellipse([174, 76, 187, 90], fill=theme["eye"] + (255,))
    d.ellipse([179, 79, 184, 84], fill=(255, 255, 255, 255))
    # little crown
    d.polygon([(150, 48), (156, 28), (166, 42), (178, 20), (188, 44), (200, 30), (200, 50)], fill=gold + (255,))
    # feet
    d.line([(120, 204), (112, 230)], fill=gold + (255,), width=4)
    d.line([(158, 206), (168, 230)], fill=gold + (255,), width=4)
    # outline
    d.arc([70, 92, 204, 218], 0, 360, fill=shade(body, 0.7) + (255,), width=2)
    return _down(img)


def _apple(gold=False, theme=None):
    """A softly shaded apple with a dimpled top, stem, leaf and specular."""
    S = 256
    img = _canvas((0, 0, 0, 0), S)

    # Body silhouette: a broad apple built from overlapping lobes, with a
    # notch at the stalk and a small hollow underneath.  A blurred mask gives
    # the sprite an anti-aliased edge at the 128 px atlas size.
    mask = Image.new("L", (S, S), 0)
    md = ImageDraw.Draw(mask)
    md.ellipse([30, 68, 226, 238], fill=255)
    md.ellipse([46, 52, 210, 190], fill=255)
    md.ellipse([58, 58, 142, 158], fill=255)
    md.ellipse([114, 58, 198, 158], fill=255)
    md.ellipse([101, 37, 155, 79], fill=0)
    md.ellipse([108, 232, 148, 262], fill=0)
    mask = mask.filter(ImageFilter.GaussianBlur(1.5))

    # Vertical colour ramp: lit red at the shoulders, deep red underneath.
    top = (255, 224, 132) if gold else (255, 118, 126)
    deep = (176, 104, 14) if gold else (150, 18, 45)
    grad = Image.new("RGBA", (S, S))
    gd = ImageDraw.Draw(grad)
    for y in range(S):
        t = max(0.0, min(1.0, (y - 42.0) / 196.0))
        c = mix(top, deep, t ** 0.86)
        gd.line([(0, y), (S, y)], fill=c + (255,))
    body = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    body.paste(grad, (0, 0), mask)

    def overlay(draw_fn, blur):
        layer = _canvas((0, 0, 0, 0), S)
        draw_fn(ImageDraw.Draw(layer))
        layer = layer.filter(ImageFilter.GaussianBlur(blur))
        layer = Image.composite(layer, _canvas((0, 0, 0, 0), S), mask)
        body.alpha_composite(layer)

    # Form shadow on the right and underside, then a broad warm bounce on
    # the upper-left and a tight specular dot.
    overlay(lambda d: d.ellipse([142, 66, 256, 256],
                               fill=(82, 8, 22, 120)), 30)
    overlay(lambda d: d.ellipse([48, 70, 138, 178],
                               fill=(255, 226, 196, 88)), 22)
    overlay(lambda d: d.ellipse([72, 94, 108, 138],
                               fill=(255, 255, 255, 190)), 7)
    overlay(lambda d: d.ellipse([83, 104, 94, 118],
                               fill=(255, 255, 255, 235)), 2)

    d = ImageDraw.Draw(img)
    img.alpha_composite(body)

    # Stalk hollow, curved stalk and a pointed leaf.
    d.ellipse([115, 47, 143, 69], fill=(86, 44, 25, 255))
    d.line([(128, 60), (130, 38), (136, 20)], fill=(86, 52, 28, 255),
           width=8, joint="curve")
    d.line([(129, 58), (131, 38), (137, 22)], fill=(146, 94, 52, 255),
           width=3, joint="curve")

    def quad(p0, p1, p2, n=14):
        pts = []
        for k in range(n + 1):
            t = k / n
            pts.append(((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0],
                        (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]))
        return pts

    leaf = quad((134, 44), (160, 8), (205, 24)) + quad((205, 24), (180, 56), (142, 50))
    d.polygon(leaf, fill=(106, 174, 88, 255))
    d.line(quad((141, 47), (171, 30), (201, 27)), fill=(58, 126, 62, 255), width=3)
    d.line(quad((146, 42), (170, 23), (197, 23)), fill=(190, 230, 160, 190), width=2)

    # A tiny warm sparkle keeps the gold apple readable in a dark corridor.
    if gold:
        d.line([(196, 84), (196, 104)], fill=(255, 255, 238, 220), width=2)
        d.line([(186, 94), (206, 94)], fill=(255, 255, 238, 220), width=2)
    return _down(img)


def _petal(theme, colour=None):
    S = 128
    img = _canvas((0, 0, 0, 0), S)
    d = ImageDraw.Draw(img)
    c = colour or theme["rose_light"]
    d.ellipse([34, 12, 94, 116], fill=c + (235,))
    d.arc([38, 20, 90, 108], 200, 330, fill=(255, 255, 255, 150), width=3)
    d.line([(64, 18), (64, 54)], fill=shade(c, 0.75) + (160,), width=2)
    return img


def _glow(theme, colour=None):
    S = 128
    img = _canvas((0, 0, 0, 0), S)
    d = ImageDraw.Draw(img)
    c = colour or theme["glass"]
    for r, a in ((60, 20), (52, 35), (42, 55), (30, 90), (18, 150), (8, 220)):
        d.ellipse([64 - r, 64 - r, 64 + r, 64 + r], fill=c + (a,))
    return img


def _shadow(theme):
    S = 128
    img = _canvas((0, 0, 0, 0), S)
    d = ImageDraw.Draw(img)
    for r, a in ((58, 30), (46, 50), (32, 80)):
        d.ellipse([64 - r, 42 - r // 3, 64 + r, 86 + r // 3], fill=(10, 8, 18, a))
    return img


def _sconce(theme):
    S = 128
    img = _canvas((0, 0, 0, 0), S)
    d = ImageDraw.Draw(img)
    gold = theme["gold"]
    d.rectangle([54, 74, 74, 120], fill=gold + (255,))
    d.ellipse([42, 60, 86, 100], fill=shade(gold, 0.8) + (255,))
    d.rectangle([58, 40, 70, 76], fill=(250, 244, 226, 255))
    d.ellipse([54, 18, 74, 52], fill=(255, 189, 98, 255))
    d.ellipse([60, 26, 68, 48], fill=(255, 249, 204, 255))
    d.arc([38, 54, 90, 112], 0, 360, fill=shade(gold, 1.3) + (255,), width=2)
    return img


def _banner(theme, finish=False):
    """A perfectly symmetric heraldic plaque.

    No lettering is used: a wall sign can be seen from either side of a
    quad, so a rotationally symmetric crest stays readable in every view.
    """
    S = 256
    img = _canvas((0, 0, 0, 0), S)
    d = ImageDraw.Draw(img)
    gold = theme["gold"]
    cream = (255, 246, 222, 255)
    d.rounded_rectangle([22, 16, 234, 240], radius=22, fill=gold + (255,))
    d.rounded_rectangle([36, 30, 220, 226], radius=16,
                        fill=theme["rose_dark"] + (255,))
    d.rounded_rectangle([44, 38, 212, 218], radius=11,
                        outline=cream, width=3)
    for x, y in ((24, 18), (232, 18), (24, 238), (232, 238)):
        d.ellipse([x - 8, y - 8, x + 8, y + 8], fill=gold + (255,),
                  outline=cream, width=2)
    if finish:
        # An eight-point compass star: invariant under the 90-degree UV
        # rotation of a Z-facing quad, and still a bright target crest.
        pts = []
        for k in range(16):
            ang = -math.pi / 2 + k * math.pi / 8
            rr = 60 if k % 4 == 0 else (36 if k % 2 == 0 else 22)
            pts.append((128 + rr * math.cos(ang), 128 + rr * math.sin(ang)))
        d.polygon(pts, fill=cream, outline=gold + (255,))
    else:
        # A rose medallion marks the home gate, calmer than the star crest.
        cx, cy = 128, 128
        for r, c in ((70, gold), (60, theme["rose"]), (48, theme["rose_light"]),
                     (34, theme["rose"]), (20, theme["rose_dark"]),
                     (8, (255, 255, 255))):
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=c + (255,))
        for ang in range(0, 360, 45):
            a = math.radians(ang)
            px, py = cx + 49 * math.cos(a), cy + 49 * math.sin(a)
            d.ellipse([px - 5, py - 5, px + 5, py + 5], fill=cream)
    return img


def _rose_bloom(theme):
    """A small open rose used to dress the start arbour.

    Petals are pointed teardrops in three overlapping rings, so the sprite
    still reads as a flower (not a pink dot) at gameplay distance.
    """
    S = 256
    img = _canvas((0, 0, 0, 0), S)
    d = ImageDraw.Draw(img)
    cx = cy = 128

    def petal(ang, r0, r1, wd, col, edge):
        dx, dy = math.cos(ang), math.sin(ang)
        nx, ny = -dy, dx
        mid = r0 + (r1 - r0) * 0.58
        pts = [
            (cx + dx * r0, cy + dy * r0),
            (cx + dx * mid + nx * wd, cy + dy * mid + ny * wd),
            (cx + dx * r1, cy + dy * r1),
            (cx + dx * mid - nx * wd, cy + dy * mid - ny * wd),
        ]
        d.polygon(pts, fill=col + (255,), outline=edge + (255,))

    leaf = (108, 140, 96)
    for sgn in (-1, 1):
        d.polygon([(cx - 26 * sgn, cy + 40), (cx - 96 * sgn, cy + 84),
                   (cx - 34 * sgn, cy + 92), (cx - 6 * sgn, cy + 62)],
                  fill=shade(leaf, 0.92) + (255,), outline=shade(leaf, 0.65) + (255,))

    dark = shade(theme["rose_dark"], 0.88)
    for k in range(8):
        petal(k * math.tau / 8 + math.pi / 8, 18, 96, 25, dark, shade(dark, 0.72))
    for k in range(8):
        petal(k * math.tau / 8, 12, 66, 22, theme["rose"], shade(dark, 0.80))
    for k in range(6):
        petal(k * math.tau / 6 + 0.3, 8, 38, 15, theme["rose_light"],
              shade(theme["rose"], 0.80))
    d.ellipse([cx - 17, cy - 17, cx + 17, cy + 17],
              fill=theme["rose_light"] + (255,), outline=shade(theme["rose"], 0.8) + (255,))
    d.ellipse([cx - 8, cy - 8, cx + 8, cy + 8], fill=theme["gold"] + (255,))
    for k in range(6):
        a = k * math.tau / 6
        px, py = cx + 11 * math.cos(a), cy + 11 * math.sin(a)
        d.ellipse([px - 2.6, py - 2.6, px + 2.6, py + 2.6], fill=(255, 246, 214, 255))
    d.arc([cx - 74, cy - 74, cx + 74, cy + 74], 196, 300,
          fill=(255, 240, 236, 210), width=6)
    return _down(img)


def _sigil(theme, finish=False):
    S = 128
    img = _canvas((0, 0, 0, 0), S)
    d = ImageDraw.Draw(img)
    c = theme["gold"] if not finish else theme["glass"]
    d.ellipse([6, 6, 122, 122], outline=c + (220,), width=3)
    d.ellipse([18, 18, 110, 110], outline=theme["rose"] + (180,), width=2)
    for k in range(8):
        ang = k * math.pi / 4
        x, y = 64 + 44 * math.cos(ang), 64 + 44 * math.sin(ang)
        d.ellipse([x - 4, y - 4, x + 4, y + 4], fill=c + (230,))
    if finish:
        d.polygon([(64, 22), (78, 54), (110, 64), (78, 74), (64, 106), (50, 74), (18, 64), (50, 54)], fill=c + (230,))
    else:
        for r, cc in ((26, theme["rose"]), (18, theme["rose_light"]), (9, c)):
            d.ellipse([64 - r, 64 - r, 64 + r, 64 + r], fill=cc + (220,))
    return img


def _star(colour):
    S = 128
    img = _canvas((0, 0, 0, 0), S)
    d = ImageDraw.Draw(img)
    pts = []
    for i in range(10):
        ang = -math.pi / 2 + i * math.pi / 5
        r = 58 if i % 2 == 0 else 22
        pts.append((64 + r * math.cos(ang), 64 + r * math.sin(ang)))
    d.polygon(pts, fill=colour + (255,))
    d.ellipse([54, 54, 74, 74], fill=(255, 255, 255, 255))
    return img


# ---------------------------------------------------------------------------
# themes and atlas
# ---------------------------------------------------------------------------
THEMES = [
    {
        "key": "rose", "name": "I", "title": "Rose Cloister", "subtitle": "Dawn in the castle garden",
        "seed": 101,
        "wall": (240, 190, 196), "wall2": (250, 212, 216), "vein": (188, 124, 148),
        "floor": (244, 224, 226), "floor2": (222, 158, 184), "ceil": (246, 224, 228),
        "column": (250, 234, 232), "gold": (226, 170, 82), "glass": (255, 196, 212),
        "rose": (233, 104, 142), "rose_dark": (160, 54, 92), "rose_light": (255, 174, 194),
        "pad": (255, 196, 206), "water": (86, 176, 204), "water_rim": (188, 236, 242),
        "worm": (162, 118, 206), "worm2": (82, 46, 124), "eye": (78, 62, 96),
        "bird": (255, 248, 236), "bird2": (236, 182, 202),
        "fog": (245, 212, 218), "sky": (255, 226, 218), "light": (0.55, 0.78, -0.30),
    },
    {
        "key": "star", "name": "II", "title": "Starlit Clocktower", "subtitle": "Gilded gears and constellations",
        "seed": 202,
        "wall": (208, 218, 240), "wall2": (238, 232, 242), "vein": (150, 164, 200),
        "floor": (232, 240, 250), "floor2": (188, 204, 236), "ceil": (248, 246, 252),
        "column": (250, 248, 244), "gold": (220, 180, 108), "glass": (144, 176, 238),
        "rose": (150, 138, 212), "rose_dark": (104, 94, 168), "rose_light": (214, 208, 246),
        "pad": (172, 190, 230), "water": (130, 190, 232), "water_rim": (235, 246, 255),
        "worm": (162, 118, 206), "worm2": (82, 46, 124), "eye": (72, 60, 110),
        "bird": (255, 252, 248), "bird2": (170, 184, 226),
        "fog": (234, 240, 250), "sky": (248, 250, 255), "light": (0.42, 0.68, 0.48),
    },
    {
        "key": "candy", "name": "III", "title": "Sugared Mirror Lake", "subtitle": "Pearl light on a glassy hall",
        "seed": 303,
        "wall": (202, 230, 226), "wall2": (236, 214, 246), "vein": (154, 194, 206),
        "floor": (226, 242, 248), "floor2": (168, 206, 234), "ceil": (248, 238, 250),
        "column": (252, 246, 252), "gold": (236, 184, 104), "glass": (255, 226, 148),
        "rose": (236, 142, 184), "rose_dark": (176, 92, 154), "rose_light": (255, 204, 224),
        "pad": (154, 220, 240), "water": (104, 208, 238), "water_rim": (255, 248, 218),
        "worm": (162, 118, 206), "worm2": (82, 46, 124), "eye": (84, 66, 100),
        "bird": (255, 252, 240), "bird2": (200, 226, 255),
        "fog": (238, 230, 250), "sky": (255, 244, 230), "light": (0.30, 0.86, -0.42),
    },
]


class Atlas:
    """RGBA atlas plus a name -> tile rectangle lookup."""

    def __init__(self, theme):
        self.theme = theme
        self.image = Image.new("RGBA", (ATLAS, ATLAS), (0, 0, 0, 0))
        self.rects = {}
        self.slots = {}
        self.names = []
        self._slot = 0
        self._build()
        self.rgba = None

    def _add(self, name, img, force_size=TILE):
        if img.size != (force_size, force_size):
            img = img.resize((force_size, force_size), Image.LANCZOS)
        if img.mode != "RGBA":
            img = img.convert("RGBA")
        idx = self._slot  #中文 按顺序把每张 128px 贴图放进图集 English pack each 128 px tile into the atlas in order
        self._slot += 1
        x = (idx % GRID) * TILE
        y = (idx // GRID) * TILE
        self.image.paste(img, (x, y))
        pad = 1.0 / ATLAS
        self.rects[name] = (x / ATLAS + pad, y / ATLAS + pad,
                            (x + TILE) / ATLAS - pad, (y + TILE) / ATLAS - pad)
        self.slots[name] = idx
        self.names.append(name)
        return idx

    def _build(self):
        t = self.theme
        self._add("wall", _wall_marble(t, 0) if t["key"] != "star" else _wall_star(t))
        self._add("wall2", _wall_marble(t, 1) if t["key"] != "star" else _wall_star(t, 1))
        if t["key"] == "rose":
            floor = _floor_rose(t)
        elif t["key"] == "star":
            floor = _floor_star(t)
        else:
            floor = _floor_mirror(t)
        self._add("floor", floor)
        self._add("ceiling", _ceiling_vault(t, starry=(t["key"] == "star")))
        self._add("glass", _glass(t))
        self._add("gold", _trim(t))
        self._add("water", _water(t))
        self._add("carpet", _carpet(t))
        self._add("column", _column(t))
        self._add("sconce", _sconce(t))
        self._add("start_banner", _banner(t, False))
        self._add("finish_banner", _banner(t, True))
        self._add("worm_body", _worm_body(t))
        self._add("worm_head", _worm_head(t))
        self._add("bird0", _bird(t, 0))
        self._add("bird1", _bird(t, 1))
        self._add("bird2", _bird(t, 2))
        self._add("apple", _apple(False))
        self._add("gold_apple", _apple(True))
        self._add("petal", _petal(t))
        self._add("petal_white", _petal(t, (255, 248, 236)))
        self._add("glow", _glow(t))
        self._add("shadow", _shadow(t))
        self._add("star", _star(t["gold"]))
        self._add("star_white", _star((255, 248, 230)))
        self._add("sigil_start", _sigil(t, False))
        self._add("sigil_finish", _sigil(t, True))
        # solid colours for particles / glows (kept as 2x2 blocks but a full tile is simpler)
        for name, col in (("white", (255, 255, 255)), ("black", (12, 10, 22)),
                          ("rose", t["rose"]), ("gold", t["gold"]),
                          ("glass", t["glass"]), ("water", t["water"])):
            self._add("solid_" + name, Image.new("RGBA", (TILE, TILE), col + (255,)))
        self._add("rose_bloom", _rose_bloom(t))
        self.image = self.image.filter(ImageFilter.SMOOTH)

    def rect(self, name):
        return self.rects[name]

    def tile(self, name):
        r = self.rects[name]
        x0, y0 = int(r[0] * ATLAS), int(r[1] * ATLAS)
        return self.image.crop((x0, y0, x0 + TILE, y0 + TILE))

    def save(self, path):
        self.image.save(path)


def build_atlas(theme, force=False):
    os.makedirs(ASSET_DIR, exist_ok=True)
    key = theme["key"]
    path = os.path.join(ASSET_DIR, f"atlas_{key}_v{ATLAS_VERSION}.png")
    if os.path.exists(path) and not force:
        img = Image.open(path).convert("RGBA")  #中文 优先读取缓存图集，避免每次启动重画 English load the cached atlas first to avoid redrawing every launch
        atlas = Atlas.__new__(Atlas)
        atlas.theme = theme
        atlas.image = img
        atlas.rects = {}
        atlas.slots = {}
        atlas.names = []
        # rebuild rectangle table from the known slot order
        names = ["wall", "wall2", "floor", "ceiling", "glass", "gold", "water", "carpet",
                 "column", "sconce", "start_banner", "finish_banner", "worm_body", "worm_head",
                 "bird0", "bird1", "bird2", "apple", "gold_apple", "petal", "petal_white",
                 "glow", "shadow", "star", "star_white", "sigil_start", "sigil_finish",
                 "solid_white", "solid_black", "solid_rose", "solid_gold", "solid_glass",
                 "solid_water", "rose_bloom"]
        for idx, name in enumerate(names):
            x = (idx % GRID) * TILE
            y = (idx // GRID) * TILE
            atlas.rects[name] = (x / ATLAS, y / ATLAS, (x + TILE) / ATLAS, (y + TILE) / ATLAS)
            atlas.slots[name] = idx
            atlas.names.append(name)
    else:
        atlas = Atlas(theme)
        atlas.save(path)
    import numpy as _np
    atlas.rgba = _np.array(atlas.image, dtype=_np.uint8)  #中文 转成 NumPy RGBA 数组供光栅化采样 English convert to a NumPy RGBA array for raster sampling
    atlas.rects_by_index = [atlas.rects[n] for n in atlas.names]
    return atlas


def rect_pixels(atlas, name):
    r = atlas.rects[name]
    return (int(r[0] * ATLAS), int(r[1] * ATLAS), int(r[2] * ATLAS), int(r[3] * ATLAS))
