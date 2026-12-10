#!/usr/bin/env python3
"""Deterministic asset and interactive scene generator for Buddhadeb-ss.

Generates:
  - assets/sanctuary-<rev>.svg (900x520 Winter Koi Sanctuary, Cozy Workshop & editorial bio)
  - assets/btn_lights.svg, assets/btn_snow.svg, assets/btn_koi.svg,
    assets/btn_ornament.svg (225x44 flush editorial serif action buttons)
  - assets/link_github.svg, assets/link_portfolio.svg, assets/link_linkedin.svg,
    assets/link_youtube.svg, assets/link_instagram.svg, assets/link_leetcode.svg,
    assets/link_codechef.svg (128x36 flush editorial serif footer link pills)
  - assets/sanctuary-koi.svg (900x50 editorial card header when koi/koi.gif exists)

All typography renders as pure Source Serif 4 vector outlines via
``scripts/serif_text.py`` with zero ``<text>`` elements. Supports
``--from-issue`` to process interactive GitHub issue events safely via
environment variables (ISSUE_TITLE, ISSUE_BODY, ISSUE_USER, ISSUE_NUMBER),
update ``data/pond_state.json``, prune prior ``assets/sanctuary-*.svg`` files,
and refresh ``README.md`` marker sections unless ``--no-readme`` is passed.
"""

from __future__ import annotations

import argparse
import glob
import html
import json
import math
import os
import re
import sys
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from serif_text import measure_serif_text, render_serif_svg  # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

REPO_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, ".."))
ASSETS_DIR = os.path.join(REPO_ROOT, "assets")
DATA_DIR = os.path.join(REPO_ROOT, "data")
STATE_PATH = os.path.join(DATA_DIR, "pond_state.json")
README_PATH = os.path.join(REPO_ROOT, "README.md")
KOI_GIF_PATH = os.path.join(REPO_ROOT, "koi", "koi.gif")

LIGHT_MODES = ("warm", "festive", "aurora")
SNOW_MODES = ("gentle", "flurry", "clear")
ALLOWED_ACTIONS = ("toggle-lights", "cycle-snow", "feed-koi", "hang-ornament")
ORNAMENT_PALETTE = ("#D97757", "#E8B86D", "#5B9AA9", "#C46D5E", "#6F9E84")
MAX_ORNAMENTS = 5
MAX_WISH_LEN = 36

SANCTUARY_START_MARKER = "<!-- START: SANCTUARY SCENE -->"
SANCTUARY_END_MARKER = "<!-- END: SANCTUARY SCENE -->"
KOI_START_MARKER = "<!-- START: GIT KOI -->"
KOI_END_MARKER = "<!-- END: GIT KOI -->"

DEFAULT_STATE: dict = {
    "revision": 1,
    "lights": "warm",
    "snow": "gentle",
    "koi_fed": 7,
    "last_visitor": "Buddhadeb-ss",
    "ornaments": [
        {"tag": "DB", "note": "Merry coding & happy building!", "color": "#D97757"},
        {"tag": "DSCE", "note": "Keep soldering & shipping", "color": "#E8B86D"},
        {"tag": "KOI", "note": "Winter pond online", "color": "#5B9AA9"},
    ],
}

_HEX_COLOR_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")
_URL_SCHEME_RE = re.compile(r"(?:https?|ftp|javascript|data):\S+", re.IGNORECASE)
_URL_WWW_RE = re.compile(r"\bwww\.\S+", re.IGNORECASE)
_DOMAIN_RE = re.compile(
    r"\b[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+\.(?:com|org|net|io|dev|app|ai|xyz|gg|me|co|edu|in|uk|page|pages\.dev)\b(?:/\S*)?",
    re.IGNORECASE,
)
_SHORT_DOMAIN_RE = re.compile(
    r"\b[A-Za-z0-9-]+\.(?:com|org|net|io|dev|app|ai|xyz|gg|me|co|edu|in|uk)\b(?:/\S*)?",
    re.IGNORECASE,
)


def xml_escape(value: str) -> str:
    """Escape text safely for XML/SVG attributes and element bodies."""
    return escape(str(value), {'"': "&quot;", "'": "&apos;"})


def sanitize_username(raw: str | None) -> str:
    """Sanitize a GitHub handle to safe ASCII identifier characters."""
    if not raw:
        return "visitor"
    cleaned = re.sub(r"[^A-Za-z0-9-]", "", str(raw).strip())
    cleaned = cleaned.strip("-")[:39]
    return cleaned or "visitor"


def make_ornament_tag(username: str) -> str:
    """Derive a concise 2-4 character uppercase badge tag from a username."""
    alnum = re.sub(r"[^A-Z0-9]", "", username.upper())
    if not alnum:
        return "KOI"
    return alnum[:4]


def sanitize_wish(raw: str | None, fallback: str = "Warm winter wishes!") -> str:
    """Strip URLs/HTML, restrict to printable ASCII (max 32 chars), and normalize."""
    if raw is None:
        return fallback
    text = str(raw).replace("\r", " ").replace("\n", " ").replace("\t", " ")
    text = html.unescape(text)
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"<script\b[^>]*>.*?</script>", " ", text, flags=re.IGNORECASE)
    text = re.sub(r"<style\b[^>]*>.*?</style>", " ", text, flags=re.IGNORECASE)
    text = re.sub(r"<[^>]*>", " ", text)
    text = text.replace("<", " ").replace(">", " ")
    for pat in (_URL_SCHEME_RE, _URL_WWW_RE, _DOMAIN_RE, _SHORT_DOMAIN_RE):
        text = pat.sub(" ", text)
    text = "".join(ch for ch in text if 0x20 <= ord(ch) <= 0x7E)
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) > MAX_WISH_LEN:
        text = text[:MAX_WISH_LEN].rstrip()
    return text or fallback


def sanitize_color(raw: str | None, index: int = 0) -> str:
    """Validate a 6-digit hex color or return a curated palette color."""
    if isinstance(raw, str) and _HEX_COLOR_RE.match(raw.strip()):
        return raw.strip().upper()
    return ORNAMENT_PALETTE[index % len(ORNAMENT_PALETTE)]


def normalize_state(raw: dict | None) -> dict:
    """Validate and normalize pond state loaded from disk."""
    data = raw if isinstance(raw, dict) else {}
    try:
        revision = max(1, int(data.get("revision", DEFAULT_STATE["revision"])))
    except (TypeError, ValueError):
        revision = 1

    lights = str(data.get("lights", DEFAULT_STATE["lights"])).strip().lower()
    if lights not in LIGHT_MODES:
        lights = "warm"

    snow = str(data.get("snow", DEFAULT_STATE["snow"])).strip().lower()
    if snow not in SNOW_MODES:
        snow = "gentle"

    try:
        koi_fed = max(0, int(data.get("koi_fed", DEFAULT_STATE["koi_fed"])))
    except (TypeError, ValueError):
        koi_fed = DEFAULT_STATE["koi_fed"]

    last_visitor = sanitize_username(data.get("last_visitor") or DEFAULT_STATE["last_visitor"])

    raw_ornaments = data.get("ornaments")
    if not isinstance(raw_ornaments, list):
        raw_ornaments = DEFAULT_STATE["ornaments"]

    ornaments: list[dict[str, str]] = []
    for idx, item in enumerate(raw_ornaments[-MAX_ORNAMENTS:]):
        if not isinstance(item, dict):
            continue
        raw_tag = re.sub(r"[^A-Za-z0-9]", "", str(item.get("tag", ""))).upper()[:4]
        tag = raw_tag or "KOI"
        note = sanitize_wish(item.get("note"), fallback="Winter pond online")
        color = sanitize_color(item.get("color"), idx)
        ornaments.append({"tag": tag, "note": note, "color": color})

    return {
        "revision": revision,
        "lights": lights,
        "snow": snow,
        "koi_fed": koi_fed,
        "last_visitor": last_visitor,
        "ornaments": ornaments,
    }


def load_pond_state() -> dict:
    """Load pond state from data/pond_state.json or return normalized defaults."""
    if not os.path.isfile(STATE_PATH):
        return normalize_state(DEFAULT_STATE)
    with open(STATE_PATH, "r", encoding="utf-8") as fh:
        return normalize_state(json.load(fh))


def save_pond_state(state: dict) -> None:
    """Write normalized pond state deterministically to data/pond_state.json."""
    os.makedirs(DATA_DIR, exist_ok=True)
    normalized = normalize_state(state)
    with open(STATE_PATH, "w", encoding="utf-8") as fh:
        json.dump(normalized, fh, indent=2)
        fh.write("\n")


def parse_issue_sections(body: str) -> dict[str, str]:
    """Parse GitHub YAML issue form markdown headings (### Label) into a dict."""
    sections: dict[str, list[str]] = {}
    current_key: str | None = None
    normalized = (body or "").replace("\r\n", "\n").replace("\r", "\n")

    for line in normalized.split("\n"):
        match = re.match(r"^###\s+([A-Za-z0-9 _-]+?)\s*$", line)
        if match:
            current_key = match.group(1).strip().lower()
            sections.setdefault(current_key, [])
        elif current_key is not None:
            sections[current_key].append(line)

    parsed: dict[str, str] = {}
    for key, lines in sections.items():
        val = "\n".join(lines).strip()
        if val.lower() == "_no response_":
            val = ""
        parsed[key] = val
    return parsed


