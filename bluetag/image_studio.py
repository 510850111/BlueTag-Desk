# SPDX-License-Identifier: MIT
# AI-generated code — see AI_GENERATED.md.
"""Image preparation, tri-colour quantisation and the text-card renderer.

The functions in this module are deliberately independent of Bluetooth.  They
turn arbitrary user content into an 800 x 480 array of ink indices, which is
the only thing the device-facing code needs to encode.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Literal

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

SCREEN_WIDTH = 800
SCREEN_HEIGHT = 480

# Index values are internal to this program.  protocol.py maps them to the
# device's bit planes; changing this order must not change that mapping.
INK_BLACK = 0
INK_WHITE = 1
INK_RED = 2

# Approximate screen appearance.  These are for the on-screen preview and for
# perceptual colour matching, not RGB values sent to the display.
PALETTE_RGB = np.array(
    [
        [25, 26, 24],      # ink black
        [246, 243, 235],   # paper white
        [180, 44, 36],     # red ink
    ],
    dtype=np.uint8,
)

FitMode = Literal["contain", "cover", "stretch"]


@dataclass
class QuantizedImage:
    """Processed content for one screen refresh."""

    indices: np.ndarray                 # uint8 (480, 800), values INK_*
    preview: Image.Image                # RGB preview using PALETTE_RGB
    fitted_source: Image.Image          # RGB source after rotate/fit, 800x480
    description: str = ""

    @property
    def width(self) -> int:
        return int(self.indices.shape[1])

    @property
    def height(self) -> int:
        return int(self.indices.shape[0])


def _srgb_to_lab(rgb: np.ndarray) -> np.ndarray:
    """Convert uint8 sRGB pixels to CIE L*a*b* (D65)."""
    c = rgb.astype(np.float32) / 255.0
    linear = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    matrix = np.array(
        [
            [0.4124564, 0.3575761, 0.1804375],
            [0.2126729, 0.7151522, 0.0721750],
            [0.0193339, 0.1191920, 0.9503041],
        ],
        dtype=np.float32,
    )
    xyz = linear @ matrix.T
    xyz /= np.array([0.95047, 1.00000, 1.08883], dtype=np.float32)
    delta = 6.0 / 29.0
    f = np.where(xyz > delta**3, np.cbrt(xyz), xyz / (3 * delta**2) + 4.0 / 29.0)
    lab = np.empty_like(f)
    lab[..., 0] = 116.0 * f[..., 1] - 16.0
    lab[..., 1] = 500.0 * (f[..., 0] - f[..., 1])
    lab[..., 2] = 200.0 * (f[..., 1] - f[..., 2])
    return lab


_PALETTE_LAB = _srgb_to_lab(PALETTE_RGB)


def _lab_to_feature_rgb(lab: np.ndarray) -> np.ndarray:
    """Encode Lab into an RGB image so Pillow can do error diffusion in C.

    Euclidean distance in the three encoded channels equals Euclidean Lab
    distance (up to a common scale for L), which gives a much better tri-colour
    conversion than naïvely matching the sRGB bytes.
    """
    out = np.empty(lab.shape, dtype=np.uint8)
    out[..., 0] = np.clip(np.rint(lab[..., 0] * 2.55), 0, 255)
    out[..., 1] = np.clip(np.rint(lab[..., 1] + 128.0), 0, 255)
    out[..., 2] = np.clip(np.rint(lab[..., 2] + 128.0), 0, 255)
    return out


def _palette_feature(red_sensitivity: float) -> tuple[int, int, int, int, int, int, int, int, int]:
    """Palette in feature space; sensitivity makes red ink accept more pinks."""
    s = float(np.clip(red_sensitivity, 0.0, 1.0))
    lab = _PALETTE_LAB.copy()
    # Lower chroma required to match red at higher sensitivity, while keeping
    # pure red well inside the red cell.  Lightness is not changed.
    lab[INK_RED, 1] *= 1.24 - 0.50 * s
    lab[INK_RED, 2] *= 1.24 - 0.50 * s
    return tuple(int(v) for v in _lab_to_feature_rgb(lab).reshape(-1))


def _nearest_indices(lab: np.ndarray, red_sensitivity: float) -> np.ndarray:
    """Non-dithered nearest-ink classification (vectorised)."""
    s = float(np.clip(red_sensitivity, 0.0, 1.0))
    palette = _PALETTE_LAB.copy()
    palette[INK_RED, 1] *= 1.24 - 0.50 * s
    palette[INK_RED, 2] *= 1.24 - 0.50 * s
    # (H, W, 1, 3) vs (3, 3) -> (H, W, 3)
    diff = lab[:, :, None, :] - palette[None, None, :, :]
    dist2 = np.sum(diff * diff, axis=-1)
    return np.argmin(dist2, axis=-1).astype(np.uint8)


def _dither_indices(lab: np.ndarray, red_sensitivity: float, amount: float = 1.0) -> np.ndarray:
    """Pillow's C implementation of Floyd–Steinberg error diffusion in Lab."""
    feat = Image.fromarray(_lab_to_feature_rgb(lab), "RGB")
    palette_image = Image.new("P", (1, 1))
    entries = list(_palette_feature(red_sensitivity))
    black_feature = entries[0:3]
    palette_image.putpalette(entries + black_feature * 84 + black_feature[:3])
    quant = feat.quantize(palette=palette_image, dither=Image.Dither.FLOYDSTEINBERG)
    indices = np.asarray(quant, dtype=np.uint8).copy()
    # Pillow searches the full 256-entry colour table.  Unused entries are
    # duplicates of ink black, so fold their indices back onto INK_BLACK.
    indices[indices > INK_RED] = INK_BLACK
    if amount < 0.999:
        # Blend dithered and crisp classifications.  This is used by the UI's
        # "dither strength" slider: 0 = clean, 1 = full diffusion.
        crisp = _nearest_indices(lab, red_sensitivity)
        rng = np.random.default_rng(0)
        take = rng.random(indices.shape) < amount
        indices = np.where(take, indices, crisp).astype(np.uint8)
    return indices


