#!/usr/bin/env python3
"""Generate unified Source Serif 4 editorial cards for Buddhadeb-ss.

Generates 8 matching 436x172 editorial project/community cards forming a 4x2
grid plus 1 full-width 900x84 archive card (`assets/card_archive.svg`).
Every character is rendered via ``scripts/serif_text.py`` (Source Serif 4
vector outlines) with zero ``<text>`` elements anywhere.
"""

from __future__ import annotations

from dataclasses import dataclass
import os
import sys
from typing import Callable
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, ".."))
ASSETS_DIR = os.path.join(REPO_ROOT, "assets")

if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from serif_text import measure_serif_text, render_serif_svg  # noqa: E402

CARD_W = 436
CARD_H = 172
ART_X = 326
ART_Y = 38
ART_SIZE = 96
TEXT_X = 22
TEXT_MAX_RIGHT = 310  # >= 16px clear gap before ART_X (326)

ARCHIVE_W = 900
ARCHIVE_H = 84
ARCHIVE_ART_X = 825
ARCHIVE_ART_Y = 13
ARCHIVE_ART_SIZE = 58
ARCHIVE_TEXT_X = 24
ARCHIVE_MAX_RIGHT = 805  # >= 20px clear gap before ARCHIVE_ART_X (825)

EYEBROW_SIZE = 10.5
TITLE_SIZE = 18.5
SUBTITLE_SIZE = 12.5
DESC_SIZE = 12.2
STACK_SIZE = 11.5

ARCHIVE_TITLE_SIZE = 17.0
ARCHIVE_LIST_SIZE = 12.0
ARCHIVE_CTA_SIZE = 12.2

BG_CHARCOAL = "#1C1A17"
BORDER_SUBTLE = "#332F2A"
TEXT_ALABASTER = "#FAF8F5"
TEXT_DESC = "#DFDBD4"
TEXT_MUTED = "#A8A29E"
ACCENT_TERRACOTTA = "#D97757"
ACCENT_GOLD = "#E8B86D"


def _xml_text(value: str) -> str:
    """Escape text node content safely for XML/SVG."""
    return escape(value, {'"': "&quot;", "'": "&apos;"})


def _xml_attr(value: str) -> str:
    """Escape attribute values safely for double-quoted XML attributes."""
    return escape(value, {'"': "&quot;", "'": "&apos;"})


@dataclass(frozen=True)
class CardSpec:
    """Specification for one 436x172 editorial project or community card."""

    filename: str
    eyebrow: str
    title: str
    subtitle: str
    accent: str
    lines: tuple[str, str, str]
    stack: str
    artwork: Callable[[str], str]
    extra_defs: str = ""


def _art_tinycv(accent: str) -> str:
    """Camera lens + Xtensa QFN chip vector micro-illustration (0..96)."""
    return f"""
      <!-- Subtle CV reticle brackets -->
      <path d="M8 15 L8 8 L15 8 M81 8 L88 8 L88 15 M8 81 L8 88 L15 88 M88 81 L88 88 L81 88"
            fill="none" stroke="#3D3730" stroke-width="1.2" stroke-linecap="round"/>

      <!-- Traces linking camera sensor to Xtensa chip -->
      <path d="M47 61 L47 67 L54 67 M60 49 L67 49 L67 54"
            fill="none" stroke="{accent}" stroke-width="1.1" stroke-opacity="0.75" stroke-linecap="round"/>

      <!-- OV3660 Camera Module housing -->
      <rect x="17" y="17" width="46" height="46" rx="8" fill="#23201C" stroke="#4D463E" stroke-width="1.2"/>
      <circle cx="56" cy="24" r="1.9" fill="{accent}"/>

      <!-- Concentric optical lens assembly -->
      <circle cx="40" cy="40" r="18" fill="#141210" stroke="#A8A29E" stroke-width="1.3"/>
      <circle cx="40" cy="40" r="14" fill="#181614" stroke="{accent}" stroke-width="1.1" stroke-opacity="0.85"/>
      <circle cx="40" cy="40" r="10.2" fill="url(#tinycv-lens)" stroke="#5B9AA9" stroke-width="0.9"/>

      <!-- 6-blade aperture geometry -->
      <path d="M40 31.2 L45.5 34.4 M47.6 35.6 L47.6 42 M46.5 44.4 L41 47.6 M35.5 46.8 L32.4 41.3 M32.4 38.7 L37.8 33.4"
            fill="none" stroke="#789BA6" stroke-width="0.7" stroke-opacity="0.6" stroke-linecap="round"/>
      <circle cx="40" cy="40" r="4.2" fill="#0B0E10" stroke="#4B6670" stroke-width="0.8"/>

      <!-- Optical glass specular highlight -->
      <path d="M33.2 35.5 A7.5 7.5 0 0 1 42.5 32.8"
            fill="none" stroke="#FAF8F5" stroke-width="1.3" stroke-linecap="round" stroke-opacity="0.85"/>
      <circle cx="34.8" cy="36.2" r="1.1" fill="#FAF8F5" opacity="0.9"/>

      <!-- ESP32 Xtensa QFN Chip -->
      <g fill="#A8A29E">
        <rect x="59" y="51.5" width="2" height="3.2" rx="0.5"/>
        <rect x="64" y="51.5" width="2" height="3.2" rx="0.5"/>
        <rect x="69" y="51.5" width="2" height="3.2" rx="0.5"/>
        <rect x="74" y="51.5" width="2" height="3.2" rx="0.5"/>
        <rect x="59" y="80.3" width="2" height="3.2" rx="0.5"/>
        <rect x="64" y="80.3" width="2" height="3.2" rx="0.5"/>
        <rect x="69" y="80.3" width="2" height="3.2" rx="0.5"/>
        <rect x="74" y="80.3" width="2" height="3.2" rx="0.5"/>
        <rect x="51.5" y="59" width="3.2" height="2" rx="0.5"/>
        <rect x="51.5" y="64" width="3.2" height="2" rx="0.5"/>
        <rect x="51.5" y="69" width="3.2" height="2" rx="0.5"/>
        <rect x="51.5" y="74" width="3.2" height="2" rx="0.5"/>
        <rect x="80.3" y="59" width="3.2" height="2" rx="0.5"/>
        <rect x="80.3" y="64" width="3.2" height="2" rx="0.5"/>
        <rect x="80.3" y="69" width="3.2" height="2" rx="0.5"/>
        <rect x="80.3" y="74" width="3.2" height="2" rx="0.5"/>
      </g>
      <rect x="54" y="54" width="27" height="27" rx="3.5" fill="#211E1A" stroke="#DFDBD4" stroke-width="1.1"/>
      <rect x="59.5" y="59.5" width="16" height="16" rx="2" fill="#2C211C" stroke="{accent}" stroke-width="1"/>
      <!-- Tiny neural INT8 nodes inside silicon die -->
      <path d="M64 64 L71 71 M71 64 L64 71" stroke="#E8B86D" stroke-width="0.85" stroke-opacity="0.8"/>
      <circle cx="64" cy="64" r="1.4" fill="#FAF8F5"/>
      <circle cx="71" cy="64" r="1.4" fill="#E8B86D"/>
      <circle cx="64" cy="71" r="1.4" fill="#E8B86D"/>
      <circle cx="71" cy="71" r="1.4" fill="#FAF8F5"/>
    """