def extract_issue_payload() -> tuple[str, str, str, str]:
    """Read and validate interactive pond action fields from environment variables."""
    issue_title = os.environ.get("ISSUE_TITLE", "")
    issue_body = os.environ.get("ISSUE_BODY", "")
    issue_user = sanitize_username(os.environ.get("ISSUE_USER", "visitor"))
    issue_number = re.sub(r"[^0-9]", "", os.environ.get("ISSUE_NUMBER", ""))

    sections = parse_issue_sections(issue_body)
    if "action" in sections:
        action = sections["action"].strip().lower()
    else:
        match = re.search(
            r"\b(toggle-lights|cycle-snow|feed-koi|hang-ornament)\b",
            issue_title.lower(),
        )
        action = match.group(1) if match else ""

    if action not in ALLOWED_ACTIONS:
        raise ValueError(
            f"Invalid pond action {action!r}; allowed actions: {', '.join(ALLOWED_ACTIONS)}"
        )

    wish = sanitize_wish(sections.get("wish", ""), fallback="Warm winter wishes!")
    return action, wish, issue_user, issue_number


def apply_pond_action(state: dict, action: str, wish: str, visitor: str) -> dict:
    """Apply an allowlisted interactive pond action and increment revision."""
    next_state = normalize_state(state)
    next_state["revision"] += 1
    next_state["last_visitor"] = sanitize_username(visitor)

    if action == "toggle-lights":
        idx = LIGHT_MODES.index(next_state["lights"])
        next_state["lights"] = LIGHT_MODES[(idx + 1) % len(LIGHT_MODES)]
    elif action == "cycle-snow":
        idx = SNOW_MODES.index(next_state["snow"])
        next_state["snow"] = SNOW_MODES[(idx + 1) % len(SNOW_MODES)]
    elif action == "feed-koi":
        next_state["koi_fed"] += 1
    elif action == "hang-ornament":
        color_idx = (next_state["revision"] + len(next_state["ornaments"])) % len(
            ORNAMENT_PALETTE
        )
        new_ornament = {
            "tag": make_ornament_tag(next_state["last_visitor"]),
            "note": sanitize_wish(wish),
            "color": ORNAMENT_PALETTE[color_idx],
        }
        next_state["ornaments"] = (next_state["ornaments"] + [new_ornament])[-MAX_ORNAMENTS:]

    return next_state


def _contrast_ink(hex_color: str) -> str:
    """Choose dark espresso or warm alabaster ink for crisp legibility on baubles."""
    c = hex_color.lstrip("#")
    r, g, b = int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16)
    luminance = (0.299 * r + 0.587 * g + 0.114 * b) / 255.0
    return "#181715" if luminance > 0.58 else "#FAF8F5"


def _render_stars_and_aurora(lights_mode: str, snow_mode: str) -> str:
    """Render winter night sky stars and optional aurora borealis ribbons."""
    parts: list[str] = []

    if lights_mode == "aurora":
        parts.append(
            """  <!-- Aurora Borealis Curtains (active in aurora lights mode) -->
  <g opacity="0.85">
    <path d="M 380 96 C 460 32, 560 112, 650 48 C 735 -8, 825 68, 895 26 L 895 148 C 820 176, 720 110, 640 156 C 545 208, 455 128, 380 166 Z" fill="url(#auroraCurtain1)">
      <animate attributeName="opacity" values="0.32;0.58;0.32" dur="7.5s" repeatCount="indefinite"/>
    </path>
    <path d="M 420 58 C 515 110, 610 18, 710 72 C 790 114, 845 48, 895 72 L 895 135 C 835 120, 775 168, 695 130 C 595 82, 510 154, 420 110 Z" fill="url(#auroraCurtain2)">
      <animate attributeName="opacity" values="0.22;0.46;0.22" dur="9.2s" repeatCount="indefinite"/>
    </path>
  </g>"""
        )

    stars = [
        (438, 34, 1.4, "3.2s", "-0.6s", False),
        (472, 62, 1.1, "4.1s", "-1.8s", False),
        (506, 26, 2.0, "2.8s", "-0.3s", True),
        (618, 44, 1.3, "3.7s", "-2.2s", False),
        (648, 22, 1.8, "3.1s", "-1.1s", True),
        (690, 56, 1.2, "4.4s", "-0.9s", False),
        (795, 36, 1.7, "2.9s", "-2.0s", True),
        (838, 68, 1.3, "3.8s", "-1.4s", False),
        (866, 30, 1.5, "3.3s", "-0.5s", False),
        (414, 86, 1.0, "4.6s", "-2.7s", False),
        (522, 118, 1.2, "3.9s", "-1.5s", False),
        (634, 96, 1.4, "3.4s", "-0.8s", True),
        (848, 114, 1.1, "4.2s", "-2.4s", False),
        (878, 88, 1.6, "3.0s", "-1.9s", False),
    ]
    if snow_mode == "clear":
        stars.extend(
            [
                (456, 98, 1.5, "2.6s", "-0.4s", True),
                (492, 78, 1.1, "3.5s", "-1.7s", False),
                (602, 82, 1.6, "2.9s", "-2.1s", True),
                (672, 84, 1.2, "3.8s", "-0.7s", False),
                (812, 92, 1.5, "3.1s", "-1.3s", True),
                (860, 144, 1.2, "4.0s", "-2.5s", False),
            ]
        )

    star_nodes: list[str] = ['  <g id="night-stars">']
    for cx, cy, rad, dur, begin, is_sparkle in stars:
        if is_sparkle:
            s = rad * 2.4
            d = (
                f"M {cx} {cy - s:.1f} Q {cx} {cy} {cx + s:.1f} {cy} "
                f"Q {cx} {cy} {cx} {cy + s:.1f} Q {cx} {cy} {cx - s:.1f} {cy} "
                f"Q {cx} {cy} {cx} {cy - s:.1f} Z"
            )
            star_nodes.append(
                f'    <path d="{d}" fill="#FAF8F5">'
                f'<animate attributeName="opacity" values="0.25;0.95;0.25" dur="{dur}" begin="{begin}" repeatCount="indefinite"/>'
                f"</path>"
            )
        else:
            star_nodes.append(
                f'    <circle cx="{cx}" cy="{cy}" r="{rad}" fill="#EAE3D5">'
                f'<animate attributeName="opacity" values="0.22;0.85;0.22" dur="{dur}" begin="{begin}" repeatCount="indefinite"/>'
                f"</circle>"
            )
    star_nodes.append("  </g>")
    parts.append("\n".join(star_nodes))
    return "\n".join(parts)