def _indices_to_preview(indices: np.ndarray) -> Image.Image:
    return Image.fromarray(PALETTE_RGB[indices], "RGB")


def prepare_image(
    image: Image.Image,
    *,
    rotation: int = 0,
    fit: FitMode = "contain",
    dither: bool = True,
    dither_strength: float = 1.0,
    red_sensitivity: float = 0.5,
    brightness: float = 0.0,
    contrast: float = 0.0,
    description: str = "",
) -> QuantizedImage:
    """Rotate/fit an image to the panel then map it to black, white and red."""
    if fit not in ("contain", "cover", "stretch"):
        raise ValueError(f"unknown fit mode: {fit}")
    img = ImageOps.exif_transpose(image).convert("RGB")
    rotation = int(rotation) % 360
    if rotation:
        # Positive UI rotation means clockwise.
        img = img.rotate(-rotation, expand=True)
    if fit == "contain":
        img.thumbnail((SCREEN_WIDTH, SCREEN_HEIGHT), Image.Resampling.LANCZOS)
        canvas = Image.new("RGB", (SCREEN_WIDTH, SCREEN_HEIGHT), (246, 243, 235))
        x = (SCREEN_WIDTH - img.width) // 2
        y = (SCREEN_HEIGHT - img.height) // 2
        canvas.paste(img, (x, y))
        fitted = canvas
    elif fit == "cover":
        fitted = ImageOps.fit(
            img,
            (SCREEN_WIDTH, SCREEN_HEIGHT),
            method=Image.Resampling.LANCZOS,
            centering=(0.5, 0.5),
        )
    else:
        fitted = img.resize((SCREEN_WIDTH, SCREEN_HEIGHT), Image.Resampling.LANCZOS)

    arr = np.asarray(fitted, dtype=np.float32)
    # Optional simple tonal adjustments before the perceptual ink mapping.
    if brightness:
        arr = arr + float(brightness) * 255.0
    if contrast:
        c = float(np.clip(contrast, -0.95, 2.5))
        factor = (1.0 + c) if c >= 0 else 1.0 + c
        arr = (arr - 127.5) * factor + 127.5
    arr = np.clip(arr, 0, 255).astype(np.uint8)
    lab = _srgb_to_lab(arr)
    if dither and dither_strength > 0:
        indices = _dither_indices(lab, red_sensitivity, float(np.clip(dither_strength, 0, 1)))
    else:
        indices = _nearest_indices(lab, red_sensitivity)
    return QuantizedImage(
        indices=indices,
        preview=_indices_to_preview(indices),
        fitted_source=fitted,
        description=description,
    )