def _art_sih(accent: str) -> str:
    """Radar sweep arc + 2-axis gimbal vector micro-illustration (0..96)."""
    return f"""
      <!-- Concentric radar range arcs -->
      <path d="M14 48 A36 36 0 0 1 82 48" fill="none" stroke="#36312B" stroke-width="1" stroke-dasharray="3 3"/>
      <path d="M23 48 A26 26 0 0 1 73 48" fill="none" stroke="#463F36" stroke-width="1"/>
      <path d="M33 48 A15 15 0 0 1 63 48" fill="none" stroke="#36312B" stroke-width="0.9"/>

      <!-- Radar sweep sector & beam -->
      <path d="M48 48 L59.5 14 A36 36 0 0 1 78 28 Z" fill="url(#sih-radar)"/>
      <line x1="48" y1="48" x2="68.5" y2="24" stroke="{accent}" stroke-width="1.15" stroke-opacity="0.88"/>

      <!-- Tracked target blip & reticle -->
      <circle cx="68.5" cy="24" r="4.8" fill="none" stroke="#D97757" stroke-width="0.9" stroke-opacity="0.7"/>
      <circle cx="68.5" cy="24" r="2.2" fill="#D97757"/>
      <path d="M68.5 16.5 L68.5 19 M68.5 29 L68.5 31.5 M61 24 L63.5 24 M73.5 24 L76 24"
            stroke="#FAF8F5" stroke-width="0.9" stroke-linecap="round"/>

      <!-- Gimbal Pan Base & Axis -->
      <rect x="27.5" y="76.5" width="41" height="7" rx="3" fill="#26221E" stroke="#A8A29E" stroke-width="1.1"/>
      <rect x="44.5" y="67.5" width="7" height="9" rx="1" fill="#332F2A" stroke="#A8A29E" stroke-width="1"/>
      <path d="M34.5 73.5 A16 5 0 0 0 61.5 73.5" fill="none" stroke="{accent}" stroke-width="1.1" stroke-dasharray="2.5 2"/>

      <!-- 2-Axis U-Yoke Frame -->
      <path d="M28.5 43.5 L28.5 62.5 Q28.5 67.5 33.5 67.5 L62.5 67.5 Q67.5 67.5 67.5 62.5 L67.5 43.5"
            fill="none" stroke="#DFDBD4" stroke-width="2.4" stroke-linecap="round"/>
      <circle cx="28.5" cy="47.5" r="2.8" fill="#1C1A17" stroke="{accent}" stroke-width="1.4"/>
      <circle cx="67.5" cy="47.5" r="2.8" fill="#1C1A17" stroke="{accent}" stroke-width="1.4"/>

      <!-- Tilted Optical/Tracking Gimbal Pod -->
      <g transform="translate(48, 47.5) rotate(-14)">
        <rect x="-12.5" y="-9.5" width="25" height="19" rx="5" fill="#23201C" stroke="#FAF8F5" stroke-width="1.2"/>
        <circle cx="4" cy="0" r="5.5" fill="#111518" stroke="{accent}" stroke-width="1.1"/>
        <circle cx="4" cy="0" r="2.8" fill="#5B9AA9"/>
        <circle cx="2.7" cy="-1.3" r="0.9" fill="#FAF8F5"/>
        <rect x="-8.5" y="-4" width="3.5" height="8" rx="1" fill="#D97757" opacity="0.85"/>
      </g>
    """


def _art_gamedev(accent: str) -> str:
    """Custom 2-layer KiCad PCB traces + D-pad + mini OLED vector art (0..96)."""
    return f"""
      <!-- 2-Layer KiCad PCB Board -->
      <rect x="12.5" y="13.5" width="71" height="69" rx="7" fill="#18251F" stroke="#2D5A47" stroke-width="1.3"/>

      <!-- Gold ENIG Corner Mounting Holes -->
      <g>
        <circle cx="18.5" cy="19.5" r="2.6" fill="#E8B86D"/>
        <circle cx="18.5" cy="19.5" r="1.2" fill="#151311"/>
        <circle cx="77.5" cy="19.5" r="2.6" fill="#E8B86D"/>
        <circle cx="77.5" cy="19.5" r="1.2" fill="#151311"/>
        <circle cx="18.5" cy="76.5" r="2.6" fill="#E8B86D"/>
        <circle cx="18.5" cy="76.5" r="1.2" fill="#151311"/>
        <circle cx="77.5" cy="76.5" r="2.6" fill="#E8B86D"/>
        <circle cx="77.5" cy="76.5" r="1.2" fill="#151311"/>
      </g>

      <!-- 45-degree Routed Copper PCB Traces & Vias -->
      <g fill="none" stroke="{accent}" stroke-width="1" stroke-opacity="0.8" stroke-linecap="round">
        <path d="M35.5 43.5 L35.5 47.5 L31.5 51.5"/>
        <path d="M43.5 43.5 L43.5 50.5 L39.5 54.5"/>
        <path d="M52.5 43.5 L52.5 49.5 L59.5 56.5"/>
        <path d="M60.5 43.5 L60.5 47.5 L69.5 52.5"/>
        <path d="M23.5 70.5 L28.5 75.5 L48.5 75.5 L54.5 69.5"/>
      </g>
      <g fill="#E8B86D">
        <circle cx="35.5" cy="47.5" r="1.1"/>
        <circle cx="43.5" cy="50.5" r="1.1"/>
        <circle cx="52.5" cy="49.5" r="1.1"/>
        <circle cx="60.5" cy="47.5" r="1.1"/>
      </g>

      <!-- Mini 0.96in I2C OLED Module -->
      <rect x="24.5" y="18.5" width="47" height="25" rx="3" fill="#23201C" stroke="#A8A29E" stroke-width="1.1"/>
      <rect x="27.5" y="21.5" width="41" height="19" rx="1.5" fill="#0E1214" stroke="#364147" stroke-width="0.7"/>
      <!-- Retro OLED Screen Elements -->
      <rect x="31.5" y="24.5" width="5" height="2.2" rx="0.5" fill="#E8B86D"/>
      <rect x="38.5" y="24.5" width="5" height="2.2" rx="0.5" fill="#D97757"/>
      <rect x="45.5" y="24.5" width="5" height="2.2" rx="0.5" fill="#E8B86D"/>
      <rect x="52.5" y="24.5" width="5" height="2.2" rx="0.5" fill="#5B9AA9"/>
      <rect x="59.5" y="24.5" width="5" height="2.2" rx="0.5" fill="#E8B86D"/>
      <circle cx="48.5" cy="32" r="1.6" fill="#FAF8F5"/>
      <rect x="40.5" y="36.5" width="15" height="2.2" rx="1" fill="#5B9AA9"/>

      <!-- 5-Way Tactile D-Pad -->
      <path d="M28.5 52.5 H34.5 V58.5 H40.5 V64.5 H34.5 V70.5 H28.5 V64.5 H22.5 V58.5 H28.5 Z"
            fill="#282420" stroke="#FAF8F5" stroke-width="1.1" stroke-linejoin="round"/>
      <circle cx="31.5" cy="61.5" r="2.2" fill="{accent}"/>

      <!-- Tactile A/B Action Switches -->
      <circle cx="58.5" cy="65.5" r="4.5" fill="#26221E" stroke="#A8A29E" stroke-width="1"/>
      <circle cx="58.5" cy="65.5" r="2.5" fill="{accent}"/>
      <circle cx="69.5" cy="57.5" r="4.5" fill="#26221E" stroke="#A8A29E" stroke-width="1"/>
      <circle cx="69.5" cy="57.5" r="2.5" fill="#E8B86D"/>
    """


