"""Pure badge rendering - no display hardware needed.

Builds the 250x122 1-bit image (QR + text) from a BadgeConfig, including
custom QR module shapes and whole solid finder-eye shapes. Importable from the
CLI, the TUI, or tests without touching the e-paper driver.
"""

import json
import math
from dataclasses import asdict, dataclass, fields
from pathlib import Path

import qrcode
import qrcode.constants
from PIL import Image, ImageDraw, ImageFont
from qrcode.image.styledpil import StyledPilImage
from qrcode.image.styles.colormasks import SolidFillColorMask
from qrcode.image.styles.moduledrawers.pil import (
    CircleModuleDrawer,
    RoundedModuleDrawer,
    SquareModuleDrawer,
    StyledPilQRModuleDrawer,
)

EPD_W, EPD_H = 250, 122

DEFAULT_FONT_DIR = "/usr/share/fonts/truetype/dejavu"
DEFAULT_FONT_H1 = f"{DEFAULT_FONT_DIR}/DejaVuSans-Bold.ttf"
DEFAULT_FONT_H2 = f"{DEFAULT_FONT_DIR}/DejaVuSans-Bold.ttf"
DEFAULT_FONT_TEXT = f"{DEFAULT_FONT_DIR}/DejaVuSans-Bold.ttf"

DEFAULT_CONFIG_PATH = "config.json"

MODULE_SHAPES = [
    ("Square", "square"),
    ("Dots", "dots"),
    ("Rounded", "rounded"),
    ("Fluid", "fluid"),
]
FRAME_SHAPES = [
    ("Square", "square"),
    ("Rounded square", "rounded"),
    ("Circle", "circle"),
    ("Leaf", "leaf"),
]
DOT_SHAPES = [
    ("Square", "square"),
    ("Rounded square", "rounded"),
    ("Circle", "circle"),
    ("Leaf", "leaf"),
]
# (label, value) — value maps to qrcode.constants.ERROR_CORRECT_*
ERROR_CORRECTIONS = [
    ("L (~7%)", "L"),
    ("M (~15%)", "M"),
    ("Q (~25%)", "Q"),
    ("H (~30%)", "H"),
]

_EC_MAP = {
    "L": qrcode.constants.ERROR_CORRECT_L,
    "M": qrcode.constants.ERROR_CORRECT_M,
    "Q": qrcode.constants.ERROR_CORRECT_Q,
    "H": qrcode.constants.ERROR_CORRECT_H,
}

_VALID = {
    "module_shape": {v for _, v in MODULE_SHAPES},
    "outer_shape": {v for _, v in FRAME_SHAPES},
    "inner_shape": {v for _, v in DOT_SHAPES},
    "error_correction": {v for _, v in ERROR_CORRECTIONS},
}


@dataclass
class BadgeConfig:
    name: str = "Name"
    lastname: str = "Lastname"
    github: str = "@Github"
    contact: str = "contact-info"
    qr_data: str = "https://github.com/AugustGray/eink-badge-example"
    module_shape: str = "square"
    outer_shape: str = "square"
    inner_shape: str = "square"
    error_correction: str = "H"
    qr_size: int = 100
    font_h1: str = DEFAULT_FONT_H1
    size_h1: int = 18
    font_h2: str = DEFAULT_FONT_H2
    size_h2: int = 14
    font_text: str = DEFAULT_FONT_TEXT
    size_text: int = 10

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "BadgeConfig":
        known = {f.name for f in fields(cls)}
        cfg = cls(**{k: v for k, v in data.items() if k in known})
        for key, valid in _VALID.items():
            if getattr(cfg, key) not in valid:
                setattr(cfg, key, _DEFAULTS[key])
        return cfg


_DEFAULTS = {f.name: f.default for f in fields(BadgeConfig)}


def default_config() -> BadgeConfig:
    return BadgeConfig()


def load_config(path: str = DEFAULT_CONFIG_PATH) -> BadgeConfig:
    with open(path) as f:
        return BadgeConfig.from_dict(json.load(f))