@lru_cache(maxsize=16)
def _font_path(bold: bool) -> str | None:
    windir = Path(os.environ.get("WINDIR", r"C:\Windows"))
    candidates = (
        [windir / "Fonts" / "msyhbd.ttc", windir / "Fonts" / "simhei.ttf"]
        if bold
        else [windir / "Fonts" / "msyh.ttc", windir / "Fonts" / "simsun.ttc"]
    )
    for candidate in candidates:
        if candidate.is_file():
            return str(candidate)
    return None


@lru_cache(maxsize=64)
def _load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    path = _font_path(bold)
    if path:
        return ImageFont.truetype(path, size=size)
    return ImageFont.load_default(size=size)


def _wrap(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, max_width: float) -> list[str]:
    """Wrap mixed Chinese/Latin text, keeping Latin words together when possible."""
    lines: list[str] = []
    for paragraph in text.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        if not paragraph.strip():
            lines.append("")
            continue
        # Split into unbreakable runs: Latin words, whitespace runs and CJK chars.
        tokens: list[str] = []
        buf = ""
        for ch in paragraph:
            if ch.isascii() and (ch.isalnum() or ch in "_-'."):
                buf += ch
            else:
                if buf:
                    tokens.append(buf)
                    buf = ""
                tokens.append(ch)
        if buf:
            tokens.append(buf)

        current = ""
        for token in tokens:
            if token == "\t":
                token = "    "
            candidate = current + token
            if not current or draw.textlength(candidate, font=font) <= max_width:
                current = candidate
                continue
            if token.isspace():
                lines.append(current.rstrip())
                current = ""
                continue
            lines.append(current.rstrip())
            current = token.lstrip()
            # A single very long Latin run or huge character: hard-split it.
            while draw.textlength(current, font=font) > max_width and len(current) > 1:
                cut = len(current)
                while cut > 1 and draw.textlength(current[:cut], font=font) > max_width:
                    cut -= 1
                lines.append(current[:cut])
                current = current[cut:]
        if current or not lines:
            lines.append(current.rstrip())
    return lines


def _text_mask(
    size: tuple[int, int],
    image: Image.Image,
    xy: tuple[int, int],
    text: str,
    font: ImageFont.FreeTypeFont,
    *,
    anchor: str = "la",
    super_sample: int = 2,
) -> Image.Image:
    """Draw a crisp, super-sampled one-bit text mask."""
    w, h = size
    mask_hi = Image.new("L", (w * super_sample, h * super_sample), 0)
    draw = ImageDraw.Draw(mask_hi)
    draw.text(
        (xy[0] * super_sample, xy[1] * super_sample),
        text,
        fill=255,
        font=font,
        anchor=anchor,
    )
    mask = mask_hi.resize((w, h), Image.Resampling.LANCZOS)
    return mask.point(lambda v: 255 if v >= 120 else 0)


def _compose_indices(size: tuple[int, int], layers: list[tuple[Image.Image, int]]) -> np.ndarray:
    """Composite single-bit masks in ink order on a white canvas."""
    w, h = size
    out = np.full((h, w), INK_WHITE, dtype=np.uint8)
    for mask, ink in layers:
        out[np.asarray(mask) > 127] = ink
    return out