def _art_circuitex(accent: str) -> str:
    """Op-amp schematic symbol + dual I2C OLED desk station (0..96)."""
    return f"""
      <!-- Op-Amp Schematic Symbol (Circuitikz style) -->
      <g fill="none" stroke-linecap="round" stroke-linejoin="round">
        <!-- Input leads -->
        <line x1="12.5" y1="25.5" x2="25.5" y2="25.5" stroke="#A8A29E" stroke-width="1.2"/>
        <line x1="12.5" y1="36.5" x2="25.5" y2="36.5" stroke="#A8A29E" stroke-width="1.2"/>
        <!-- Feedback loop with zigzag resistor -->
        <path d="M18.5 25.5 L18.5 14.5 L29.5 14.5 L31.5 11.5 L34.5 17.5 L37.5 11.5 L40.5 17.5 L43.5 11.5 L45.5 14.5 L55.5 14.5 L55.5 31"
              stroke="{accent}" stroke-width="1.1"/>
        <!-- Output wire -->
        <line x1="48.5" y1="31" x2="63.5" y2="31" stroke="#A8A29E" stroke-width="1.2"/>
      </g>

      <!-- Op-Amp Triangle -->
      <polygon points="25.5,19 25.5,43 48.5,31" fill="#23201C" stroke="#FAF8F5" stroke-width="1.3" stroke-linejoin="round"/>
      <!-- Inverting (-) and Non-inverting (+) strokes -->
      <line x1="28.5" y1="25.5" x2="32.5" y2="25.5" stroke="{accent}" stroke-width="1.2" stroke-linecap="round"/>
      <path d="M28.5 36.5 L32.5 36.5 M30.5 34.5 L30.5 38.5" stroke="#FAF8F5" stroke-width="1.2" stroke-linecap="round"/>

      <!-- Schematic junction & terminal nodes -->
      <circle cx="18.5" cy="25.5" r="1.7" fill="{accent}"/>
      <circle cx="55.5" cy="31" r="1.7" fill="{accent}"/>
      <circle cx="12.5" cy="25.5" r="1.5" fill="#FAF8F5"/>
      <circle cx="12.5" cy="36.5" r="1.5" fill="#FAF8F5"/>
      <circle cx="63.5" cy="31" r="1.5" fill="#FAF8F5"/>

      <!-- Dual-I2C Bus Lines beneath screens -->
      <path d="M29.5 79.5 L29.5 84.5 L66.5 84.5 L66.5 79.5" fill="none" stroke="#D97757" stroke-width="1.1" stroke-linecap="round"/>
      <path d="M35.5 79.5 L35.5 82 L60.5 82 L60.5 79.5" fill="none" stroke="{accent}" stroke-width="1" stroke-linecap="round"/>

      <!-- Left OLED: Pomodoro Dial -->
      <rect x="13.5" y="51.5" width="32" height="28" rx="3.5" fill="#24211D" stroke="#A8A29E" stroke-width="1.1"/>
      <rect x="16.5" y="54.5" width="26" height="22" rx="1.8" fill="#0E1113"/>
      <circle cx="29.5" cy="65.5" r="7.2" fill="none" stroke="#2D2A25" stroke-width="2.2"/>
      <path d="M29.5 58.3 A7.2 7.2 0 1 1 23.3 69.1" fill="none" stroke="#D97757" stroke-width="2.2" stroke-linecap="round"/>
      <circle cx="29.5" cy="65.5" r="1.6" fill="#FAF8F5"/>

      <!-- Right OLED: Dual Sensor / Telemetry Bars -->
      <rect x="50.5" y="51.5" width="32" height="28" rx="3.5" fill="#24211D" stroke="#A8A29E" stroke-width="1.1"/>
      <rect x="53.5" y="54.5" width="26" height="22" rx="1.8" fill="#0E1113"/>
      <path d="M56.5 68.5 Q59.5 61.5 62.5 66.5 T68.5 62.5 T75.5 65.5" fill="none" stroke="#5B9AA9" stroke-width="1.3" stroke-linecap="round"/>
      <rect x="56.5" y="57.5" width="12" height="2" rx="1" fill="{accent}"/>
      <rect x="56.5" y="72" width="18" height="1.8" rx="0.9" fill="#DFDBD4" opacity="0.7"/>
    """


def _art_fruitfly(accent: str) -> str:
    """216-neuron Drosophila connectome nodes + POSIX shell cursor (0..96)."""
    return f"""
      <!-- Connectome Synaptic Edges (Sensory -> Intrinsic -> Motor) -->
      <g fill="none" stroke="#7A736A" stroke-width="0.85" stroke-opacity="0.55">
        <path d="M21.5 19.5 C33.5 19.5, 36.5 16.5, 48.5 16.5"/>
        <path d="M21.5 19.5 C33.5 22.5, 36.5 29.5, 48.5 29.5"/>
        <path d="M21.5 31.5 C33.5 31.5, 36.5 16.5, 48.5 16.5"/>
        <path d="M21.5 31.5 C33.5 34.5, 36.5 42.5, 48.5 42.5"/>
        <path d="M21.5 43.5 C33.5 43.5, 36.5 29.5, 48.5 29.5"/>
        <path d="M48.5 16.5 C60.5 16.5, 63.5 23.5, 75.5 23.5"/>
        <path d="M48.5 42.5 C60.5 42.5, 63.5 36.5, 75.5 36.5"/>
      </g>

      <!-- Highlighted A2C Direct + Recurrent Policy Pathways -->
      <g fill="none" stroke-linecap="round">
        <path d="M21.5 31.5 C34.5 29.5, 36.5 29.5, 48.5 29.5 C60.5 29.5, 63.5 23.5, 75.5 23.5" stroke="{accent}" stroke-width="1.35"/>
        <path d="M21.5 43.5 C34.5 43.5, 36.5 42.5, 48.5 42.5 C60.5 42.5, 63.5 23.5, 75.5 23.5" stroke="#E8B86D" stroke-width="1.15" stroke-opacity="0.85"/>
        <!-- Fork/exec linkage from connectome to shell -->
        <path d="M75.5 36.5 L75.5 67.5 L69.5 67.5" stroke="#A8A29E" stroke-width="1.1" stroke-dasharray="2.5 2"/>
      </g>

      <!-- Connectome Nodes -->
      <circle cx="48.5" cy="29.5" r="6.5" fill="{accent}" fill-opacity="0.16"/>
      <!-- Sensory -->
      <circle cx="21.5" cy="19.5" r="2.7" fill="#E8B86D" stroke="#151311" stroke-width="0.8"/>
      <circle cx="21.5" cy="31.5" r="3" fill="#E8B86D" stroke="#FAF8F5" stroke-width="0.8"/>
      <circle cx="21.5" cy="43.5" r="2.7" fill="#E8B86D" stroke="#151311" stroke-width="0.8"/>
      <!-- Intrinsic -->
      <circle cx="48.5" cy="16.5" r="2.8" fill="#2B2620" stroke="#A8A29E" stroke-width="1"/>
      <circle cx="48.5" cy="29.5" r="3.6" fill="{accent}" stroke="#FAF8F5" stroke-width="0.9"/>
      <circle cx="48.5" cy="42.5" r="2.8" fill="#2B2620" stroke="#E8B86D" stroke-width="1"/>
      <!-- Motor -->
      <circle cx="75.5" cy="23.5" r="3.4" fill="#FAF8F5" stroke="{accent}" stroke-width="1.1"/>
      <circle cx="75.5" cy="36.5" r="2.8" fill="#2B2620" stroke="#A8A29E" stroke-width="1"/>

      <!-- Pure C99 POSIX Shell Window -->
      <rect x="13.5" y="52.5" width="55" height="31" rx="5" fill="#141210" stroke="#4D463E" stroke-width="1.2"/>
      <path d="M13.5 57.5 Q13.5 52.5 18.5 52.5 L63.5 52.5 Q68.5 52.5 68.5 57.5 L68.5 60.5 L13.5 60.5 Z" fill="#24211D"/>
      <circle cx="19.5" cy="56.5" r="1.4" fill="#D97757"/>
      <circle cx="24.5" cy="56.5" r="1.4" fill="#E8B86D"/>
      <circle cx="29.5" cy="56.5" r="1.4" fill="#2D5A47"/>

      <!-- Prompt Chevron, Pipe Token & Cursor Block -->
      <path d="M19.5 67 L24 70 L19.5 73" fill="none" stroke="#E8B86D" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>
      <rect x="27.5" y="69" width="11" height="2.2" rx="1" fill="#DFDBD4"/>
      <rect x="40.5" y="69" width="6" height="2.2" rx="1" fill="{accent}"/>
      <rect x="49.5" y="65.5" width="5" height="9" rx="1" fill="#FAF8F5"/>
      <rect x="19.5" y="76.5" width="21" height="2" rx="1" fill="#6E6860"/>
    """