def _render_pine_tree(lights_mode: str, ornaments: list[dict[str, str]]) -> str:
    """Render the snow-dusted Christmas pine tree with fairy lights and baubles."""
    # Layered pine boughs around center x=748
    tree_svg = """  <!-- Decorated Christmas Pine Tree -->
  <g id="christmas-tree">
    <!-- Snow mound base & wrapped gift -->
    <ellipse cx="748" cy="296" rx="82" ry="12" fill="#2A3238" opacity="0.75"/>
    <path d="M 670 294 Q 715 280 755 288 Q 795 278 828 294 Q 785 304 745 302 Q 700 304 670 294 Z" fill="#DED8CE" opacity="0.88"/>
    <rect x="738" y="258" width="20" height="36" rx="2" fill="#2D2017"/>
    <rect x="745" y="258" width="6" height="36" fill="#3D2C20" opacity="0.6"/>
    <!-- Small wrapped gift box at tree base -->
    <g transform="translate(692, 272)">
      <rect x="0" y="3" width="24" height="18" rx="2.5" fill="#9E4A33" stroke="#7A3623" stroke-width="0.8"/>
      <rect x="-1.5" y="0" width="27" height="5" rx="1.5" fill="#D97757"/>
      <rect x="10" y="0" width="4" height="21" fill="#E8B86D"/>
      <path d="M 12 0 C 8 -5, 4 -3, 10 0 C 16 -3, 16 -5, 12 0" fill="none" stroke="#E8B86D" stroke-width="1.4"/>
    </g>

    <!-- Tier 1 (Bottom boughs) -->
    <path d="M 748 192 C 708 216, 672 246, 646 270 C 668 274, 686 266, 704 273 C 722 280, 738 271, 748 275 C 760 271, 774 280, 794 273 C 812 266, 830 274, 850 270 C 824 246, 788 216, 748 192 Z" fill="#183629"/>
    <path d="M 748 196 C 712 218, 680 245, 654 266 C 674 268, 692 262, 708 268 C 726 274, 738 266, 748 270 C 758 266, 772 274, 788 268 C 806 262, 822 268, 842 266 C 816 245, 784 218, 748 196 Z" fill="#244B3B"/>

    <!-- Tier 2 -->
    <path d="M 748 156 C 714 178, 684 205, 662 228 C 682 232, 700 225, 718 231 C 732 236, 740 229, 748 232 C 756 229, 766 236, 780 231 C 796 225, 814 232, 834 228 C 812 205, 782 178, 748 156 Z" fill="#1D3F31"/>
    <path d="M 748 160 C 718 180, 690 204, 670 224 C 688 226, 704 221, 720 226 C 734 230, 742 224, 748 227 C 756 224, 764 230, 778 226 C 794 221, 808 226, 826 224 C 806 204, 778 180, 748 160 Z" fill="#2A5745"/>

    <!-- Tier 3 -->
    <path d="M 748 122 C 720 142, 696 165, 678 186 C 696 190, 712 184, 726 189 C 736 193, 742 187, 748 190 C 754 187, 762 193, 772 189 C 786 184, 800 190, 818 186 C 800 165, 776 142, 748 122 Z" fill="#224939"/>
    <path d="M 748 126 C 724 144, 702 164, 686 182 C 702 185, 716 180, 728 184 C 738 187, 744 183, 748 185 C 754 183, 760 187, 770 184 C 782 180, 794 185, 810 182 C 794 164, 772 144, 748 126 Z" fill="#2F614D"/>

    <!-- Tier 4 (Crown) -->
    <path d="M 748 86 C 728 106, 710 128, 696 146 C 712 150, 726 145, 738 149 C 744 151, 746 148, 748 149 C 750 148, 754 151, 760 149 C 770 145, 784 150, 800 146 C 786 128, 768 106, 748 86 Z" fill="#2D5A47"/>
    <path d="M 748 90 C 732 108, 716 126, 704 142 C 718 144, 730 140, 740 143 C 744 145, 746 143, 748 144 C 750 143, 754 145, 758 143 C 766 140, 778 144, 792 142 C 780 126, 764 108, 748 90 Z" fill="#3A715B"/>

    <!-- Draped dark garland strings -->
    <g fill="none" stroke="#182C22" stroke-width="1.3" opacity="0.85">
      <path d="M 712 138 Q 748 152 784 138"/>
      <path d="M 690 180 Q 748 198 806 180"/>
      <path d="M 670 222 Q 748 244 826 222"/>
      <path d="M 656 262 Q 748 282 840 262"/>
    </g>

    <!-- Subtle frosted snow dustings tucked away from light bulbs -->
    <g fill="#E6E0D6" opacity="0.34">
      <path d="M 748 86 C 742 92, 737 98, 734 103 C 740 102, 744 103, 748 101 C 752 103, 756 102, 762 103 C 759 98, 754 92, 748 86 Z"/>
      <path d="M 681 184 Q 687 179 694 184 Q 687 186 681 184 Z"/>
      <path d="M 803 184 Q 809 179 816 184 Q 809 186 803 184 Z"/>
      <path d="M 664 225 Q 670 220 676 225 Q 670 227 664 225 Z"/>
      <path d="M 820 225 Q 826 220 832 225 Q 826 227 820 225 Z"/>
    </g>

    <!-- Glowing Star Topper -->
    <g id="tree-star">
      <circle cx="748" cy="76" r="22" fill="url(#starHalo)">
        <animate attributeName="opacity" values="0.55;0.95;0.55" dur="2.6s" repeatCount="indefinite"/>
      </circle>
      <path d="M 748 62 L 751.5 71.5 L 761.5 72 L 753.8 78.2 L 756.5 87.8 L 748 82.4 L 739.5 87.8 L 742.2 78.2 L 734.5 72 L 744.5 71.5 Z" fill="#E8B86D" stroke="#FAF8F5" stroke-width="0.6"/>
      <circle cx="748" cy="76" r="2.6" fill="#FAF8F5"/>
    </g>"""

    # Fairy lights palettes by mode
    palettes = {
        "warm": ("#E8B86D", "#F4C97A", "#FAF8F5", "#D97757"),
        "festive": ("#E05A47", "#E8B86D", "#4DA37C", "#68B0C2", "#FAF8F5"),
        "aurora": ("#4FD1C5", "#7CC6E8", "#B794F4", "#68D391", "#FAF8F5"),
    }
    colors = palettes.get(lights_mode, palettes["warm"])
    base_dur = 2.6 if lights_mode == "warm" else (1.45 if lights_mode == "festive" else 2.1)

    bulb_coords = [
        (736, 114), (760, 118),
        (715, 141), (748, 146), (781, 141),
        (694, 182), (730, 189), (766, 189), (802, 182),
        (676, 224), (714, 232), (748, 235), (784, 232), (820, 224),
        (664, 262), (706, 270), (750, 272), (792, 270), (834, 262),
    ]

    lights_nodes = ['    <g id="fairy-lights">']
    for idx, (bx, by) in enumerate(bulb_coords):
        col = colors[idx % len(colors)]
        dur = base_dur + (idx % 4) * 0.35
        begin = -((idx * 0.43) % dur)
        min_op = "0.28" if lights_mode == "festive" else "0.42"
        lights_nodes.append(
            f'      <g>'
            f'<circle cx="{bx}" cy="{by}" r="7.5" fill="{col}" opacity="0.24">'
            f'<animate attributeName="opacity" values="0.12;0.38;0.12" dur="{dur:.2f}s" begin="{begin:.2f}s" repeatCount="indefinite"/>'
            f"</circle>"
            f'<circle cx="{bx}" cy="{by}" r="2.2" fill="{col}">'
            f'<animate attributeName="opacity" values="{min_op};1;{min_op}" dur="{dur:.2f}s" begin="{begin:.2f}s" repeatCount="indefinite"/>'
            f"</circle>"
            f"</g>"
        )
    lights_nodes.append("    </g>")

    # Community Ornament Baubles (max 5 slots)
    bauble_slots = [
        (726, 164, 11.5),
        (771, 173, 11.5),
        (704, 208, 12.0),
        (752, 214, 12.0),
        (795, 245, 12.0),
    ]
    ornament_nodes = ['    <g id="community-ornaments">']
    for idx, orn in enumerate(ornaments[:MAX_ORNAMENTS]):
        ox, oy, r = bauble_slots[idx]
        col = sanitize_color(orn.get("color"), idx)
        tag = orn.get("tag", "KOI")
        note = orn.get("note", "Winter pond online")
        ink = _contrast_ink(col)
        base_tag_size = 7.0
        max_tag_w = r * 1.42
        measured_tag_w = measure_serif_text(tag, base_tag_size, style="semibold")
        tag_size = (
            base_tag_size
            if measured_tag_w <= max_tag_w or measured_tag_w <= 0
            else base_tag_size * (max_tag_w / measured_tag_w)
        )
        tag_svg = render_serif_svg(
            tag,
            x=ox,
            y=oy + tag_size * 0.34,
            size=tag_size,
            fill=ink,
            style="semibold",
            align="center",
        )
        sway_dur = 4.6 + idx * 0.55
        sway_begin = -(idx * 0.9)
        ornament_nodes.append(
            f'      <g>'
            f'<title>{xml_escape(tag)}: {xml_escape(note)}</title>'
            f'<animateTransform attributeName="transform" type="rotate" values="-2.2 {ox} {oy - r - 5};2.2 {ox} {oy - r - 5};-2.2 {ox} {oy - r - 5}" dur="{sway_dur:.2f}s" begin="{sway_begin:.2f}s" repeatCount="indefinite"/>'
            f'<line x1="{ox}" y1="{oy - r - 6}" x2="{ox}" y2="{oy - r}" stroke="#E8B86D" stroke-width="1"/>'
            f'<rect x="{ox - 2.6}" y="{oy - r - 2.2}" width="5.2" height="3.0" rx="0.8" fill="#E8B86D"/>'
            f'<circle cx="{ox}" cy="{oy}" r="{r}" fill="{col}" stroke="#181715" stroke-opacity="0.45" stroke-width="1"/>'
            f'<ellipse cx="{ox - r * 0.3}" cy="{oy - r * 0.34}" rx="{r * 0.28:.1f}" ry="{r * 0.16:.1f}" transform="rotate(-28 {ox - r * 0.3:.1f} {oy - r * 0.34:.1f})" fill="#FAF8F5" opacity="0.42"/>'
            f'{tag_svg}'
            f"</g>"
        )
    ornament_nodes.append("    </g>")

    return "\n".join([tree_svg, "\n".join(lights_nodes), "\n".join(ornament_nodes), "  </g>"])


def _render_koi_fish(
    name: str,
    start_x: float,
    start_y: float,
    body_color: str,
    spot_color: str,
    fin_color: str,
    scale: float,
    rel_motion_path: str,
    motion_dur: str,
    tail_dur: str,
    begin_offset: str,
) -> str:
    """Render an expressive animated koi fish positioned inside the pond."""
    return f"""    <g id="{name}" transform="translate({start_x:.1f}, {start_y:.1f})">
      <g>
        <animateMotion path="{rel_motion_path}" dur="{motion_dur}" begin="{begin_offset}" rotate="auto" repeatCount="indefinite"/>
        <g transform="scale({scale})">
          <!-- Pectoral fins with delicate flutter -->
          <g>
            <path d="M 4 -4 C 1 -13, -7 -16, -9 -9 C -6 -5, -1 -4, 4 -4 Z" fill="{fin_color}" opacity="0.78"/>
            <path d="M 4 4 C 1 13, -7 16, -9 9 C -6 5, -1 4, 4 4 Z" fill="{fin_color}" opacity="0.78"/>
            <animateTransform attributeName="transform" type="scale" values="1 1;1 0.86;1 1" dur="{tail_dur}" repeatCount="indefinite"/>
          </g>
          <!-- Articulated caudal (tail) fin -->
          <g transform="translate(-14, 0)">
            <g>
              <path d="M 1 0 C -5 -4, -12 -10, -16 -7 C -13 -2, -13 2, -16 7 C -12 10, -5 4, 1 0 Z" fill="{fin_color}" opacity="0.86"/>
              <animateTransform attributeName="transform" type="rotate" values="-16 0 0;16 0 0;-16 0 0" dur="{tail_dur}" repeatCount="indefinite"/>
            </g>
          </g>
          <!-- Streamlined koi body (head facing +X) -->
          <path d="M 18 0 C 16 -5.5, 9 -7.8, 0 -6.8 C -7 -5.8, -12 -3.2, -15 0 C -12 3.2, -7 5.8, 0 6.8 C 9 7.8, 16 5.5, 18 0 Z" fill="{body_color}"/>
          <!-- Dorsal markings -->
          <path d="M 13 -1 C 10 -4.8, 3 -5.6, -1 -3.2 C 2 -0.5, 8 0.5, 13 -1 Z" fill="{spot_color}"/>
          <path d="M -3 1 C -6 -2.6, -11 -2.2, -12 0.8 C -10 3.4, -5 3.6, -3 1 Z" fill="{spot_color}"/>
          <!-- Subtle dorsal spine highlight & eyes -->
          <path d="M 8 0 L -9 0" stroke="#FAF8F5" stroke-opacity="0.38" stroke-width="0.9" stroke-linecap="round"/>
          <circle cx="13.5" cy="-3.1" r="1.05" fill="#181715"/>
          <circle cx="13.5" cy="3.1" r="1.05" fill="#181715"/>
          <!-- Tiny barbels -->
          <path d="M 17.2 -1.8 Q 20 -3.4 20.5 -2.2" fill="none" stroke="{fin_color}" stroke-width="0.7" opacity="0.85"/>
          <path d="M 17.2 1.8 Q 20 3.4 20.5 2.2" fill="none" stroke="{fin_color}" stroke-width="0.7" opacity="0.85"/>
        </g>
      </g>
    </g>"""