def save_config(cfg: BadgeConfig, path: str = DEFAULT_CONFIG_PATH) -> None:
    Path(path).write_text(json.dumps(cfg.to_dict(), indent=2) + "\n")


# --------------------------------------------------------------------------
# Custom QR drawers
# --------------------------------------------------------------------------
def _leaf_polygon(x0, y0, x1, y1, n=80):
    """Almond/leaf silhouette, pointed at both ends."""
    w, h = x1 - x0, y1 - y0
    cy = (y0 + y1) / 2
    pts = [
        (x0 + w * t, cy - (h / 2) * math.sin(math.pi * t))
        for t in (i / n for i in range(n + 1))
    ]
    pts += [
        (x0 + w * t, cy + (h / 2) * math.sin(math.pi * t))
        for t in (i / n for i in range(n, -1, -1))
    ]
    return pts


class FluidModuleDrawer(StyledPilQRModuleDrawer):
    """Organic 'fluid' modules: a corner is rounded when the diagonal
    neighbour is empty (concave corner), else it stays a straight edge."""

    needs_neighbors = True

    def initialize(self, *args, **kwargs):
        super().initialize(*args, **kwargs)
        self.half = self.img.box_size // 2
        self.setup_tiles()

    def setup_tiles(self):
        mode, back, front = (
            self.img.mode,
            self.img.color_mask.back_color,
            self.img.paint_color,
        )
        h, f = self.half, 4  # supersample factor
        self.SQUARE = Image.new(mode, (h, h), front)
        fake = h * f
        base = Image.new(mode, (fake, fake), back)
        d = ImageDraw.Draw(base)
        d.ellipse([0, 0, fake * 2, fake * 2], fill=front)
        d.rectangle([fake, 0, fake, fake], fill=front)
        d.rectangle([0, fake, fake, fake], fill=front)
        nw = base.resize((h, h), Image.Resampling.LANCZOS)
        self.ROUND_NW = nw
        self.ROUND_SW = nw.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
        self.ROUND_NE = nw.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        self.ROUND_SE = nw.transpose(Image.Transpose.ROTATE_180)

    def drawrect(self, box, is_active):
        if not is_active:
            return
        x, y = box[0]
        half = self.half
        self.img._img.paste(self.ROUND_NW if not is_active.NW else self.SQUARE, (x, y))
        self.img._img.paste(self.ROUND_NE if not is_active.NE else self.SQUARE, (x + half, y))
        self.img._img.paste(self.ROUND_SW if not is_active.SW else self.SQUARE, (x, y + half))
        self.img._img.paste(self.ROUND_SE if not is_active.SE else self.SQUARE, (x + half, y + half))