def _art_wakelock(accent: str) -> str:
    """Warm alabaster sunrise alarm + MV3 extension badge art (0..96)."""
    return f"""
      <!-- Twin Alarm Bells above phone top -->
      <path d="M18 21 A7 7 0 0 1 29 14" fill="none" stroke="#D97757" stroke-width="2.4" stroke-linecap="round"/>
      <path d="M46 14 A7 7 0 0 1 57 21" fill="none" stroke="#D97757" stroke-width="2.4" stroke-linecap="round"/>
      <line x1="22.5" y1="16" x2="25" y2="19" stroke="#D97757" stroke-width="1.4" stroke-linecap="round"/>
      <line x1="52.5" y1="16" x2="50" y2="19" stroke="#D97757" stroke-width="1.4" stroke-linecap="round"/>

      <!-- Warm Alabaster Android Alarm Device -->
      <rect x="15.5" y="18.5" width="44" height="62" rx="7.5" fill="#FAF8F5" stroke="{accent}" stroke-width="1.3"/>
      <rect x="31.5" y="22" width="12" height="1.8" rx="0.9" fill="#D6D3CD"/>

      <!-- Sunrise & CameraX dHash Viewfinder Pane -->
      <rect x="20" y="26.5" width="35" height="28" rx="4" fill="url(#wake-sky)"/>
      <!-- Sun rays -->
      <g stroke="{accent}" stroke-width="1.1" stroke-linecap="round">
        <line x1="37.5" y1="31" x2="37.5" y2="34"/>
        <line x1="28" y1="35" x2="30.3" y2="37.3"/>
        <line x1="47" y1="35" x2="44.7" y2="37.3"/>
      </g>
      <!-- Rising Terracotta Sun & Horizon -->
      <path d="M29.5 46 A8 8 0 0 1 45.5 46 Z" fill="#D97757"/>
      <line x1="22.5" y1="46" x2="52.5" y2="46" stroke="#8C6D58" stroke-width="1.1" stroke-linecap="round"/>

      <!-- CameraX Photo-Match Viewfinder Brackets -->
      <path d="M22.5 32 L22.5 28.5 L26 28.5 M49 28.5 L52.5 28.5 L52.5 32 M22.5 48.5 L22.5 52 L26 52"
            fill="none" stroke="#4D463E" stroke-width="1" stroke-linecap="round"/>

      <!-- Warm Alabaster UI Controls -->
      <rect x="20.5" y="59" width="24" height="3.2" rx="1.6" fill="#4D463E"/>
      <rect x="20.5" y="65" width="16" height="2.4" rx="1.2" fill="#A8A29E"/>
      <rect x="20.5" y="70.5" width="24" height="5" rx="2.5" fill="#D97757"/>

      <!-- CP-Sync MV3 Extension Sync Badge -->
      <rect x="47.5" y="49.5" width="34" height="34" rx="8" fill="#23201C" stroke="{accent}" stroke-width="1.4"/>
      <!-- Dual Sync Arrows -->
      <path d="M57 64 A8 8 0 0 1 70.5 60" fill="none" stroke="#FAF8F5" stroke-width="1.6" stroke-linecap="round"/>
      <polygon points="72.3,62 71.1,57 67.3,60.8" fill="#FAF8F5"/>
      <path d="M72 69 A8 8 0 0 1 58.5 73" fill="none" stroke="#D97757" stroke-width="1.6" stroke-linecap="round"/>
      <polygon points="56.7,71 57.9,76 61.7,72.2" fill="#D97757"/>
      <!-- Tiny < > code tag center -->
      <path d="M62.5 64.7 L60.3 66.5 L62.5 68.3 M66.5 64.7 L68.7 66.5 L66.5 68.3"
            fill="none" stroke="{accent}" stroke-width="1.1" stroke-linecap="round" stroke-linejoin="round"/>
    """