def _render_pond(koi_fed: int, lights_mode: str) -> str:
    """Render the moonlit winter koi pond, reflections, ripples, and 3 koi fish."""
    lantern_core = "#E8B86D" if lights_mode == "warm" else ("#D97757" if lights_mode == "festive" else "#4FD1C5")
    speed_boost = max(0.78, 1.0 - min(koi_fed, 20) * 0.008)

    # Shimmering lantern reflection bars inside pond clip
    lantern_ripples = []
    for i in range(6):
        ry = 304 + i * 11
        rx = 18 - i * 1.5
        op = 0.44 - i * 0.05
        dur = 2.4 + i * 0.35
        lantern_ripples.append(
            f'      <ellipse cx="362" cy="{ry}" rx="{rx:.1f}" ry="2.2" fill="{lantern_core}" opacity="{op:.2f}">'
            f'<animate attributeName="rx" values="{rx - 3:.1f};{rx + 3:.1f};{rx - 3:.1f}" dur="{dur:.2f}s" repeatCount="indefinite"/>'
            f"</ellipse>"
        )

    # Moon reflection ripples in open water around x=578
    moon_ripples = []
    for i in range(5):
        ry = 302 + i * 12
        rx = 22 - i * 2.5
        op = 0.24 - i * 0.035
        dur = 3.0 + i * 0.4
        moon_ripples.append(
            f'      <ellipse cx="578" cy="{ry}" rx="{rx:.1f}" ry="2.0" fill="#EAE3D5" opacity="{op:.2f}">'
            f'<animate attributeName="rx" values="{rx - 4:.1f};{rx + 4:.1f};{rx - 4:.1f}" dur="{dur:.2f}s" repeatCount="indefinite"/>'
            f"</ellipse>"
        )

    # Feeding ripples (base rings + extra ring when fed > 7)
    ripple_spots = [
        (595, 344, 14, 24, "3.6s", "0s"),
        (595, 344, 21, 32, "3.6s", "-1.8s"),
        (462, 350, 12, 20, "4.2s", "-0.9s"),
        (718, 348, 15, 24, "4.5s", "-2.1s"),
    ]
    if koi_fed > 7:
        ripple_spots.append((545, 366, 16, 26, "3.2s", "-1.1s"))

    ripple_nodes = []
    for cx, cy, init_rx, max_rx, dur, begin in ripple_spots:
        init_ry = init_rx * 0.38
        max_ry = max_rx * 0.38
        ripple_nodes.append(
            f'    <ellipse cx="{cx}" cy="{cy}" rx="{init_rx}" ry="{init_ry:.1f}" fill="none" stroke="#9BB6C7" stroke-width="0.9" opacity="0.34">'
            f'<animate attributeName="rx" values="4;{max_rx}" dur="{dur}" begin="{begin}" repeatCount="indefinite"/>'
            f'<animate attributeName="ry" values="1.6;{max_ry:.1f}" dur="{dur}" begin="{begin}" repeatCount="indefinite"/>'
            f'<animate attributeName="opacity" values="0.55;0" dur="{dur}" begin="{begin}" repeatCount="indefinite"/>'
            f"</ellipse>"
        )

    koi1 = _render_koi_fish(
        name="koi-kohaku",
        start_x=450,
        start_y=334,
        body_color="#FAF8F5",
        spot_color="#D97757",
        fin_color="#EAE3D5",
        scale=1.22,
        rel_motion_path="M 0 0 C 55 -18, 145 -18, 200 2 C 235 16, 170 30, 82 26 C 0 22, -32 14, 0 0 Z",
        motion_dur=f"{15.0 * speed_boost:.1f}s",
        tail_dur="1.05s",
        begin_offset="-2s",
    )
    koi2 = _render_koi_fish(
        name="koi-yamabuki",
        start_x=680,
        start_y=324,
        body_color="#E8B86D",
        spot_color="#D97757",
        fin_color="#F7DDA6",
        scale=1.10,
        rel_motion_path="M 0 0 C 48 -4, 92 10, 66 28 C 36 44, -46 36, -78 16 C -100 2, -52 -4, 0 0 Z",
        motion_dur=f"{18.2 * speed_boost:.1f}s",
        tail_dur="1.20s",
        begin_offset="-7s",
    )
    koi3 = _render_koi_fish(
        name="koi-showa",
        start_x=530,
        start_y=344,
        body_color="#23282E",
        spot_color="#D97757",
        fin_color="#FAF8F5",
        scale=1.02,
        rel_motion_path="M 0 0 C 38 -14, 82 -10, 76 6 C 70 18, -6 18, -40 8 C -56 2, -26 6, 0 0 Z",
        motion_dur=f"{13.4 * speed_boost:.1f}s",
        tail_dur="0.95s",
        begin_offset="-5s",
    )

    return f"""  <!-- Moonlit Winter Koi Pond -->
  <g id="winter-koi-pond">
    <!-- Outer stone bank rim -->
    <path d="M 326 322 C 352 276, 540 272, 706 286 C 824 296, 878 328, 864 368 C 846 402, 680 406, 524 400 C 378 394, 308 366, 326 322 Z" fill="#23211E"/>
    <!-- Water basin -->
    <path d="M 336 325 C 362 282, 542 278, 700 292 C 810 302, 862 330, 848 364 C 832 394, 678 398, 528 392 C 388 386, 320 362, 336 325 Z" fill="url(#pondWater)" stroke="#384E60" stroke-opacity="0.45" stroke-width="1.2"/>

    <!-- Reflections clipped inside water surface -->
    <g clip-path="url(#pondClip)">
      <ellipse cx="362" cy="336" rx="44" ry="38" fill="url(#lanternWaterGlow)" opacity="0.45"/>
{chr(10).join(lantern_ripples)}
{chr(10).join(moon_ripples)}
    </g>

    <!-- Feeding pellets & expanding ripples -->
{chr(10).join(ripple_nodes)}
    <g id="feeding-pellets" fill="#E8B86D">
      <circle cx="592" cy="343" r="1.4" opacity="0.9">
        <animate attributeName="cy" values="343;344.2;343" dur="2.1s" repeatCount="indefinite"/>
      </circle>
      <circle cx="599" cy="345" r="1.1" opacity="0.8">
        <animate attributeName="cy" values="345;343.8;345" dur="2.4s" repeatCount="indefinite"/>
      </circle>
      <circle cx="595" cy="346.5" r="1.2" opacity="0.85">
        <animate attributeName="cy" values="346.5;345.2;346.5" dur="1.9s" repeatCount="indefinite"/>
      </circle>
    </g>

    <!-- 3 Animated Swimming Koi Fish (clipped to pond basin) -->
    <g id="koi-school" clip-path="url(#pondClip)">
{koi1}
{koi2}
{koi3}
    </g>

    <!-- Shoreline river stones & frosted snow caps -->
    <g id="pond-stones">
      <ellipse cx="364" cy="296" rx="18" ry="8" fill="#322E2A"/>
      <ellipse cx="394" cy="285" rx="14" ry="6.5" fill="#2A2724"/>
      <ellipse cx="834" cy="322" rx="17" ry="8" fill="#322E2A"/>
      <ellipse cx="852" cy="344" rx="15" ry="7.5" fill="#292623"/>
      <ellipse cx="826" cy="378" rx="19" ry="7.5" fill="#312D29"/>
      <ellipse cx="788" cy="390" rx="16" ry="6.5" fill="#2A2623"/>
      <ellipse cx="428" cy="388" rx="18" ry="7" fill="#312D29"/>
      <!-- Snow caps on key stones -->
      <path d="M 351 293 Q 364 287 377 293 Q 364 295 351 293 Z" fill="#E6E0D6" opacity="0.72"/>
      <path d="M 822 319 Q 834 313 846 319 Q 834 321 822 319 Z" fill="#E6E0D6" opacity="0.7"/>
      <path d="M 812 375 Q 826 369 840 375 Q 826 377 812 375 Z" fill="#E6E0D6" opacity="0.68"/>
      <!-- Frosted winter reeds -->
      <path d="M 838 320 Q 842 296 849 282 M 843 321 Q 851 298 860 288 M 832 321 Q 830 300 825 289" fill="none" stroke="#366250" stroke-width="1.6" stroke-linecap="round"/>
      <path d="M 412 387 Q 406 366 401 354 M 418 388 Q 416 368 415 358" fill="none" stroke="#2D5A47" stroke-width="1.5" stroke-linecap="round"/>
    </g>
  </g>"""


