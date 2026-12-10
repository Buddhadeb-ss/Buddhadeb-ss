#!/usr/bin/env python3
"""Zero-dependency pure-Python editorial serif vector renderer.

Renders pre-baked Source Serif 4 (OFL-1.1) glyph outlines from
``scripts/serif_glyphs.json`` as self-contained, XML-safe SVG ``<g>`` elements
with no external font dependencies (safe under GitHub SVG CSP).
"""

from __future__ import annotations

import functools
import json
import math
import os
from xml.sax.saxutils import escape

__all__ = ["measure_serif_text", "render_serif_svg"]

_GLYPHS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "serif_glyphs.json")

_STYLE_ALIASES = {
    "regular": "regular",
    "normal": "regular",
    "roman": "regular",
    "400": "regular",
    "semibold": "semibold",
    "semi-bold": "semibold",
    "semi_bold": "semibold",
    "medium": "semibold",
    "bold": "semibold",
    "600": "semibold",
    "700": "semibold",
    "italic": "italic",
    "oblique": "italic",
}

_ALIGN_ALIASES = {
    "left": "left",
    "start": "left",
    "center": "center",
    "middle": "center",
    "right": "right",
    "end": "right",
}

_CHAR_FALLBACKS = {
    "\u00a0": " ",
    "\n": " ",
    "\t": " ",
    "\r": "",
    "\u2010": "-",
    "\u2011": "-",
    "\u2012": "-",
    "\u2212": "-",
    "\u2043": "•",
    "\u2026": "...",
}


@functools.lru_cache(maxsize=1)
def _load_font_data() -> dict:
    """Load and cache baked glyph outlines and kerning tables."""
    with open(_GLYPHS_PATH, "r", encoding="utf-8") as fh:
        return json.load(fh)


def _resolve_style(style: str) -> str:
    """Normalize a style name to one of regular, semibold, or italic."""
    if not isinstance(style, str):
        raise ValueError(f"Unsupported serif style: {style!r}")
    key = _STYLE_ALIASES.get(style.strip().lower())
    if key is None:
        raise ValueError(f"Unsupported serif style: {style!r}")
    return key


def _resolve_align(align: str) -> str:
    """Normalize horizontal text alignment."""
    if not isinstance(align, str):
        raise ValueError(f"Unsupported align: {align!r}")
    key = _ALIGN_ALIASES.get(align.strip().lower())
    if key is None:
        raise ValueError(f"Unsupported align: {align!r}")
    return key


def _normalize_text(text: str | None) -> str:
    """Normalize common whitespace and punctuation variants prior to glyph lookup."""
    if text is None:
        return ""
    s = str(text)
    if not s:
        return ""
    for src, dst in _CHAR_FALLBACKS.items():
        if src in s:
            s = s.replace(src, dst)
    return s


def _fmt_num(val: float, decimals: int = 2) -> str:
    """Format a float cleanly without negative-zero or redundant trailing zeros."""
    rounded = round(float(val), decimals)
    if rounded == 0.0:
        return "0"
    text = f"{rounded:.{decimals}f}"
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text


def _xml_attr(val: str) -> str:
    """Escape a string for safe inclusion inside a double-quoted XML attribute."""
    return escape(val, {'"': "&quot;", "'": "&apos;"})


def _layout_glyphs(
    text: str | None,
    size: float,
    style: str = "semibold",
    letter_spacing: float = 0,
) -> tuple[float, float, list[tuple[float, str]]]:
    """Compute total SVG width, scale factor, and positioned glyph path commands."""
    style_key = _resolve_style(style)
    size_f = float(size)
    spacing_f = float(letter_spacing)
    if not math.isfinite(size_f):
        raise ValueError(f"Invalid font size: {size!r}")
    if not math.isfinite(spacing_f):
        raise ValueError(f"Invalid letter_spacing: {letter_spacing!r}")

    norm = _normalize_text(text)
    data = _load_font_data()
    upem = float(data["upem"])
    if size_f <= 0.0 or not norm:
        return 0.0, (size_f / upem if size_f > 0.0 else 0.0), []

    style_data = data["styles"][style_key]
    glyphs = style_data["glyphs"]
    kern = style_data["kern"]
    space_glyph = glyphs[" "]

    scale = size_f / upem
    spacing_units = spacing_f / scale if spacing_f else 0.0

    cur_x = 0.0
    prev_ch: str | None = None
    placed: list[tuple[float, str]] = []

    for idx, ch in enumerate(norm):
        resolved_ch = ch if ch in glyphs else " "
        adv_w, path_d = glyphs.get(resolved_ch, space_glyph)
        if prev_ch is not None:
            cur_x += kern.get(prev_ch + resolved_ch, 0.0)
        if idx > 0 and spacing_units:
            cur_x += spacing_units
        if path_d:
            placed.append((cur_x, path_d))
        cur_x += adv_w
        prev_ch = resolved_ch

    return cur_x * scale, scale, placed


def measure_serif_text(
    text: str,
    size: float,
    style: str = "semibold",
    letter_spacing: float = 0,
) -> float:
    """Measure rendered horizontal advance width in SVG user units."""
    width, _, _ = _layout_glyphs(text, size, style=style, letter_spacing=letter_spacing)
    return float(width)


def render_serif_svg(
    text: str,
    x: float,
    y: float,
    size: float,
    fill: str = "#FAF8F5",
    style: str = "semibold",
    align: str = "left",
    letter_spacing: float = 0,
    opacity: float = 1.0,
) -> str:
    """Render text as a self-contained, XML-safe SVG ``<g>`` vector path group."""
    x_f = float(x)
    y_f = float(y)
    op_f = float(opacity)
    if not (math.isfinite(x_f) and math.isfinite(y_f)):
        raise ValueError(f"Invalid coordinates: x={x!r}, y={y!r}")
    if not math.isfinite(op_f):
        raise ValueError(f"Invalid opacity: {opacity!r}")

    align_key = _resolve_align(align)
    op_clamped = max(0.0, min(1.0, op_f))
    fill_escaped = _xml_attr("#FAF8F5" if fill is None else str(fill))

    total_w, scale, placed = _layout_glyphs(
        text, size, style=style, letter_spacing=letter_spacing
    )

    op_attr = f' opacity="{_fmt_num(op_clamped, 3)}"' if op_clamped < 1.0 else ""
    if not placed or scale <= 0.0:
        return f'<g fill="{fill_escaped}"{op_attr}/>'

    if align_key == "center":
        start_x = x_f - total_w / 2.0
    elif align_key == "right":
        start_x = x_f - total_w
    else:
        start_x = x_f

    path_elems: list[str] = []
    for gx, path_d in placed:
        tx = _fmt_num(gx, 2)
        if tx == "0":
            path_elems.append(f'<path d="{path_d}"/>')
        else:
            path_elems.append(f'<path transform="translate({tx},0)" d="{path_d}"/>')

    tx_s = _fmt_num(start_x, 2)
    ty_s = _fmt_num(y_f, 2)
    scale_s = _fmt_num(scale, 6)
    return (
        f'<g fill="{fill_escaped}"{op_attr} '
        f'transform="translate({tx_s},{ty_s}) scale({scale_s})">'
        + "".join(path_elems)
        + "</g>"
    )