def _art_opensource(accent: str) -> str:
    """Vector git branch/merge tree illustration (0..96)."""
    return f"""
      <!-- Subtle architectural coordinate grid -->
      <g stroke="#25211D" stroke-width="0.75">
        <line x1="12" y1="26" x2="84" y2="26"/>
        <line x1="12" y1="48" x2="84" y2="48"/>
        <line x1="12" y1="70" x2="84" y2="70"/>
      </g>

      <!-- Main upstream trunk (warm alabaster) -->
      <line x1="25" y1="81" x2="25" y2="16" stroke="#DFDBD4" stroke-width="2.3" stroke-linecap="round"/>

      <!-- Branch 1: Point Blank EBadge (sage-teal loop) -->
      <path d="M25 74 C39 74, 49 71, 49 63 C49 55, 39 54, 25 54"
            fill="none" stroke="#5B9AA9" stroke-width="1.75" stroke-linecap="round"/>

      <!-- Branch 2: Scrutiny HMI undo/redo (warm gold loop) -->
      <path d="M25 60 C46 60, 68 53, 68 42 C68 31, 46 31, 25 31"
            fill="none" stroke="#E8B86D" stroke-width="1.8" stroke-linecap="round"/>

      <!-- Branch 3: BeagleBoard arm64 DT overlays (terracotta loop) -->
      <path d="M25 41 C43 41, 55 32, 55 24 C55 17, 41 16, 25 16"
            fill="none" stroke="{accent}" stroke-width="1.9" stroke-linecap="round"/>

      <!-- Commit nodes along feature branches -->
      <circle cx="49" cy="63" r="3.1" fill="#1C1A17" stroke="#5B9AA9" stroke-width="1.6"/>
      <circle cx="62" cy="51.5" r="2.7" fill="#1C1A17" stroke="#E8B86D" stroke-width="1.5"/>
      <circle cx="68" cy="42" r="3.2" fill="#E8B86D" stroke="#151311" stroke-width="1"/>
      <circle cx="55" cy="24" r="3.2" fill="{accent}" stroke="#FAF8F5" stroke-width="0.9"/>

      <!-- Trunk & merge nodes -->
      <circle cx="25" cy="74" r="2.9" fill="#23201C" stroke="#A8A29E" stroke-width="1.4"/>
      <circle cx="25" cy="54" r="3.4" fill="#1C1A17" stroke="#5B9AA9" stroke-width="1.7"/>
      <circle cx="25" cy="31" r="3.5" fill="#1C1A17" stroke="#E8B86D" stroke-width="1.8"/>

      <!-- Glowing final upstream merge HEAD -->
      <circle cx="25" cy="16" r="7.5" fill="{accent}" fill-opacity="0.22"/>
      <circle cx="25" cy="16" r="4.3" fill="#FAF8F5" stroke="{accent}" stroke-width="1.8"/>

      <!-- Merged PR Checkmark Badge (bottom right) -->
      <rect x="57" y="65" width="26" height="19" rx="5.5" fill="#23201C" stroke="#4D463E" stroke-width="1.1"/>
      <circle cx="65.5" cy="74.5" r="4.5" fill="#2D5A47" stroke="#6F9E84" stroke-width="0.9"/>
      <path d="M63.4 74.6 L65 76.2 L67.8 73" fill="none" stroke="#FAF8F5" stroke-width="1.2" stroke-linecap="round" stroke-linejoin="round"/>
      <rect x="73" y="71.5" width="6.5" height="2" rx="1" fill="#E8B86D"/>
      <rect x="73" y="75.5" width="4.5" height="1.8" rx="0.9" fill="#A8A29E"/>
    """


def _art_beyond(accent: str) -> str:
    """Vector rangefinder viewfinder + film sprout illustration (0..96)."""
    return f"""
      <!-- Warm darkroom bokeh highlights -->
      <circle cx="72" cy="22" r="9" fill="{accent}" fill-opacity="0.14"/>
      <circle cx="20" cy="20" r="5" fill="#D97757" fill-opacity="0.12"/>

      <!-- Rangefinder Camera Silhouette -->
      <!-- Shutter speed dial & rewind knob -->
      <rect x="17" y="23.5" width="9" height="4.5" rx="1.2" fill="#3D3730" stroke="#A8A29E" stroke-width="0.9"/>
      <rect x="33" y="24.5" width="11" height="3.5" rx="1" fill="#2B2620" stroke="#7A736A" stroke-width="0.8"/>

      <!-- Main camera body & vulcanite grip -->
      <rect x="11" y="28" width="53" height="39" rx="6" fill="#23201C" stroke="#DFDBD4" stroke-width="1.2"/>
      <rect x="11.8" y="38.5" width="51.4" height="27.5" rx="5" fill="#181613"/>
      <line x1="12" y1="38.5" x2="63" y2="38.5" stroke="#4D463E" stroke-width="1"/>

      <!-- Red shutter accent & rangefinder secondary window -->
      <circle cx="17.5" cy="33.2" r="2.1" fill="#D97757"/>
      <rect x="31" y="30.8" width="6.5" height="5.5" rx="1" fill="#111518" stroke="#7A736A" stroke-width="0.8"/>

      <!-- Optical Rangefinder Viewfinder with Brightline Reticle -->
      <rect x="41.5" y="30.2" width="17.5" height="11.5" rx="2" fill="#0D1214" stroke="{accent}" stroke-width="1.1"/>
      <!-- Brightline corner framelines -->
      <path d="M44 34 L44 32.3 L46 32.3 M54.5 32.3 L56.5 32.3 L56.5 34 M44 38 L44 39.7 L46 39.7 M54.5 39.7 L56.5 39.7 L56.5 38"
            fill="none" stroke="#FAF8F5" stroke-width="0.8" stroke-linecap="round" stroke-opacity="0.85"/>
      <!-- Central golden rangefinder patch -->
      <rect x="48.5" y="34.5" width="3.5" height="3" rx="0.5" fill="{accent}" fill-opacity="0.78"/>

      <!-- Rangefinder Prime Lens Assembly -->
      <circle cx="31" cy="54" r="13.5" fill="#151311" stroke="#A8A29E" stroke-width="1.3"/>
      <circle cx="31" cy="54" r="10.2" fill="#1D1A17" stroke="{accent}" stroke-width="1"/>
      <circle cx="31" cy="54" r="7.2" fill="url(#beyond-lens)" stroke="#5B9AA9" stroke-width="0.85"/>
      <path d="M26 50.5 A5.5 5.5 0 0 1 33.5 48.8" fill="none" stroke="#FAF8F5" stroke-width="1.15" stroke-linecap="round" stroke-opacity="0.9"/>
      <circle cx="33.8" cy="56.4" r="1.1" fill="#E8B86D" opacity="0.8"/>

      <!-- 35mm Film Strip & Botanical Film Sprout -->
      <g>
        <!-- Film ribbon emerging beside camera -->
        <rect x="66.5" y="48" width="16.5" height="34" rx="2.2" fill="#23201C" stroke="#7A736A" stroke-width="1"/>
        <!-- Sprocket holes left & right -->
        <g fill="#12100E">
          <rect x="68.3" y="51" width="2.2" height="2.6" rx="0.5"/>
          <rect x="68.3" y="57" width="2.2" height="2.6" rx="0.5"/>
          <rect x="68.3" y="63" width="2.2" height="2.6" rx="0.5"/>
          <rect x="68.3" y="69" width="2.2" height="2.6" rx="0.5"/>
          <rect x="68.3" y="75" width="2.2" height="2.6" rx="0.5"/>
          <rect x="79" y="51" width="2.2" height="2.6" rx="0.5"/>
          <rect x="79" y="57" width="2.2" height="2.6" rx="0.5"/>
          <rect x="79" y="63" width="2.2" height="2.6" rx="0.5"/>
          <rect x="79" y="69" width="2.2" height="2.6" rx="0.5"/>
          <rect x="79" y="75" width="2.2" height="2.6" rx="0.5"/>
        </g>
        <!-- Exposed warm negative frames -->
        <rect x="72" y="51.5" width="5.5" height="11" rx="0.8" fill="#3B2E24" stroke="#D97757" stroke-width="0.6"/>
        <rect x="72" y="65.5" width="5.5" height="11" rx="0.8" fill="#2E3630" stroke="{accent}" stroke-width="0.6"/>

        <!-- Botanical Film Sprout rising from film strip -->
        <path d="M74.8 48 C74.8 39, 73.5 31, 75.2 21"
              fill="none" stroke="#6F9E84" stroke-width="1.5" stroke-linecap="round"/>
        <!-- Left & right sprout leaves -->
        <path d="M74.5 34 C68 33, 64.5 27.5, 65.5 23 C70.5 24, 73.8 28.5, 74.5 34 Z"
              fill="#2D5A47" stroke="#6F9E84" stroke-width="0.9"/>
        <path d="M74.8 29 C79 25.5, 84 25, 86.5 28 C83 32, 78.5 33, 74.8 29 Z"
              fill="#3B7259" stroke="#7BAE91" stroke-width="0.9"/>
        <!-- Subtle 4-point light sparkle above sprout -->
        <path d="M76 12.5 L77 15 L79.5 16 L77 17 L76 19.5 L75 17 L72.5 16 L75 15 Z"
              fill="{accent}" opacity="0.9"/>
      </g>
    """