def _render_studio_workshop(latest_ornament: dict[str, str], lights_mode: str) -> str:
    """Render the cozy wooden/shoji studio window, lamp, PCB, camera, mug, and lantern."""
    lantern_fill = "#E8B86D" if lights_mode == "warm" else ("#D97757" if lights_mode == "festive" else "#5BC4BA")
    wish_note = sanitize_wish(latest_ornament.get("note", "Merry coding & happy building!"))
    wish_tag = re.sub(r"[^A-Za-z0-9]", "", str(latest_ornament.get("tag", "DB"))).upper()[:4] or "KOI"
    wish_line = f'“{wish_note}” — {wish_tag}'
    base_wish_size = 10.5
    max_wish_w = 192.0
    measured_wish_w = measure_serif_text(wish_line, base_wish_size, style="italic")
    wish_size = (
        base_wish_size
        if measured_wish_w <= max_wish_w or measured_wish_w <= 0
        else base_wish_size * (max_wish_w / measured_wish_w)
    )
    wish_svg = render_serif_svg(
        wish_line,
        x=220,
        y=345.5 + wish_size * 0.34,
        size=wish_size,
        fill="#E6DCD0",
        style="italic",
        align="center",
    )

    return f"""  <!-- Cozy Wooden & Shoji Anime Studio Workshop -->
  <g id="cozy-studio">
    <!-- Interior background wall & wooden frame -->
    <rect x="20" y="114" width="330" height="266" rx="4" fill="url(#studioWall)"/>

    <!-- Left warm backlit Shoji sliding screen -->
    <g id="shoji-panel">
      <rect x="24" y="122" width="66" height="248" fill="#3A2B20"/>
      <rect x="27" y="125" width="60" height="242" fill="url(#shojiGlow)" opacity="0.92"/>
      <!-- Shoji wooden muntin lattice -->
      <g stroke="#241912" stroke-width="2">
        <line x1="24" y1="122" x2="90" y2="122"/>
        <line x1="24" y1="168" x2="90" y2="168"/>
        <line x1="24" y1="214" x2="90" y2="214"/>
        <line x1="24" y1="260" x2="90" y2="260"/>
        <line x1="24" y1="306" x2="90" y2="306"/>
        <line x1="24" y1="368" x2="90" y2="368"/>
        <line x1="47" y1="122" x2="47" y2="368"/>
        <line x1="68" y1="122" x2="68" y2="368"/>
        <line x1="90" y1="122" x2="90" y2="368" stroke-width="3"/>
      </g>
    </g>

    <!-- Studio wall subtle pin-up schematic & small shelf -->
    <g id="studio-wall-details" opacity="0.9">
      <rect x="172" y="144" width="62" height="44" rx="2" fill="#181512" stroke="#4D3D30" stroke-width="1.2"/>
      <path d="M 180 166 L 194 166 L 198 156 L 204 176 L 210 160 L 216 166 L 226 166" fill="none" stroke="#5B9AA9" stroke-width="1.2"/>
      <circle cx="203" cy="147" r="1.6" fill="#D97757"/>
      <line x1="252" y1="186" x2="328" y2="186" stroke="#463529" stroke-width="2.5" stroke-linecap="round"/>
      <rect x="260" y="166" width="12" height="19" rx="1" fill="#3D2C22"/>
      <rect x="274" y="162" width="10" height="23" rx="1" fill="#2D5A47"/>
      <rect x="286" y="169" width="14" height="16" rx="1" fill="#7D4533"/>
      <circle cx="313" cy="176" r="8" fill="#24201C" stroke="#E8B86D" stroke-width="1"/>
      <circle cx="313" cy="176" r="2.5" fill="#463529"/>
    </g>

    <!-- Open window glass sheen & warm lamp cone -->
    <polygon points="140,210 100,270 326,270 156,204" fill="url(#lampCone)"/>

    <!-- Studio Wooden Desk / Sill -->
    <rect x="90" y="270" width="260" height="14" fill="#4A3628"/>
    <rect x="90" y="270" width="260" height="3" fill="#735642"/>
    <rect x="90" y="284" width="260" height="90" fill="#241B15"/>
    <!-- Hand-lettered wooden wish plaque on front desk apron -->
    <g id="desk-wish-plaque">
      <title>Latest community ornament wish: {xml_escape(wish_line)}</title>
      <rect x="104" y="332" width="232" height="27" rx="5" fill="#1A1511" stroke="#46362A" stroke-width="1"/>
      <circle cx="114" cy="345.5" r="2.2" fill="#D97757"/>
      <circle cx="326" cy="345.5" r="2.2" fill="#D97757"/>
      {wish_svg}
    </g>

    <!-- Warm Glowing Desk Lamp -->
    <g id="desk-lamp">
      <ellipse cx="119" cy="268" rx="16" ry="4" fill="#2D231C" stroke="#5A4535" stroke-width="0.8"/>
      <path d="M 118 266 L 111 226 L 136 196" fill="none" stroke="#8C6B50" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>
      <circle cx="111" cy="226" r="2.8" fill="#E8B86D"/>
      <path d="M 129 194 L 154 204 L 146 218 L 122 206 Z" fill="#D97757" stroke="#A65238" stroke-width="0.9"/>
      <ellipse cx="141" cy="212" rx="11" ry="4" transform="rotate(24 141 212)" fill="#FAF8F5" opacity="0.88"/>
    </g>

    <!-- Tiny Microcontroller PCB with Blinking LED -->
    <g id="desk-pcb">
      <!-- Anti-static mat -->
      <rect x="158" y="264" width="74" height="6" rx="1.5" fill="#272A2B"/>
      <!-- Green solder-mask board -->
      <polygon points="164,266 172,248 226,248 220,266" fill="#1E523D" stroke="#E8B86D" stroke-width="0.9"/>
      <!-- USB-C port & QFN microcontroller -->
      <rect x="166" y="254" width="8" height="6" rx="1" fill="#A8A29E"/>
      <rect x="184" y="252" width="14" height="10" rx="1" fill="#181715" stroke="#B8B0A4" stroke-width="0.6"/>
      <!-- Copper traces & gold header pins -->
      <path d="M 198 255 L 208 255 M 198 259 L 210 259" stroke="#E8B86D" stroke-width="0.8"/>
      <g fill="#E8B86D">
        <circle cx="176" cy="250" r="1.1"/><circle cx="182" cy="250" r="1.1"/>
        <circle cx="188" cy="250" r="1.1"/><circle cx="194" cy="250" r="1.1"/>
        <circle cx="200" cy="250" r="1.1"/><circle cx="206" cy="250" r="1.1"/>
      </g>
      <!-- Tiny I2C OLED wave -->
      <rect x="200" y="252" width="15" height="9" rx="1" fill="#111C24" stroke="#4D6675" stroke-width="0.6"/>
      <path d="M 202 257 Q 205 253 207.5 257 T 213 257" fill="none" stroke="#63B3C4" stroke-width="0.9"/>
      <!-- Blinking status LED -->
      <circle cx="218" cy="260" r="5" fill="#D97757" opacity="0.35">
        <animate attributeName="opacity" values="0.75;0.75;0.05;0.75" keyTimes="0;0.45;0.55;1" dur="1.7s" repeatCount="indefinite"/>
      </circle>
      <circle cx="218" cy="260" r="1.9" fill="#FF926E">
        <animate attributeName="opacity" values="1;1;0.15;1" keyTimes="0;0.45;0.55;1" dur="1.7s" repeatCount="indefinite"/>
      </circle>
    </g>

    <!-- Street Photography Camera Silhouette -->
    <g id="desk-camera">
      <rect x="237" y="245" width="52" height="25" rx="3" fill="#1D1A18" stroke="#46403B" stroke-width="0.8"/>
      <rect x="237" y="245" width="52" height="7.5" rx="2" fill="#B5ACA0"/>
      <rect x="245" y="241" width="12" height="4.5" rx="1" fill="#8C847A"/>
      <circle cx="280" cy="243" r="2.2" fill="#D97757"/>
      <rect x="243" y="247" width="8" height="4" rx="0.8" fill="#2A3238"/>
      <!-- Prime lens barrel & coated glass glint -->
      <circle cx="265" cy="259" r="10.5" fill="#2B2724" stroke="#9C948A" stroke-width="1.2"/>
      <circle cx="265" cy="259" r="7.2" fill="#14181D" stroke="#5B9AA9" stroke-width="0.8"/>
      <path d="M 261 255 A 5.5 5.5 0 0 1 268 254" fill="none" stroke="#E8B86D" stroke-width="1.1" stroke-linecap="round"/>
      <circle cx="263" cy="257" r="1.4" fill="#FAF8F5" opacity="0.6"/>
    </g>

    <!-- Steaming Ceramic Mug -->
    <g id="desk-mug">
      <path d="M 326 250 C 334 250, 334 263, 326 263" fill="none" stroke="#D97757" stroke-width="2.4" stroke-linecap="round"/>
      <rect x="303" y="245" width="24" height="25" rx="3.5" fill="#C96444"/>
      <ellipse cx="315" cy="245.5" rx="12" ry="3.2" fill="#FAF8F5" opacity="0.85"/>
      <ellipse cx="315" cy="246" rx="10" ry="2.2" fill="#2C1D14"/>
      <!-- Animated rising steam wisps -->
      <path d="M 310 241 Q 306 233 311 226 Q 315 220 311 213" fill="none" stroke="#FAF8F5" stroke-width="1.3" stroke-linecap="round">
        <animate attributeName="opacity" values="0;0.52;0" dur="3.6s" repeatCount="indefinite"/>
        <animateTransform attributeName="transform" type="translate" values="0 4;0 -10" dur="3.6s" repeatCount="indefinite"/>
      </path>
      <path d="M 318 240 Q 322 232 317 224 Q 314 218 318 210" fill="none" stroke="#EAE3D5" stroke-width="1.1" stroke-linecap="round">
        <animate attributeName="opacity" values="0;0.44;0" dur="4.2s" begin="-1.6s" repeatCount="indefinite"/>
        <animateTransform attributeName="transform" type="translate" values="0 4;0 -12" dur="4.2s" begin="-1.6s" repeatCount="indefinite"/>
      </path>
    </g>

    <!-- Timber Porch Pillars & Eave Roof with Snow -->
    <rect x="342" y="120" width="12" height="258" fill="#2B1F17"/>
    <rect x="18" y="114" width="10" height="266" fill="#2B1F17"/>
    <path d="M 10 118 L 382 118 L 368 104 L 18 104 Z" fill="#32241B" stroke="#4D392B" stroke-width="1"/>
    <path d="M 16 105 Q 110 98 200 104 Q 290 98 370 105 Q 373 111 362 111 L 20 111 Q 12 111 16 105 Z" fill="#E6E0D6" opacity="0.88"/>

    <!-- Hanging Paper Lantern (Chochin) under Veranda Eave -->
    <g id="veranda-lantern">
      <animateTransform attributeName="transform" type="rotate" values="-2.4 362 118;2.4 362 118;-2.4 362 118" dur="5.8s" repeatCount="indefinite"/>
      <line x1="362" y1="118" x2="362" y2="142" stroke="#181715" stroke-width="1.3"/>
      <circle cx="362" cy="159" r="36" fill="url(#lanternHalo)"/>
      <rect x="355" y="140" width="14" height="3.5" rx="1" fill="#221914"/>
      <ellipse cx="362" cy="159" rx="12.5" ry="17" fill="{lantern_fill}"/>
      <ellipse cx="362" cy="159" rx="8.5" ry="12" fill="#FAF8F5" opacity="0.32"/>
      <path d="M 350 153 Q 362 156 374 153 M 349.5 159 Q 362 162 374.5 159 M 350.5 165 Q 362 168 373.5 165" fill="none" stroke="#8C4128" stroke-width="0.7" opacity="0.65"/>
      <rect x="355" y="174.5" width="14" height="3.5" rx="1" fill="#221914"/>
      <line x1="362" y1="178" x2="362" y2="188" stroke="#D97757" stroke-width="1.3"/>
    </g>

    <!-- Snow-topped porch base anchored cleanly to upper-scene divider -->
    <path d="M 16 378 Q 110 370 190 377 Q 280 370 356 380 L 356 412 L 16 412 Z" fill="#1D1916"/>
    <path d="M 20 378 Q 95 370 175 378 Q 260 371 346 379 Q 332 386 260 384 Q 160 388 20 383 Z" fill="#DED8CE" opacity="0.78"/>
  </g>"""