class WholeEyeDrawer(StyledPilQRModuleDrawer):
    """Draws each finder pattern as a WHOLE solid shape: the outer frame as one
    solid ring and the inner dot as one solid shape, each chosen independently
    from {square, rounded, circle, leaf}."""

    def __init__(self, outer: str = "square", inner: str = "circle"):
        self.outer = outer
        self.inner = inner

    def initialize(self, *args, **kwargs):
        super().initialize(*args, **kwargs)
        self.imgDraw = ImageDraw.Draw(self.img._img)
        self._drawn = set()

    def drawrect(self, box, is_active):
        if not is_active:
            return
        img, bs = self.img, self.img.box_size
        row = box[0][1] // bs - img.border
        col = box[0][0] // bs - img.border
        size = img.width  # module count, not pixels
        if row < 7 and col < 7:
            r0, c0, eye = 0, 0, "TL"
        elif row < 7 and size - col <= 7:
            r0, c0, eye = 0, size - 7, "TR"
        elif size - row <= 7 and col < 7:
            r0, c0, eye = size - 7, 0, "BL"
        else:
            return
        if eye in self._drawn:
            return
        self._drawn.add(eye)

        off = img.border * bs
        fx0 = c0 * bs + off
        fy0 = r0 * bs + off
        frame = (fx0, fy0, fx0 + 7 * bs - 1, fy0 + 7 * bs - 1)
        hole = (fx0 + bs, fy0 + bs, fx0 + 6 * bs - 1, fy0 + 6 * bs - 1)
        dot = (fx0 + 2 * bs, fy0 + 2 * bs, fx0 + 5 * bs - 1, fy0 + 5 * bs - 1)
        front, back = self.img.paint_color, self.img.color_mask.back_color

        # frame ring: silhouette in the 7x7 area, then erase the 5x5 hole
        self._draw_shape(frame, self.outer, front)
        self._draw_shape(hole, self.outer, back)
        # inner dot: solid silhouette in the 3x3 area
        self._draw_shape(dot, self.inner, front)

    def _draw_shape(self, box, shape, fill):
        x0, y0, x1, y1 = box
        w = x1 - x0 + 1
        d = self.imgDraw
        if shape == "square":
            d.rectangle(box, fill=fill)
        elif shape == "rounded":
            d.rounded_rectangle(box, radius=max(1, int(w * 0.30)), fill=fill)
        elif shape == "circle":
            d.ellipse(box, fill=fill)
        elif shape == "leaf":
            d.polygon(_leaf_polygon(x0, y0, x1 + 1, y1 + 1), fill=fill)


_MODULE_DRAWERS = {
    "square": SquareModuleDrawer,
    "dots": CircleModuleDrawer,
    "rounded": RoundedModuleDrawer,
    "fluid": FluidModuleDrawer,
}


def make_styled_qr(cfg: BadgeConfig) -> Image.Image:
    """Return a 1-bit QR image (styled modules + whole-solid eyes)."""
    qr = qrcode.QRCode(
        version=1,
        error_correction=_EC_MAP.get(cfg.error_correction, qrcode.constants.ERROR_CORRECT_H),
        box_size=4,
        border=1,
    )
    qr.add_data(cfg.qr_data or "https://github.com/AugustGray/eink-badge-example")
    qr.make(fit=True)

    styled = qr.make_image(
        image_factory=StyledPilImage,
        color_mask=SolidFillColorMask(),
        module_drawer=_MODULE_DRAWERS[cfg.module_shape](),
        eye_drawer=WholeEyeDrawer(cfg.outer_shape, cfg.inner_shape),
    )
    # StyledPilImage is RGB; convert to crisp 1-bit for the e-ink panel.
    gray = styled.convert("L")
    size = int(cfg.qr_size)
    return gray.resize((size, size), Image.Resampling.LANCZOS).point(
        lambda p: 255 if p > 127 else 0, "1"
    )


def _load_font(path: str, size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    try:
        return ImageFont.truetype(path, size)
    except OSError:
        return ImageFont.load_default()


def render_badge(cfg: BadgeConfig) -> Image.Image:
    """Render the full badge (QR left, text right) as a 1-bit 250x122 image,
    rotated 180 to match the display orientation."""
    image = Image.new("1", (EPD_W, EPD_H), 255)
    draw = ImageDraw.Draw(image)

    # QR (left half)
    image.paste(make_styled_qr(cfg), (10, 10))

    # Separator + text (right half)
    line_x = 124
    draw.line([(line_x, 0), (line_x, EPD_H)], fill=0, width=2)
    text_x = line_x + 12
    font_h1 = _load_font(cfg.font_h1, cfg.size_h1)
    font_h2 = _load_font(cfg.font_h2, cfg.size_h2)
    font_text = _load_font(cfg.font_text, cfg.size_text)
    draw.text((text_x, 20), cfg.name, font=font_h1, fill=0)
    draw.text((text_x, 40), cfg.lastname, font=font_h1, fill=0)
    draw.text((text_x, 60), cfg.github, font=font_h2, fill=0)
    draw.text((text_x, 78), cfg.contact, font=font_text, fill=0)

    return image.rotate(180)