def _art_archive() -> str:
    """Subtle pine branch & archive folio motif inside 58x58 frame."""
    return """
      <!-- Archive Folio / Index Box -->
      <rect x="10" y="29" width="32" height="19" rx="3.2" fill="#23201C" stroke="#A8A29E" stroke-width="1.1"/>
      <path d="M13 29 L16 24.5 L27 24.5 L29.5 29" fill="#2A2621" stroke="#A8A29E" stroke-width="1" stroke-linejoin="round"/>
      <!-- Brass index label tab & subtle catalog lines -->
      <rect x="21" y="34.5" width="10" height="3" rx="1.2" fill="#E8B86D"/>
      <line x1="14.5" y1="42" x2="36.5" y2="42" stroke="#D97757" stroke-width="1.1" stroke-linecap="round" opacity="0.8"/>

      <!-- Delicate Winter Pine Twig & Needles (top-right) -->
      <path d="M22 21 Q34 16 49 14" fill="none" stroke="#4D6B59" stroke-width="1.25" stroke-linecap="round"/>
      <g stroke="#63967A" stroke-width="0.95" stroke-linecap="round" opacity="0.9">
        <line x1="27" y1="19" x2="24" y2="12"/>
        <line x1="31" y1="18" x2="31" y2="10"/>
        <line x1="36" y1="16.5" x2="40" y2="9.5"/>
        <line x1="42" y1="15.5" x2="47" y2="9.5"/>
        <line x1="45" y1="15" x2="51" y2="13"/>
        <line x1="41" y1="16.5" x2="46" y2="22.5"/>
      </g>

      <!-- Sculpted Holly Leaf & Terracotta Berries -->
      <path d="M32 20 C34 15, 39 14, 42 13 C41 18, 43 21, 39 24 C36 25, 33 23, 32 20 Z"
            fill="#2D5A47" stroke="#63967A" stroke-width="0.8"/>
      <circle cx="33.5" cy="20" r="2.2" fill="#D97757"/>
      <circle cx="32.9" cy="19.4" r="0.6" fill="#FAF8F5"/>
      <circle cx="37.2" cy="22.5" r="2" fill="#C46142"/>
      <circle cx="36.7" cy="21.9" r="0.55" fill="#FAF8F5"/>

      <!-- Tiny gold star sparkle -->
      <path d="M48 27 L49 29.2 L51.2 30.2 L49 31.2 L48 33.4 L47 31.2 L44.8 30.2 L47 29.2 Z"
            fill="#E8B86D" opacity="0.9"/>
    """


CARDS: tuple[CardSpec, ...] = (
    CardSpec(
        filename="card_tinycv.svg",
        eyebrow="01 · Edge Vision",
        title="TinyCV-ESP32-CAM",
        subtitle="14.8 KB INT8 CNN on Xtensa",
        accent=ACCENT_TERRACOTTA,
        lines=(
            "Trained on 611 native OV3660 frames to",
            "cure sensor domain shift; full-FOV",
            "141 ms inference & Flask MJPEG stream.",
        ),
        stack="C++ · TFLM · ESP32-CAM",
        artwork=_art_tinycv,
        extra_defs="""
    <radialGradient id="tinycv-lens" cx="40%" cy="35%" r="65%">
      <stop offset="0%" stop-color="#35525C"/>
      <stop offset="100%" stop-color="#0D1214"/>
    </radialGradient>""",
    ),
    CardSpec(
        filename="card_sih.svg",
        eyebrow="02 · Flight & Gimbal",
        title="SIH-26 Anti-Drone",
        subtitle="STM32F4 FreeRTOS · 2-Axis Gimbal",
        accent=ACCENT_GOLD,
        lines=(
            "DRDO SIH26050 radar + CV tracking",
            "driving PWM/DMA gimbal loops with",
            "a 3D HIL simulation rig.",
        ),
        stack="Embedded C · STM32F4 · Python",
        artwork=_art_sih,
        extra_defs="""
    <linearGradient id="sih-radar" x1="0%" y1="100%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#E8B86D" stop-opacity="0.28"/>
      <stop offset="100%" stop-color="#E8B86D" stop-opacity="0.03"/>
    </linearGradient>""",
    ),
    CardSpec(
        filename="card_gamedev.svg",
        eyebrow="03 · Custom PCB",
        title="Game-Dev-Board",
        subtitle="Custom 2-Layer KiCad PCB",
        accent=ACCENT_TERRACOTTA,
        lines=(
            "Handheld console carrier integrating",
            "Nano ESP32, 0.96in I2C OLED, 5-way",
            "tactile matrix & decoupling layout.",
        ),
        stack="KiCad EDA · Gerber · Nano ESP32",
        artwork=_art_gamedev,
    ),
    CardSpec(
        filename="card_circuitex.svg",
        eyebrow="04 · EDA & Desk",
        title="CircuiteX & FocusDesk",
        subtitle="Deterministic Schematics & Dual-OLED",
        accent=ACCENT_GOLD,
        lines=(
            "JSON-to-LaTeX Circuitikz compiler",
            "(20 textbook circuits) paired with a",
            "dual-I2C-bus Pomodoro desk station.",
        ),
        stack="Python · LaTeX · ESP32",
        artwork=_art_circuitex,
    ),
    CardSpec(
        filename="card_fruitfly.svg",
        eyebrow="05 · Connectome & C99",
        title="Fruit Fly RL & POSIX Shell",
        subtitle="216-Neuron Connectome & C99 Shell",
        accent=ACCENT_TERRACOTTA,
        lines=(
            "Drosophila connectome A2C policy",
            "hitting >97% reaction tests, plus a",
            "fork/exec POSIX shell in pure C.",
        ),
        stack="PyTorch · C99 · POSIX",
        artwork=_art_fruitfly,
    ),
    CardSpec(
        filename="card_wakelock.svg",
        eyebrow="06 · Mobile & Sync",
        title="WakeLockAlarm & CP-Sync",
        subtitle="CameraX dHash & Multi-Judge Sync",
        accent=ACCENT_GOLD,
        lines=(
            "Warm alabaster Android alarm",
            "enforcing photo-match wakeups, plus",
            "MV3 extension syncing C/C++ solutions.",
        ),
        stack="Kotlin · Compose · JS MV3",
        artwork=_art_wakelock,
        extra_defs="""
    <linearGradient id="wake-sky" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#FFF5E6"/>
      <stop offset="100%" stop-color="#F7D6BD"/>
    </linearGradient>""",
    ),
    CardSpec(
        filename="card_opensource.svg",
        eyebrow="07 · Upstream Open Source",
        title="Upstream Open Source",
        subtitle="BeagleBoard · Scrutiny · Point Blank",
        accent=ACCENT_TERRACOTTA,
        lines=(
            "Merged arm64 DT overlays (#128, #130),",
            "Scrutiny HMI undo/redo (#455-#470) &",
            "ESP32 demo (#21), plus EBadge (#1, #8).",
        ),
        stack="Linux DT · C++ · Embedded",
        artwork=_art_opensource,
    ),
    CardSpec(
        filename="card_beyond.svg",
        eyebrow="08 · Shutter & Studio",
        title="Silicon & Shutter",
        subtitle="Street Frames · Build Logs",
        accent=ACCENT_GOLD,
        lines=(
            "Shooting street & landscape frames at",
            "buddhadebbanik.pages.dev & @arc.buddha,",
            "plus hardware logs on @BBbuilds-ECE.",
        ),
        stack="Photography · YouTube · DSCE",
        artwork=_art_beyond,
        extra_defs="""
    <radialGradient id="beyond-lens" cx="40%" cy="35%" r="65%">
      <stop offset="0%" stop-color="#3E616E"/>
      <stop offset="100%" stop-color="#0D1214"/>
    </radialGradient>""",
    ),
)