def _render_snow_layer(snow_mode: str) -> str:
    """Render animated snowfall layer (gentle, flurry, or calm clear)."""
    if snow_mode == "clear":
        return '  <g id="snow-layer" data-mode="clear"/>'

    count = 24 if snow_mode == "gentle" else 52
    drift_x = -14 if snow_mode == "gentle" else -68
    base_dur = 8.5 if snow_mode == "gentle" else 4.8

    nodes = [f'  <g id="snow-layer" data-mode="{snow_mode}">']
    for i in range(count):
        sx = 14 + ((i * 137 + 41) % 872)
        sy = 16 + ((i * 73 + 29) % 368)
        r = 1.2 + (i % 4) * 0.42
        op = 0.34 + (i % 5) * 0.11
        dur = base_dur + (i % 6) * 0.75
        begin = -((i * 1.13) % dur)
        sway = ((i % 3) - 1) * 10
        dx_start = -(drift_x + sway) * 0.35
        dx_end = drift_x + sway
        nodes.append(
            f'    <circle cx="{sx}" cy="{sy}" r="{r:.2f}" fill="#FAF8F5" opacity="{op:.2f}">'
            f'<animateTransform attributeName="transform" type="translate" '
            f'values="{dx_start:.1f} {-sy - 14:.1f};{dx_end:.1f} {422 - sy:.1f}" '
            f'dur="{dur:.2f}s" begin="{begin:.2f}s" repeatCount="indefinite"/>'
            f"</circle>"
        )
    nodes.append("  </g>")
    return "\n".join(nodes)