def render_text_card(
    title: str,
    body: str,
    *,
    red_title: bool = True,
    description: str = "文字卡片",
) -> QuantizedImage:
    """Render an 800×480 editorial-style tri-colour text card."""
    w, h = SCREEN_WIDTH, SCREEN_HEIGHT
    margin_x = 58
    usable_w = w - margin_x * 2
    title = (title or "").strip() or "BlueTag Desk"
    body = (body or "").strip() or "在电脑上，直接刷新。"

    # A working RGB canvas is used only for text measurement.  Final output is
    # built from hard ink masks so no anti-aliased grey is sent to the display.
    measure = Image.new("RGB", (w, h), "white")
    mdraw = ImageDraw.Draw(measure)
    layers: list[tuple[Image.Image, int]] = []

    # Restrained editorial furniture: a red rule, a tiny issue marker, footer rule.
    red_rule = Image.new("L", (w, h), 0)
    ImageDraw.Draw(red_rule).rounded_rectangle((margin_x, 42, margin_x + 52, 48), radius=3, fill=255)
    layers.append((red_rule, INK_RED))
    for i in range(3):
        sw = Image.new("L", (w, h), 0)
        x0 = w - margin_x - 56 + i * 20
        ink = (INK_BLACK, INK_RED, INK_BLACK)[i]
        r = 5
        ImageDraw.Draw(sw).ellipse((x0, 39, x0 + 2 * r, 39 + 2 * r), fill=255)
        layers.append((sw, ink))

    y = 76
    title_font_size = 62
    while title_font_size >= 36:
        title_font = _load_font(title_font_size, True)
        title_lines = _wrap(mdraw, title, title_font, usable_w)
        if len(title_lines) <= 2:
            break
        title_font_size -= 4
    if len(title_lines) > 2:
        title_lines = title_lines[:2]
        if len(title_lines[-1]) > 1:
            title_lines[-1] = title_lines[-1][:-1] + "…"
    title_line_h = int(title_font.size * 1.28)
    title_ink = INK_RED if red_title else INK_BLACK
    for line in title_lines:
        if line:
            mask = _text_mask((w, h), measure, (margin_x, y), line, title_font)
            layers.append((mask, title_ink))
        y += title_line_h
    y += 10
    divider = Image.new("L", (w, h), 0)
    ImageDraw.Draw(divider).rectangle((margin_x, y, w - margin_x, y + 2), fill=255)
    layers.append((divider, INK_BLACK))
    y += 26

    footer_y = h - 42
    body_bottom = h - 78
    body_font_size = 32
    body_lines: list[str] = []
    while body_font_size >= 18:
        body_font = _load_font(body_font_size, False)
        body_lines = _wrap(mdraw, body, body_font, usable_w)
        line_h = int(body_font.size * 1.52)
        if y + len(body_lines) * line_h <= body_bottom:
            break
        body_font_size -= 2
    if y + len(body_lines) * int(body_font.size * 1.52) > body_bottom:
        max_lines = max(1, (body_bottom - y) // int(body_font.size * 1.52))
        body_lines = body_lines[:max_lines]
        if body_lines:
            last = body_lines[-1]
            body_lines[-1] = (last[:-1] if len(last) > 1 else last) + "…"
    for line in body_lines:
        if line:
            mask = _text_mask((w, h), measure, (margin_x, y), line, body_font)
            layers.append((mask, INK_BLACK))
        y += int(body_font.size * 1.52)

    footer_rule = Image.new("L", (w, h), 0)
    ImageDraw.Draw(footer_rule).rectangle((margin_x, footer_y - 18, w - margin_x, footer_y - 17), fill=255)
    layers.append((footer_rule, INK_BLACK))
    footer_font = _load_font(16, False)
    footer = "BLUETAG DESK  ·  BT750R  ·  800 × 480"
    footer_mask = _text_mask((w, h), measure, (margin_x, footer_y), footer, footer_font, anchor="la")
    layers.append((footer_mask, INK_BLACK))

    indices = _compose_indices((w, h), layers)
    return QuantizedImage(
        indices=indices,
        preview=_indices_to_preview(indices),
        fitted_source=Image.fromarray(PALETTE_RGB[indices], "RGB"),
        description=description,
    )