ARCHIVE_TITLE = "Earlier Lab Builds & Archive"
ARCHIVE_LIST = (
    "DC-voltage-meter · ESP32-FIFA-Live-Scoreboard · codecrafters-shell-c · "
    "CP-Sync · coding-practice · apaar-aicte-platform · BC547-Radio-Transmitter"
)
ARCHIVE_CTA = "Explore all 32 repositories ->"


def build_card_svg(spec: CardSpec) -> str:
    """Render one 436x172 editorial card SVG with 100% Source Serif 4 vectors."""
    eyebrow_g = render_serif_svg(
        spec.eyebrow,
        x=TEXT_X,
        y=22.5,
        size=EYEBROW_SIZE,
        fill=TEXT_MUTED,
        style="italic",
        align="left",
    )
    title_g = render_serif_svg(
        spec.title,
        x=TEXT_X,
        y=43.5,
        size=TITLE_SIZE,
        fill=TEXT_ALABASTER,
        style="semibold",
        align="left",
    )
    subtitle_g = render_serif_svg(
        spec.subtitle,
        x=TEXT_X,
        y=61.5,
        size=SUBTITLE_SIZE,
        fill=spec.accent,
        style="italic",
        align="left",
    )

    desc_elems = [
        render_serif_svg(
            line,
            x=TEXT_X,
            y=90.0 + idx * 17.5,
            size=DESC_SIZE,
            fill=TEXT_DESC,
            style="regular",
            align="left",
        )
        for idx, line in enumerate(spec.lines)
    ]
    desc_block = "\n  ".join(desc_elems)

    stack_g = render_serif_svg(
        spec.stack,
        x=32,
        y=149.5,
        size=STACK_SIZE,
        fill=TEXT_MUTED,
        style="italic",
        align="left",
    )

    aria = _xml_attr(f"{spec.eyebrow}: {spec.title} — {spec.subtitle}")
    title_tag = _xml_text(spec.title)

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{CARD_W}" height="{CARD_H}" viewBox="0 0 {CARD_W} {CARD_H}" role="img" aria-label="{aria}">
  <title>{title_tag}</title>
  <defs>
    <linearGradient id="card-bg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#1F1C19"/>
      <stop offset="55%" stop-color="{BG_CHARCOAL}"/>
      <stop offset="100%" stop-color="#181613"/>
    </linearGradient>
    <radialGradient id="art-glow" cx="50%" cy="50%" r="55%">
      <stop offset="0%" stop-color="{spec.accent}" stop-opacity="0.14"/>
      <stop offset="100%" stop-color="{spec.accent}" stop-opacity="0"/>
    </radialGradient>
    <clipPath id="art-clip">
      <rect x="0" y="0" width="{ART_SIZE}" height="{ART_SIZE}" rx="13"/>
    </clipPath>{spec.extra_defs}
  </defs>

  <!-- Card surface & subtle border -->
  <rect x="0.75" y="0.75" width="{CARD_W - 1.5}" height="{CARD_H - 1.5}" rx="14"
        fill="url(#card-bg)" stroke="{BORDER_SUBTLE}" stroke-width="1.2"/>

  <!-- Left editorial accent bar -->
  <rect x="11" y="15" width="3" height="48" rx="1.5" fill="{spec.accent}" opacity="0.92"/>

  <!-- Source Serif 4 eyebrow, title & italic subtitle -->
  {eyebrow_g}
  {title_g}
  {subtitle_g}

  <!-- Subtle editorial divider -->
  <line x1="22" y1="71.5" x2="306" y2="71.5" stroke="#2D2923" stroke-width="1"/>
  <line x1="22" y1="71.5" x2="58" y2="71.5" stroke="{spec.accent}" stroke-width="1.2" stroke-opacity="0.7"/>

  <!-- Source Serif 4 description lines -->
  {desc_block}

  <!-- Source Serif 4 italic stack/tag row -->
  <circle cx="24.5" cy="146" r="2.1" fill="{spec.accent}" opacity="0.88"/>
  {stack_g}

  <!-- Right vector micro-illustration frame (96x96) -->
  <g transform="translate({ART_X}, {ART_Y})">
    <rect x="0" y="0" width="{ART_SIZE}" height="{ART_SIZE}" rx="13"
          fill="#151311" stroke="#2B2722" stroke-width="1"/>
    <circle cx="{ART_SIZE / 2}" cy="{ART_SIZE / 2}" r="42" fill="url(#art-glow)"/>
    <g clip-path="url(#art-clip)">
      {spec.artwork(spec.accent)}
    </g>
  </g>