def generate_sanctuary_svg(state: dict) -> str:
    """Render the unified 900x520 Winter Koi Sanctuary, Workshop & editorial bio SVG."""
    st = normalize_state(state)
    rev = st["revision"]
    lights_mode = st["lights"]
    snow_mode = st["snow"]
    koi_fed = st["koi_fed"]
    last_visitor = st["last_visitor"]
    ornaments = st["ornaments"]

    latest_ornament = ornaments[-1] if ornaments else DEFAULT_STATE["ornaments"][0]

    header_title = render_serif_svg(
        "Buddhadeb Banik",
        x=34,
        y=50,
        size=28,
        fill="#FAF8F5",
        style="semibold",
        align="left",
    )
    header_subtitle = render_serif_svg(
        "Silicon by day, light after dark — firmware, PCBs & street frames",
        x=34,
        y=73,
        size=12.5,
        fill="#D6C8B8",
        style="italic",
        align="left",
    )

    bio_line1 = "ECE undergrad at DSCE Bengaluru (’29) and Point Blank Club contributor."
    bio_line2 = (
        "Bare-metal C firmware, custom KiCad boards & edge vision by day; "
        "street frames behind the viewfinder at night."
    )
    bio_line1_svg = render_serif_svg(
        bio_line1,
        x=34,
        y=441,
        size=13.5,
        fill="#F2ECE2",
        style="regular",
        align="left",
    )
    bio_line2_svg = render_serif_svg(
        bio_line2,
        x=34,
        y=462,
        size=13.0,
        fill="#D6C8B8",
        style="italic",
        align="left",
    )

    left_status = (
        f"Lights: {lights_mode.title()} · Snow: {snow_mode.title()} · "
        f"Koi Fed: {koi_fed} · Ornaments: {len(ornaments)}/{MAX_ORNAMENTS}"
    )
    left_size = 11.2
    left_w = measure_serif_text(left_status, left_size, style="regular")

    right_x = 876.0
    left_x = 38.0
    min_gap = 28.0
    max_right_w = max(140.0, right_x - (left_x + left_w + min_gap))

    def _format_right_status(handle: str) -> str:
        return f"Last visitor: @{handle} · Click a lantern below"

    display_visitor = last_visitor
    right_size = 11.2
    right_status = _format_right_status(display_visitor)
    while (
        len(display_visitor) > 4
        and measure_serif_text(right_status, right_size, style="italic") > max_right_w
    ):
        display_visitor = display_visitor[:-1]
        right_status = _format_right_status(f"{display_visitor}...")

    right_w = measure_serif_text(right_status, right_size, style="italic")
    if right_w > max_right_w and right_w > 0:
        right_size = right_size * (max_right_w / right_w)

    footer_left_svg = render_serif_svg(
        left_status,
        x=left_x,
        y=503.5,
        size=left_size,
        fill="#CEC6BA",
        style="regular",
        align="left",
    )
    footer_right_svg = render_serif_svg(
        right_status,
        x=right_x,
        y=503.5,
        size=right_size,
        fill="#A69D91",
        style="italic",
        align="right",
    )

    dot_color = (
        "#E8B86D"
        if lights_mode == "warm"
        else ("#D97757" if lights_mode == "festive" else "#4FD1C5")
    )

    stars_aurora = _render_stars_and_aurora(lights_mode, snow_mode)
    pine_tree = _render_pine_tree(lights_mode, ornaments)
    pond = _render_pond(koi_fed, lights_mode)
    studio = _render_studio_workshop(latest_ornament, lights_mode)
    snow_layer = _render_snow_layer(snow_mode)

    svg = f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 520" width="900" height="520" role="img" aria-label="Buddhadeb Banik Winter Koi Sanctuary and Cozy Workshop">
  <title>Buddhadeb Banik — Winter Koi Sanctuary (Rev #{rev})</title>
  <defs>
    <clipPath id="sceneClip">
      <rect x="1" y="1" width="898" height="518" rx="15"/>
    </clipPath>
    <clipPath id="upperSceneClip">
      <rect x="0" y="0" width="900" height="412"/>
    </clipPath>
    <clipPath id="pondClip">
      <path d="M 336 325 C 362 282, 542 278, 700 292 C 810 302, 862 330, 848 364 C 832 394, 678 398, 528 392 C 388 386, 320 362, 336 325 Z"/>
    </clipPath>

    <linearGradient id="skyGrad" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#141618"/>
      <stop offset="58%" stop-color="#1B2027"/>
      <stop offset="100%" stop-color="#22262A"/>
    </linearGradient>

    <linearGradient id="studioWall" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#251D17"/>
      <stop offset="100%" stop-color="#1A1512"/>
    </linearGradient>

    <linearGradient id="shojiGlow" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#A87042"/>
      <stop offset="50%" stop-color="#7D522E"/>
      <stop offset="100%" stop-color="#4A301D"/>
    </linearGradient>

    <radialGradient id="lampCone" cx="15%" cy="15%" r="85%">
      <stop offset="0%" stop-color="#E8B86D" stop-opacity="0.38"/>
      <stop offset="48%" stop-color="#D97757" stop-opacity="0.16"/>
      <stop offset="100%" stop-color="#181715" stop-opacity="0"/>
    </radialGradient>

    <radialGradient id="moonHalo" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#FAF8F5" stop-opacity="0.36"/>
      <stop offset="42%" stop-color="#E8B86D" stop-opacity="0.12"/>
      <stop offset="100%" stop-color="#1B2027" stop-opacity="0"/>
    </radialGradient>

    <radialGradient id="lanternHalo" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#E8B86D" stop-opacity="0.62"/>
      <stop offset="45%" stop-color="#D97757" stop-opacity="0.24"/>
      <stop offset="100%" stop-color="#181715" stop-opacity="0"/>
    </radialGradient>

    <radialGradient id="lanternWaterGlow" cx="50%" cy="45%" r="55%">
      <stop offset="0%" stop-color="#E8B86D" stop-opacity="0.5"/>
      <stop offset="60%" stop-color="#D97757" stop-opacity="0.18"/>
      <stop offset="100%" stop-color="#131E28" stop-opacity="0"/>
    </radialGradient>

    <radialGradient id="starHalo" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#FAF8F5" stop-opacity="0.72"/>
      <stop offset="45%" stop-color="#E8B86D" stop-opacity="0.28"/>
      <stop offset="100%" stop-color="#181715" stop-opacity="0"/>
    </radialGradient>

    <radialGradient id="pondWater" cx="55%" cy="45%" r="60%">
      <stop offset="0%" stop-color="#1E2D3A"/>
      <stop offset="65%" stop-color="#15202A"/>
      <stop offset="100%" stop-color="#0F171F"/>
    </radialGradient>

    <linearGradient id="auroraCurtain1" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#4FD1C5" stop-opacity="0"/>
      <stop offset="35%" stop-color="#4FD1C5" stop-opacity="0.34"/>
      <stop offset="70%" stop-color="#7CC6E8" stop-opacity="0.28"/>
      <stop offset="100%" stop-color="#B794F4" stop-opacity="0"/>
    </linearGradient>

    <linearGradient id="auroraCurtain2" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#68D391" stop-opacity="0"/>
      <stop offset="40%" stop-color="#7CC6E8" stop-opacity="0.26"/>
      <stop offset="80%" stop-color="#B794F4" stop-opacity="0.32"/>
      <stop offset="100%" stop-color="#4FD1C5" stop-opacity="0"/>
    </linearGradient>

    <linearGradient id="editorialBg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#1F1C19"/>
      <stop offset="55%" stop-color="#1C1A17"/>
      <stop offset="100%" stop-color="#181613"/>
    </linearGradient>
  </defs>

  <rect width="900" height="520" rx="16" fill="#1C1A17"/>

  <g clip-path="url(#sceneClip)">
    <!-- Upper Winter Workshop & Koi Pond Illustration (~412px) -->
    <g id="upper-workshop-scene" clip-path="url(#upperSceneClip)">
      <!-- Night Sky & Distant Ridge -->
      <rect x="0" y="0" width="900" height="412" fill="url(#skyGrad)"/>

{stars_aurora}

      <!-- Luminous Winter Moon -->
      <g id="winter-moon">
        <circle cx="578" cy="64" r="68" fill="url(#moonHalo)"/>
        <circle cx="578" cy="64" r="21" fill="#FAF8F5"/>
        <circle cx="572" cy="59" r="4.2" fill="#EAE3D5" opacity="0.75"/>
        <circle cx="585" cy="68" r="5.5" fill="#E6DEC8" opacity="0.65"/>
        <circle cx="580" cy="54" r="2.5" fill="#EAE3D5" opacity="0.7"/>
      </g>

      <!-- Distant Misty Pine & Mountain Horizon -->
      <path d="M 320 264 L 415 212 L 500 242 L 605 198 L 712 238 L 818 206 L 900 236 L 900 308 L 320 308 Z" fill="#1C2128"/>
      <path d="M 320 278 Q 450 250 580 266 T 900 262 L 900 412 L 320 412 Z" fill="#1A1D1F"/>
      <!-- Snow meadow around pine & pond -->
      <path d="M 0 374 Q 140 364 340 288 Q 520 268 690 278 Q 815 282 900 296 L 900 412 L 0 412 Z" fill="#232526"/>

{pond}

{pine_tree}

{snow_layer}

{studio}

      <!-- Editorial Serif Header (Top-Left Calm Zone) -->
      <g id="editorial-header">
        {header_title}
        {header_subtitle}
        <line x1="34" y1="84" x2="108" y2="84" stroke="#D97757" stroke-width="1.8" stroke-linecap="round"/>
        <circle cx="116" cy="84" r="2" fill="#E8B86D"/>
      </g>
    </g>

    <!-- Continuous Lower Editorial Bio & Pond Status Band -->
    <g id="editorial-lower-band">
      <rect x="0" y="412" width="900" height="108" fill="url(#editorialBg)"/>
      <line x1="0" y1="412" x2="900" y2="412" stroke="#332F2A" stroke-width="1"/>
      <rect x="22" y="427" width="2.8" height="36" rx="1.4" fill="#D97757" opacity="0.9"/>
      {bio_line1_svg}
      {bio_line2_svg}
      <line x1="22" y1="481" x2="878" y2="481" stroke="#2D2924" stroke-width="1"/>
      <circle cx="26" cy="500" r="3.2" fill="{dot_color}">
        <animate attributeName="opacity" values="0.6;1;0.6" dur="2.8s" repeatCount="indefinite"/>
      </circle>
      {footer_left_svg}
      {footer_right_svg}
    </g>
  </g>

  <rect x="0.75" y="0.75" width="898.5" height="518.5" rx="15.25" fill="none" stroke="#332F2A" stroke-width="1.5"/>
</svg>
"""
    return svg


def _button_icon_svg(kind: str, ix: float, iy: float) -> str:
    """Return a minimal vector icon centered near (ix, iy) for an action button."""
    if kind == "lights":
        return f"""  <g transform="translate({ix:.1f}, {iy:.1f})">
    <circle cx="0" cy="-1" r="8.5" fill="#E8B86D" opacity="0.18"/>
    <path d="M 0 -7 C -3.8 -7 -6 -4.4 -6 -1.4 C -6 1 -4.4 2.5 -3.4 4.2 L 3.4 4.2 C 4.4 2.5 6 1 6 -1.4 C 6 -4.4 3.8 -7 0 -7 Z" fill="#E8B86D"/>
    <rect x="-2.6" y="4.8" width="5.2" height="2.4" rx="1" fill="#D97757"/>
    <path d="M 0 -10.5 L 0 -9 M -8 -4 L -9.5 -4.8 M 8 -4 L 9.5 -4.8" stroke="#E8B86D" stroke-width="1.2" stroke-linecap="round"/>
  </g>"""
    if kind == "snow":
        return f"""  <g transform="translate({ix:.1f}, {iy:.1f})" stroke="#C7DAE2" stroke-width="1.35" stroke-linecap="round">
    <line x1="0" y1="-7.5" x2="0" y2="7.5"/>
    <line x1="-6.5" y1="-3.75" x2="6.5" y2="3.75"/>
    <line x1="-6.5" y1="3.75" x2="6.5" y2="-3.75"/>
    <circle cx="0" cy="0" r="1.8" fill="#FAF8F5" stroke="none"/>
  </g>"""
    if kind == "koi":
        return f"""  <g transform="translate({ix:.1f}, {iy:.1f})">
    <ellipse cx="0" cy="5.5" rx="8" ry="2" fill="none" stroke="#5B9AA9" stroke-width="1" opacity="0.7"/>
    <path d="M 8 -1 C 5 -5, -1 -5.2, -6 -1.5 C -8.5 -3.5, -10.5 -4.2, -11.5 -2.2 C -10 -0.8, -10 0.8, -11.5 2.2 C -10.5 4.2, -8.5 3.5, -6 1.5 C -1 5.2, 5 5, 8 -1 Z" fill="#D97757"/>
    <path d="M 4 -2 C 2 -4, -2 -3.6, -3.5 -1.4 C -1.5 0, 1.8 -0.2, 4 -2 Z" fill="#FAF8F5" opacity="0.9"/>
    <circle cx="5" cy="-1.8" r="0.8" fill="#181715"/>
  </g>"""
    return f"""  <g transform="translate({ix:.1f}, {iy:.1f})">
    <line x1="0" y1="-8.5" x2="0" y2="-5.5" stroke="#E8B86D" stroke-width="1.2"/>
    <rect x="-2.2" y="-6.2" width="4.4" height="2.2" rx="0.7" fill="#E8B86D"/>
    <circle cx="0" cy="1.2" r="6.4" fill="#5B9AA9"/>
    <path d="M -3.5 -1.5 A 4.2 4.2 0 0 1 2 -2.6" fill="none" stroke="#FAF8F5" stroke-width="1.1" stroke-linecap="round" opacity="0.75"/>
    <circle cx="4.5" cy="-5.2" r="1.4" fill="#E8B86D"/>
  </g>"""


def generate_button_svg(kind: str, label: str, accent: str) -> str:
    """Render a crisp 225x44 flush editorial serif action button SVG."""
    font_size = 13.5
    text_w = measure_serif_text(label, font_size, style="semibold")
    icon_w = 18.0
    gap = 9.0
    total_content = icon_w + gap + text_w
    left_x = (225.0 - total_content) / 2.0
    icon_cx = left_x + icon_w / 2.0
    text_x = left_x + icon_w + gap

    label_svg = render_serif_svg(
        label,
        x=text_x,
        y=26.4,
        size=font_size,
        fill="#FAF8F5",
        style="semibold",
        align="left",
    )
    icon_svg = _button_icon_svg(kind, icon_cx, 22.0)

    return f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 225 44" width="225" height="44" role="img" aria-label="{xml_escape(label)}">
  <title>{xml_escape(label)}</title>
  <defs>
    <linearGradient id="btnBg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#1F1C19"/>
      <stop offset="55%" stop-color="#1C1A17"/>
      <stop offset="100%" stop-color="#181613"/>
    </linearGradient>
  </defs>
  <rect x="1.5" y="1.5" width="222" height="41" rx="10" fill="url(#btnBg)" stroke="#332F2A" stroke-width="1.2"/>
  <line x1="16" y1="2.8" x2="209" y2="2.8" stroke="{accent}" stroke-opacity="0.48" stroke-width="1.1" stroke-linecap="round"/>
{icon_svg}
  {label_svg}
</svg>
"""


def generate_link_svg(label: str, accent: str) -> str:
    """Render a crisp 128x36 flush editorial serif footer link pill SVG."""
    font_size = 12.5
    text_w = measure_serif_text(label, font_size, style="semibold")
    dot_diameter = 4.4
    gap = 7.0
    total_content = dot_diameter + gap + text_w
    left_x = (128.0 - total_content) / 2.0
    dot_cx = left_x + dot_diameter / 2.0
    text_x = left_x + dot_diameter + gap

    label_svg = render_serif_svg(
        label,
        x=text_x,
        y=22.0,
        size=font_size,
        fill="#FAF8F5",
        style="semibold",
        align="left",
    )

    return f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 36" width="128" height="36" role="img" aria-label="{xml_escape(label)}">
  <title>{xml_escape(label)}</title>
  <defs>
    <linearGradient id="linkBg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#1F1C19"/>
      <stop offset="55%" stop-color="#1C1A17"/>
      <stop offset="100%" stop-color="#181613"/>
    </linearGradient>
  </defs>
  <rect x="1.5" y="1.5" width="125" height="33" rx="8.5" fill="url(#linkBg)" stroke="#332F2A" stroke-width="1.2"/>
  <line x1="13" y1="2.6" x2="115" y2="2.6" stroke="{accent}" stroke-opacity="0.4" stroke-width="1" stroke-linecap="round"/>
  <circle cx="{dot_cx:.2f}" cy="18.0" r="4.4" fill="{accent}" opacity="0.2"/>
  <circle cx="{dot_cx:.2f}" cy="18.0" r="2.2" fill="{accent}"/>
  {label_svg}
</svg>
"""


def generate_git_koi_card_svg() -> str:
    """Render a 900x50 editorial #1C1A17 card header holder for koi/koi.gif."""
    title_svg = render_serif_svg(
        "Commit-Grown Git Koi",
        x=30,
        y=30.5,
        size=16.5,
        fill="#FAF8F5",
        style="semibold",
        align="left",
    )
    title_w = measure_serif_text("Commit-Grown Git Koi", 16.5, style="semibold")
    sub_x = 30.0 + title_w + 16.0
    sub_svg = render_serif_svg(
        "Hatched from live contribution activity via yalongwastaken/git-koi",
        x=sub_x,
        y=30.0,
        size=12.0,
        fill="#CFC6BA",
        style="italic",
        align="left",
    )
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 50" width="900" height="50" role="img" aria-label="Commit-Grown Git Koi">
  <title>Commit-Grown Git Koi</title>
  <defs>
    <linearGradient id="koiCardBg" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#1F1C19"/>
      <stop offset="55%" stop-color="#1C1A17"/>
      <stop offset="100%" stop-color="#181613"/>
    </linearGradient>
  </defs>
  <rect x="0.75" y="0.75" width="898.5" height="48.5" rx="12" fill="url(#koiCardBg)" stroke="#332F2A" stroke-width="1.2"/>
  <rect x="14" y="13" width="3.2" height="24" rx="1.6" fill="#E8B86D" opacity="0.92"/>
  {title_svg}
  {sub_svg}
  <g transform="translate(848, 25)">
    <path d="M 12 0 C 8 -5.5, -1 -5.8, -8 -1.8 C -11 -4.2, -13.5 -5, -15 -2.5 C -13 -0.8, -13 0.8, -15 2.5 C -13.5 5, -11 4.2, -8 1.8 C -1 5.8, 8 5.5, 12 0 Z" fill="#E8B86D"/>
    <path d="M 6 -1.5 C 3 -4.2, -2 -3.8, -4.5 -1.4 C -2 0.2, 2.5 0, 6 -1.5 Z" fill="#D97757" opacity="0.88"/>
    <circle cx="7.8" cy="-1.8" r="0.9" fill="#181715"/>
  </g>
</svg>
"""


def write_svg_verified(path: str, content: str) -> None:
    """Write an SVG file and verify it parses cleanly as XML with zero <text> nodes."""
    root = ET.fromstring(content)
    for elem in root.iter():
        local_name = elem.tag.rsplit("}", 1)[-1].lower()
        if local_name in ("text", "tspan", "textpath"):
            raise AssertionError(f"{path}: forbidden <{local_name}> element found")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(content)


def generate_all_svgs(state: dict) -> list[str]:
    """Prune old sanctuary SVGs and write sanctuary-<rev>.svg, buttons, and footer link SVGs."""
    os.makedirs(ASSETS_DIR, exist_ok=True)
    rev = normalize_state(state)["revision"]

    for old_path in glob.glob(os.path.join(ASSETS_DIR, "sanctuary-*.svg")):
        os.remove(old_path)

    written: list[str] = []
    sanctuary_path = os.path.join(ASSETS_DIR, f"sanctuary-{rev}.svg")
    write_svg_verified(sanctuary_path, generate_sanctuary_svg(state))
    written.append(sanctuary_path)

    buttons = (
        ("lights", "btn_lights.svg", "Toggle Lights", "#E8B86D"),
        ("snow", "btn_snow.svg", "Cycle Snow", "#9AC0CE"),
        ("koi", "btn_koi.svg", "Feed the Koi", "#D97757"),
        ("ornament", "btn_ornament.svg", "Hang Ornament", "#5B9AA9"),
    )
    for kind, filename, label, accent in buttons:
        btn_path = os.path.join(ASSETS_DIR, filename)
        write_svg_verified(btn_path, generate_button_svg(kind, label, accent))
        written.append(btn_path)

    links = (
        ("link_github.svg", "GitHub", "#D97757"),
        ("link_portfolio.svg", "Portfolio", "#E8B86D"),
        ("link_linkedin.svg", "LinkedIn", "#D97757"),
        ("link_youtube.svg", "YouTube", "#E8B86D"),
        ("link_instagram.svg", "Instagram", "#D97757"),
        ("link_leetcode.svg", "LeetCode", "#E8B86D"),
        ("link_codechef.svg", "CodeChef", "#D97757"),
    )
    for filename, label, accent in links:
        link_path = os.path.join(ASSETS_DIR, filename)
        write_svg_verified(link_path, generate_link_svg(label, accent))
        written.append(link_path)

    if os.path.isfile(KOI_GIF_PATH):
        koi_card_path = os.path.join(ASSETS_DIR, "sanctuary-koi.svg")
        write_svg_verified(koi_card_path, generate_git_koi_card_svg())
        written.append(koi_card_path)

    return written


def _replace_between_markers(content: str, start_marker: str, end_marker: str, inner: str) -> str:
    """Replace content between exact HTML comment markers while preserving markers."""
    s_idx = content.find(start_marker)
    e_idx = content.find(end_marker)
    if s_idx == -1 or e_idx == -1 or e_idx < s_idx:
        return content
    before = content[: s_idx + len(start_marker)]
    after = content[e_idx:]
    return f"{before}\n{inner}\n{after}"


def update_readme_scene(rev: int) -> bool:
    """Update sanctuary scene (and optional koi/koi.gif) markers in README.md if present."""
    if not os.path.isfile(README_PATH):
        print("README.md not found; skipping marker replacement.")
        return False

    with open(README_PATH, "r", encoding="utf-8") as fh:
        content = fh.read()

    new_content = content

    if SANCTUARY_START_MARKER in new_content and SANCTUARY_END_MARKER in new_content:
        s_idx = new_content.find(SANCTUARY_START_MARKER) + len(SANCTUARY_START_MARKER)
        e_idx = new_content.find(SANCTUARY_END_MARKER)
        existing_slice = new_content[s_idx:e_idx]
        if "assets/sanctuary-" in existing_slice and "<img" in existing_slice:
            updated_slice = re.sub(
                r"assets/sanctuary-\d+\.svg",
                f"assets/sanctuary-{rev}.svg",
                existing_slice,
            )
            new_content = new_content[:s_idx] + updated_slice + new_content[e_idx:]
        else:
            scene_block = (
                '<p align="center">\n'
                f'  <img src="assets/sanctuary-{rev}.svg" alt="Buddhadeb\'s Winter Koi Workshop" width="100%" />\n'
                "</p>"
            )
            new_content = _replace_between_markers(
                new_content, SANCTUARY_START_MARKER, SANCTUARY_END_MARKER, scene_block
            )
    else:
        print("Sanctuary markers absent in README.md; skipping marker replacement.")

    if (
        os.path.isfile(KOI_GIF_PATH)
        and KOI_START_MARKER in new_content
        and KOI_END_MARKER in new_content
    ):
        koi_block = (
            '<p align="center">\n'
            '  <img src="assets/sanctuary-koi.svg" alt="Commit-Grown Git Koi" width="100%" /><br/>\n'
            '  <img src="koi/koi.gif" alt="Commit-grown Git Koi" width="220" />\n'
            "</p>"
        )
        new_content = _replace_between_markers(
            new_content, KOI_START_MARKER, KOI_END_MARKER, koi_block
        )

    if new_content != content:
        with open(README_PATH, "w", encoding="utf-8") as fh:
            fh.write(new_content)
        print("Updated README.md markers cleanly.")
        return True

    return False


update_readme_markers = update_readme_scene


def main(argv: list[str] | None = None) -> int:
    """CLI entry point for asset generation and interactive pond updates."""
    parser = argparse.ArgumentParser(
        description="Generate Winter Koi Sanctuary SVG assets, buttons, and footer links."
    )
    parser.add_argument(
        "--from-issue",
        action="store_true",
        help="Read pond action from ISSUE_* env vars, update pond_state.json, and regenerate.",
    )
    parser.add_argument(
        "--no-readme",
        "--skip-readme",
        dest="skip_readme",
        action="store_true",
        help="Skip updating README.md markers after generating SVG assets.",
    )
    args = parser.parse_args(argv)

    state = load_pond_state()

    if args.from_issue:
        action, wish, visitor, issue_num = extract_issue_payload()
        state = apply_pond_action(state, action, wish, visitor)
        save_pond_state(state)
        print(
            f"Applied pond action '{action}' from @{visitor}"
            + (f" (issue #{issue_num})" if issue_num else "")
            + f" -> rev #{state['revision']}"
        )

    written = generate_all_svgs(state)
    for path in written:
        print(f"Generated {os.path.relpath(path, REPO_ROOT)}")

    if not args.skip_readme:
        update_readme_scene(state["revision"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