</svg>
"""


def build_archive_svg() -> str:
    """Render the full-width 900x84 bottom archive card with 100% Source Serif 4."""
    title_w = measure_serif_text(ARCHIVE_TITLE, ARCHIVE_TITLE_SIZE, style="semibold")
    cta_w = measure_serif_text(ARCHIVE_CTA, ARCHIVE_CTA_SIZE, style="italic")

    rule_start = round(ARCHIVE_TEXT_X + title_w + 16, 1)
    rule_end = round(ARCHIVE_MAX_RIGHT - cta_w - 16, 1)

    title_g = render_serif_svg(
        ARCHIVE_TITLE,
        x=ARCHIVE_TEXT_X,
        y=31.0,
        size=ARCHIVE_TITLE_SIZE,
        fill=TEXT_ALABASTER,
        style="semibold",
        align="left",
    )
    cta_g = render_serif_svg(
        ARCHIVE_CTA,
        x=ARCHIVE_MAX_RIGHT,
        y=31.0,
        size=ARCHIVE_CTA_SIZE,
        fill=ACCENT_GOLD,
        style="italic",
        align="right",
    )
    list_g = render_serif_svg(
        ARCHIVE_LIST,
        x=ARCHIVE_TEXT_X,
        y=60.5,
        size=ARCHIVE_LIST_SIZE,
        fill=TEXT_DESC,
        style="regular",
        align="left",
    )

    aria = _xml_attr(f"{ARCHIVE_TITLE} — {ARCHIVE_CTA}")
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{ARCHIVE_W}" height="{ARCHIVE_H}" viewBox="0 0 {ARCHIVE_W} {ARCHIVE_H}" role="img" aria-label="{aria}">
  <title>{_xml_text(ARCHIVE_TITLE)}</title>
  <defs>
    <linearGradient id="archive-bg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#1F1C19"/>
      <stop offset="55%" stop-color="{BG_CHARCOAL}"/>
      <stop offset="100%" stop-color="#181613"/>
    </linearGradient>
    <linearGradient id="archive-rule" gradientUnits="userSpaceOnUse" x1="{rule_start}" y1="0" x2="{rule_end}" y2="0">
      <stop offset="0%" stop-color="{ACCENT_TERRACOTTA}" stop-opacity="0.55"/>
      <stop offset="40%" stop-color="#3D3730" stop-opacity="0.5"/>
      <stop offset="100%" stop-color="{ACCENT_GOLD}" stop-opacity="0.55"/>
    </linearGradient>
    <radialGradient id="archive-glow" cx="50%" cy="50%" r="55%">
      <stop offset="0%" stop-color="{ACCENT_GOLD}" stop-opacity="0.14"/>
      <stop offset="100%" stop-color="{ACCENT_GOLD}" stop-opacity="0"/>
    </radialGradient>
    <clipPath id="archive-art-clip">
      <rect x="0" y="0" width="{ARCHIVE_ART_SIZE}" height="{ARCHIVE_ART_SIZE}" rx="11"/>
    </clipPath>
  </defs>

  <!-- Card surface & subtle border -->
  <rect x="0.75" y="0.75" width="{ARCHIVE_W - 1.5}" height="{ARCHIVE_H - 1.5}" rx="14"
        fill="url(#archive-bg)" stroke="{BORDER_SUBTLE}" stroke-width="1.2"/>

  <!-- Left editorial accent bar -->
  <rect x="11" y="16" width="3" height="52" rx="1.5" fill="{ACCENT_TERRACOTTA}" opacity="0.92"/>

  <!-- Row 1: Title, subtle hairline bridge & right-aligned CTA -->
  {title_g}
  <line x1="{rule_start}" y1="26.5" x2="{rule_end}" y2="26.5"
        stroke="url(#archive-rule)" stroke-width="1" stroke-linecap="round"/>
  {cta_g}

  <!-- Subtle row divider -->
  <line x1="{ARCHIVE_TEXT_X}" y1="42.5" x2="{ARCHIVE_MAX_RIGHT}" y2="42.5" stroke="#2D2923" stroke-width="1"/>
  <line x1="{ARCHIVE_TEXT_X}" y1="42.5" x2="62" y2="42.5" stroke="{ACCENT_TERRACOTTA}" stroke-width="1.2" stroke-opacity="0.7"/>

  <!-- Row 2: Archive repository index -->
  {list_g}

  <!-- Right subtle pine & archive motif (58x58) -->
  <g transform="translate({ARCHIVE_ART_X}, {ARCHIVE_ART_Y})">
    <rect x="0" y="0" width="{ARCHIVE_ART_SIZE}" height="{ARCHIVE_ART_SIZE}" rx="11"
          fill="#151311" stroke="#2B2722" stroke-width="1"/>
    <circle cx="{ARCHIVE_ART_SIZE / 2}" cy="{ARCHIVE_ART_SIZE / 2}" r="26" fill="url(#archive-glow)"/>
    <g clip-path="url(#archive-art-clip)">
      {_art_archive()}
    </g>
  </g>
</svg>
"""


def verify_svg_file(path: str, expected_viewbox: str) -> None:
    """Parse generated SVG with ET.parse and assert zero <text>/<tspan> tags."""
    tree = ET.parse(path)
    root = tree.getroot()
    if not root.tag.endswith("svg"):
        raise AssertionError(f"{path}: root tag is not <svg>")
    vb = root.attrib.get("viewBox")
    if vb != expected_viewbox:
        raise AssertionError(f"{path}: viewBox {vb!r} != {expected_viewbox!r}")
    for elem in root.iter():
        local = elem.tag.split("}")[-1]
        if local in ("text", "tspan"):
            raise AssertionError(f"{path}: forbidden <{local}> element found")


def main() -> int:
    os.makedirs(ASSETS_DIR, exist_ok=True)
    generated: list[str] = []

    for spec in CARDS:
        eye_r = TEXT_X + measure_serif_text(spec.eyebrow, EYEBROW_SIZE, style="italic")
        title_r = TEXT_X + measure_serif_text(spec.title, TITLE_SIZE, style="semibold")
        sub_r = TEXT_X + measure_serif_text(spec.subtitle, SUBTITLE_SIZE, style="italic")
        line_rs = [
            TEXT_X + measure_serif_text(line, DESC_SIZE, style="regular")
            for line in spec.lines
        ]
        stack_r = 32 + measure_serif_text(spec.stack, STACK_SIZE, style="italic")

        max_r = max(eye_r, title_r, sub_r, *line_rs, stack_r)
        if max_r > TEXT_MAX_RIGHT:
            raise AssertionError(
                f"{spec.filename}: text overflow risk (right={max_r:.1f} > {TEXT_MAX_RIGHT}, art={ART_X})"
            )

        out_path = os.path.join(ASSETS_DIR, spec.filename)
        with open(out_path, "w", encoding="utf-8") as fh:
            fh.write(build_card_svg(spec))
        verify_svg_file(out_path, f"0 0 {CARD_W} {CARD_H}")
        generated.append(out_path)
        print(
            f"✓ {spec.filename:20s} | max_r={max_r:5.1f}/{TEXT_MAX_RIGHT} | "
            f"gap={ART_X - max_r:4.1f}px | art={ART_X}..{ART_X + ART_SIZE}"
        )

    arch_title_r = ARCHIVE_TEXT_X + measure_serif_text(ARCHIVE_TITLE, ARCHIVE_TITLE_SIZE, style="semibold")
    arch_cta_l = ARCHIVE_MAX_RIGHT - measure_serif_text(ARCHIVE_CTA, ARCHIVE_CTA_SIZE, style="italic")
    arch_list_r = ARCHIVE_TEXT_X + measure_serif_text(ARCHIVE_LIST, ARCHIVE_LIST_SIZE, style="regular")
    if arch_title_r + 24 > arch_cta_l:
        raise AssertionError(
            f"card_archive.svg: title ({arch_title_r:.1f}) collides with CTA ({arch_cta_l:.1f})"
        )
    if arch_list_r > ARCHIVE_MAX_RIGHT:
        raise AssertionError(
            f"card_archive.svg: list overflow (right={arch_list_r:.1f} > {ARCHIVE_MAX_RIGHT})"
        )

    archive_path = os.path.join(ASSETS_DIR, "card_archive.svg")
    with open(archive_path, "w", encoding="utf-8") as fh:
        fh.write(build_archive_svg())
    verify_svg_file(archive_path, f"0 0 {ARCHIVE_W} {ARCHIVE_H}")
    generated.append(archive_path)
    print(
        f"✓ {'card_archive.svg':20s} | list_r={arch_list_r:5.1f}/{ARCHIVE_MAX_RIGHT} | "
        f"gap={ARCHIVE_ART_X - arch_list_r:4.1f}px | art={ARCHIVE_ART_X}..{ARCHIVE_ART_X + ARCHIVE_ART_SIZE}"
    )

    print(f"Generated and verified {len(generated)} SVGs with zero <text> tags.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
