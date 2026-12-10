#!/usr/bin/env python3
"""
validate_profile.py
Automated pure-stdlib validation suite for Buddhadeb Banik's GitHub Profile.
Verifies:
  1. data/pond_state.json schema and value constraints.
  2. README.md unified editorial folio structure (markers, flush 4-button &
     7-link bars, 4x2 card grid, archive card, 7 authoritative links, and zero
     raw visible prose outside HTML tags).
  3. Existence, valid SVG XML structure, and zero <text>/<tspan>/<textPath>
     elements for every referenced SVG asset (100% Source Serif 4 vector paths).
  4. Workflow & issue template integrity (no `${{ ... }}` interpolation in `run:` blocks).
  5. Strict README line budget & anti-clutter constraints.
"""

from __future__ import annotations

import argparse
import glob
from html.parser import HTMLParser
import json
import os
import re
import sys
import xml.etree.ElementTree as ET

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
README_PATH = os.path.join(REPO_ROOT, "README.md")
ASSETS_DIR = os.path.join(REPO_ROOT, "assets")
POND_STATE_PATH = os.path.join(REPO_ROOT, "data", "pond_state.json")
WORKFLOWS_DIR = os.path.join(REPO_ROOT, ".github", "workflows")
ISSUE_TEMPLATE_PATH = os.path.join(REPO_ROOT, ".github", "ISSUE_TEMPLATE", "pond_action.yml")

SANCTUARY_START = "<!-- START: SANCTUARY SCENE -->"
SANCTUARY_END = "<!-- END: SANCTUARY SCENE -->"
KOI_START = "<!-- START: GIT KOI -->"
KOI_END = "<!-- END: GIT KOI -->"

AUTHORITATIVE_URLS = [
    "https://github.com/Buddhadeb-ss",
    "https://buddhadebbanik.pages.dev",
    "https://www.linkedin.com/in/buddhadeb-banik/",
    "https://www.youtube.com/@BBbuilds-ECE",
    "https://www.instagram.com/arc.buddha/",
    "https://leetcode.com/u/Buddha001/",
    "https://www.codechef.com/users/buddhadebbanik",
]

FORBIDDEN_EXTERNAL_FRAGMENTS = [
    "github-readme-stats.vercel.app",
    "github-readme-stats",
    "streak-stats.demolab.com",
    "readme-typing-svg.demolab.com",
    "readme-typing-svg",
]

LEGACY_ASSETS = [
    "assets/banner.svg",
    "assets/signal_divider.svg",
    "assets/metrics_dashboard.svg",
    "assets/coding_platforms.svg",
    "assets/header_builds.svg",
    "assets/header_us.svg",
]

FORBIDDEN_HTML_TAGS = {
    "table",
    "thead",
    "tbody",
    "tr",
    "td",
    "th",
    "details",
    "summary",
    "sub",
    "sup",
    "blockquote",
    "ul",
    "ol",
    "li",
    "h1",
    "h2",
    "h3",
    "h4",
    "h5",
    "h6",
    "pre",
    "code",
}

DISALLOWED_SVG_TEXT_TAGS = {"text", "tspan", "textpath"}

POND_ACTIONS = ("toggle-lights", "cycle-snow", "feed-koi", "hang-ornament")
VALID_LIGHTS = {"warm", "festive", "aurora"}
VALID_SNOW = {"gentle", "flurry", "clear"}

EXPECTED_BUTTON_BAR = (
    ("toggle-lights", "assets/btn_lights.svg"),
    ("cycle-snow", "assets/btn_snow.svg"),
    ("feed-koi", "assets/btn_koi.svg"),
    ("hang-ornament", "assets/btn_ornament.svg"),
)

EXPECTED_CARD_GRID = (
    ("https://github.com/Buddhadeb-ss/TinyCV-ESP32-CAM", "assets/card_tinycv.svg"),
    ("https://github.com/Buddhadeb-ss/SIH-26-Anti-Drone-System", "assets/card_sih.svg"),
    ("https://github.com/Buddhadeb-ss/Game-Development-board", "assets/card_gamedev.svg"),
    ("https://github.com/Buddhadeb-ss/CircuiteX", "assets/card_circuitex.svg"),
    ("https://github.com/Buddhadeb-ss/fruit-fly-learning", "assets/card_fruitfly.svg"),
    ("https://github.com/Buddhadeb-ss/WakeLockAlarm", "assets/card_wakelock.svg"),
    ("https://github.com/pulls?q=is%3Apr+author%3ABuddhadeb-ss", "assets/card_opensource.svg"),
    ("https://buddhadebbanik.pages.dev", "assets/card_beyond.svg"),
)

EXPECTED_ARCHIVE_CARD = (
    "https://github.com/Buddhadeb-ss?tab=repositories",
    "assets/card_archive.svg",
)

EXPECTED_FOOTER_LINKS = (
    ("https://github.com/Buddhadeb-ss", "assets/link_github.svg"),
    ("https://buddhadebbanik.pages.dev", "assets/link_portfolio.svg"),
    ("https://www.linkedin.com/in/buddhadeb-banik/", "assets/link_linkedin.svg"),
    ("https://www.youtube.com/@BBbuilds-ECE", "assets/link_youtube.svg"),
    ("https://www.instagram.com/arc.buddha/", "assets/link_instagram.svg"),
    ("https://leetcode.com/u/Buddha001/", "assets/link_leetcode.svg"),
    ("https://www.codechef.com/users/buddhadebbanik", "assets/link_codechef.svg"),
)

REQUIRED_STATIC_ASSETS = [
    *(asset for _, asset in EXPECTED_BUTTON_BAR),
    *(asset for _, asset in EXPECTED_CARD_GRID),
    EXPECTED_ARCHIVE_CARD[1],
    *(asset for _, asset in EXPECTED_FOOTER_LINKS),
]

SECRET_PATTERNS = [
    r"ghp_[A-Za-z0-9_]{30,}",
    r"gho_[A-Za-z0-9_]{30,}",
    r"github_pat_[A-Za-z0-9_]{30,}",
    r"sk-[A-Za-z0-9]{20,}",
    r"AIza[0-9A-Za-z\-_]{35}",
    r"-----BEGIN PRIVATE KEY-----",
]


class ReadmeStructureParser(HTMLParser):
    """Collect raw text nodes, forbidden tags, and linked/standalone image tags."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=False)
        self.forbidden_tags: list[str] = []
        self.raw_text_nodes: list[str] = []
        self.linked_images: list[dict[str, str]] = []
        self.images: list[dict[str, str]] = []
        self._current_href: str | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag_l = tag.lower()
        if tag_l in FORBIDDEN_HTML_TAGS:
            self.forbidden_tags.append(tag_l)
        attr_map = {k.lower(): (v or "") for k, v in attrs}
        if tag_l == "a":
            self._current_href = attr_map.get("href", "")
        elif tag_l == "img":
            self._record_img(attr_map)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag_l = tag.lower()
        if tag_l in FORBIDDEN_HTML_TAGS:
            self.forbidden_tags.append(tag_l)
        if tag_l == "img":
            attr_map = {k.lower(): (v or "") for k, v in attrs}
            self._record_img(attr_map)

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == "a":
            self._current_href = None

    def handle_data(self, data: str) -> None:
        if data.strip():
            self.raw_text_nodes.append(data.strip())

    def _record_img(self, attr_map: dict[str, str]) -> None:
        entry = {
            "src": attr_map.get("src", ""),
            "alt": attr_map.get("alt", ""),
            "width": attr_map.get("width", ""),
            "href": self._current_href or "",
        }
        self.images.append(entry)
        if self._current_href is not None:
            self.linked_images.append(entry)


def scan_for_secrets(text: str, label: str) -> None:
    """Assert that no accidental credential or token patterns appear in `text`."""
    for pat in SECRET_PATTERNS:
        if re.search(pat, text):
            raise AssertionError(f"Potential secret pattern matching {pat!r} found in {label}")


def check_markers(content: str, start_marker: str, end_marker: str, label: str) -> str:
    """Verify paired HTML markers exist in order and return the inner slice."""
    start_idx = content.find(start_marker)
    end_idx = content.find(end_marker)
    if start_idx == -1 or end_idx == -1:
        raise AssertionError(f"Missing {label} markers ({start_marker} / {end_marker}) in README.md")
    if end_idx <= start_idx:
        raise AssertionError(f"Malformed {label} marker ordering in README.md")
    return content[start_idx + len(start_marker) : end_idx]


def check_pond_state(pond_state_path: str = POND_STATE_PATH) -> dict:
    """Validate `data/pond_state.json` existence, schema, and value ranges."""
    print("[1/5] Validating data/pond_state.json schema...")
    if not os.path.isfile(pond_state_path):
        raise AssertionError(f"Missing pond state file: {pond_state_path}")

    with open(pond_state_path, "r", encoding="utf-8") as f:
        raw = f.read()
    scan_for_secrets(raw, "data/pond_state.json")

    try:
        state = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise AssertionError(f"Invalid JSON in data/pond_state.json: {exc}") from exc

    if not isinstance(state, dict):
        raise AssertionError("data/pond_state.json root must be a JSON object")

    required_keys = {"revision", "lights", "snow", "koi_fed", "last_visitor", "ornaments"}
    missing = sorted(required_keys - state.keys())
    if missing:
        raise AssertionError(f"data/pond_state.json missing required keys: {missing}")

    rev = state["revision"]
    if not isinstance(rev, int) or isinstance(rev, bool) or rev < 1:
        raise AssertionError(f"Invalid pond_state.revision: {rev!r} (expected int >= 1)")

    if state["lights"] not in VALID_LIGHTS:
        raise AssertionError(f"Invalid pond_state.lights: {state['lights']!r} (expected one of {sorted(VALID_LIGHTS)})")

    if state["snow"] not in VALID_SNOW:
        raise AssertionError(f"Invalid pond_state.snow: {state['snow']!r} (expected one of {sorted(VALID_SNOW)})")

    koi_fed = state["koi_fed"]
    if not isinstance(koi_fed, int) or isinstance(koi_fed, bool) or koi_fed < 0:
        raise AssertionError(f"Invalid pond_state.koi_fed: {koi_fed!r} (expected int >= 0)")

    visitor = state["last_visitor"]
    if not isinstance(visitor, str) or not visitor.strip() or len(visitor) > 64:
        raise AssertionError(f"Invalid pond_state.last_visitor: {visitor!r}")

    ornaments = state["ornaments"]
    if not isinstance(ornaments, list) or len(ornaments) > 5:
        raise AssertionError(f"Invalid pond_state.ornaments: expected list with <= 5 items, got {type(ornaments).__name__}")

    for idx, orn in enumerate(ornaments):
        if not isinstance(orn, dict):
            raise AssertionError(f"pond_state.ornaments[{idx}] must be an object")
        for key in ("tag", "note", "color"):
            if key not in orn or not isinstance(orn[key], str):
                raise AssertionError(f"pond_state.ornaments[{idx}].{key} missing or not a string")
        if not (1 <= len(orn["tag"].strip()) <= 12):
            raise AssertionError(f"pond_state.ornaments[{idx}].tag length invalid: {orn['tag']!r}")
        note = orn["note"]
        if len(note) > 40 or any(ord(ch) < 0x20 or ord(ch) > 0x7E for ch in note):
            raise AssertionError(f"pond_state.ornaments[{idx}].note invalid (must be printable ASCII <= 40 chars): {note!r}")
        if not re.fullmatch(r"#[0-9A-Fa-f]{6}", orn["color"]):
            raise AssertionError(f"pond_state.ornaments[{idx}].color invalid hex color: {orn['color']!r}")

    print(f"  ✓ Pond state valid (rev={rev}, lights={state['lights']}, snow={state['snow']}, ornaments={len(ornaments)}).")
    return state


def _check_no_raw_prose(content: str) -> ReadmeStructureParser:
    """Assert README.md contains zero raw visible prose or forbidden tags outside SVGs."""
    without_comments = re.sub(r"<!--.*?-->", "", content, flags=re.DOTALL)
    without_tags = re.sub(r"<[^>]+>", "", without_comments)
    if without_tags.strip():
        snippet = without_tags.strip().splitlines()[0][:80]
        raise AssertionError(f"Raw visible text detected outside HTML/SVG holders in README.md: {snippet!r}")
    if "<" in without_tags or ">" in without_tags:
        raise AssertionError("Unclosed HTML angle bracket detected in README.md")

    parser = ReadmeStructureParser()
    parser.feed(content)
    parser.close()

    if parser.forbidden_tags:
        raise AssertionError(f"Forbidden HTML tag(s) in README.md: {sorted(set(parser.forbidden_tags))}")
    if parser.raw_text_nodes:
        raise AssertionError(f"Raw text node(s) detected inside README.md HTML: {parser.raw_text_nodes[0]!r}")
    return parser


def _check_flush_bar(
    content: str,
    link_pattern: str,
    expected_items: tuple[tuple[str, str], ...],
    expected_width: str,
    label: str,
) -> int:
    """Verify a flush horizontal bar of `<a><img .../></a>` links and return its start index."""
    matches = re.findall(link_pattern, content)
    if len(matches) != len(expected_items):
        raise AssertionError(
            f"Expected {len(expected_items)} {label} links, found {len(matches)}"
        )

    joined = "".join(matches)
    pos = content.find(joined)
    if pos == -1:
        raise AssertionError(
            f"{label} <a> tags must be flush with zero spaces or newlines between </a><a"
        )

    for snippet, (expected_key, expected_asset) in zip(matches, expected_items):
        if expected_key not in snippet:
            raise AssertionError(f"{label} slot expected {expected_key!r}, got {snippet!r}")
        if f'src="{expected_asset}"' not in snippet:
            raise AssertionError(f"{label} slot expected asset {expected_asset!r}, got {snippet!r}")
        if f'width="{expected_width}"' not in snippet:
            raise AssertionError(f"{label} asset {expected_asset!r} must specify width=\"{expected_width}\"")
    return pos


def _check_card_grid(content: str, parser: ReadmeStructureParser) -> int:
    """Verify the continuous 4x2 grid of clickable cards and return its start index."""
    linked_by_asset = {img["src"]: img for img in parser.linked_images}

    for url, asset in EXPECTED_CARD_GRID:
        entry = linked_by_asset.get(asset)
        if not entry:
            raise AssertionError(f"Missing clickable grid card in README.md: {asset}")
        if entry["href"] != url:
            raise AssertionError(f"Grid card {asset} links to {entry['href']!r}, expected {url!r}")
        if entry["width"] != "49.5%":
            raise AssertionError(f"Grid card {asset} must use width=\"49.5%\", got {entry['width']!r}")

    first_row_pos = -1
    for row_idx in range(0, len(EXPECTED_CARD_GRID), 2):
        (left_url, left_asset), (right_url, right_asset) = (
            EXPECTED_CARD_GRID[row_idx],
            EXPECTED_CARD_GRID[row_idx + 1],
        )
        pair_re = (
            rf'<a\s+href="{re.escape(left_url)}"[^>]*>\s*'
            rf'<img\b[^>]*\bsrc="{re.escape(left_asset)}"[^>]*>\s*</a>'
            r" "
            rf'<a\s+href="{re.escape(right_url)}"[^>]*>\s*'
            rf'<img\b[^>]*\bsrc="{re.escape(right_asset)}"[^>]*>\s*</a>'
            + (r"\s*<br\s*/?>" if row_idx < len(EXPECTED_CARD_GRID) - 2 else r"")
        )
        match = re.search(pair_re, content)
        if not match:
            raise AssertionError(
                f"Grid row {row_idx // 2 + 1} ({left_asset}, {right_asset}) must be a single-space pair"
                + (" terminated by <br/>" if row_idx < len(EXPECTED_CARD_GRID) - 2 else "")
            )
        if row_idx == 0:
            first_row_pos = match.start()
    return first_row_pos


def check_readme(pond_state: dict, repo_root: str = REPO_ROOT) -> str:
    """Validate README.md unified structure, markers, flush bars, grid, links, and prose absence."""
    print("[2/5] Validating README.md unified editorial structure & zero raw prose...")
    readme_path = os.path.join(repo_root, "README.md")
    if not os.path.isfile(readme_path):
        raise AssertionError("README.md is missing!")

    with open(readme_path, "r", encoding="utf-8") as f:
        content = f.read()

    if len(content.strip()) < 300:
        raise AssertionError(f"README.md unexpectedly short ({len(content)} chars)")

    scan_for_secrets(content, "README.md")

    for bad_frag in FORBIDDEN_EXTERNAL_FRAGMENTS:
        if bad_frag.lower() in content.lower():
            raise AssertionError(f"Forbidden external stat card/widget URL fragment in README.md: {bad_frag}")

    for legacy_asset in LEGACY_ASSETS:
        if legacy_asset in content:
            raise AssertionError(f"Legacy asset still referenced in README.md: {legacy_asset}")

    parser = _check_no_raw_prose(content)

    sanctuary_block = check_markers(content, SANCTUARY_START, SANCTUARY_END, "sanctuary scene")
    expected_scene = f"assets/sanctuary-{pond_state['revision']}.svg"
    if expected_scene not in sanctuary_block:
        raise AssertionError(f"Sanctuary block does not reference current scene '{expected_scene}'")
    scene_imgs = [img for img in parser.images if img["src"] == expected_scene]
    if not scene_imgs or scene_imgs[0]["width"] != "100%":
        raise AssertionError(f"Sanctuary scene {expected_scene} must be rendered at width=\"100%\"")

    btn_pos = _check_flush_bar(
        content=content,
        link_pattern=(
            r'<a\s+href="https://github\.com/Buddhadeb-ss/Buddhadeb-ss/issues/new\?template=pond_action\.yml[^"]*"[^>]*>'
            r'\s*<img\b[^>]*\bsrc="assets/btn_[a-z]+\.svg"[^>]*>\s*</a>'
        ),
        expected_items=EXPECTED_BUTTON_BAR,
        expected_width="25%",
        label="interactive pond control bar",
    )

    grid_pos = _check_card_grid(content, parser)

    archive_url, archive_asset = EXPECTED_ARCHIVE_CARD
    archive_imgs = [img for img in parser.linked_images if img["src"] == archive_asset]
    if not archive_imgs or archive_imgs[0]["href"] != archive_url or archive_imgs[0]["width"] != "100%":
        raise AssertionError(
            f"Archive card {archive_asset} must link to {archive_url!r} at width=\"100%\""
        )
    archive_pos = content.find(archive_asset)

    linked_hrefs = {img["href"] for img in parser.linked_images}
    for url in AUTHORITATIVE_URLS:
        if url not in linked_hrefs:
            raise AssertionError(f"Authoritative link href missing from README.md: {url}")

    footer_pos = _check_flush_bar(
        content=content,
        link_pattern=r'<a\s+href="https://[^"]+"[^>]*>\s*<img\b[^>]*\bsrc="assets/link_[a-z]+\.svg"[^>]*>\s*</a>',
        expected_items=EXPECTED_FOOTER_LINKS,
        expected_width="14.2%",
        label="editorial footer link bar",
    )

    koi_block = check_markers(content, KOI_START, KOI_END, "git koi")
    koi_pos = content.find(KOI_START)
    if not (content.find(SANCTUARY_END) < btn_pos < grid_pos < archive_pos < footer_pos < koi_pos):
        raise AssertionError("README.md sections are not in continuous folio order (Sanctuary -> Buttons -> Grid -> Archive -> Footer -> Git Koi)")

    after_koi = content[content.find(KOI_END) + len(KOI_END) :]
    if after_koi.strip():
        raise AssertionError("README.md must end cleanly at <!-- END: GIT KOI -->")

    koi_gif_path = os.path.join(repo_root, "koi", "koi.gif")
    koi_gif_exists = os.path.isfile(koi_gif_path)
    if koi_gif_exists:
        if "koi/koi.gif" not in koi_block:
            raise AssertionError("koi/koi.gif exists on disk but is not referenced inside GIT KOI markers")
    else:
        if koi_block.strip():
            raise AssertionError("GIT KOI block must be empty when koi/koi.gif does not exist on disk")
        if "koi/koi.gif" in content:
            raise AssertionError("README.md references koi/koi.gif before koi/koi.gif exists on disk")

    print("  ✓ Unified README structure, markers, flush bars, 4x2 grid, archive, 7 links & zero raw prose verified.")
    return content


def check_assets(readme_content: str, pond_state: dict, repo_root: str = REPO_ROOT) -> None:
    """Verify every referenced SVG exists, parses via ET.parse, and has ZERO <text> elements."""
    print("[3/5] Validating all referenced SVG assets, XML integrity & zero <text> tags...")
    referenced = sorted(set(re.findall(r"assets/[A-Za-z0-9_./-]+\.svg", readme_content)))
    if not referenced:
        raise AssertionError("No assets/*.svg files referenced in README.md")

    expected_scene = f"assets/sanctuary-{pond_state['revision']}.svg"
    for req in [expected_scene, *REQUIRED_STATIC_ASSETS]:
        if req not in referenced:
            raise AssertionError(f"Expected SVG asset not referenced in README.md: {req}")

    for obsolete in LEGACY_ASSETS:
        if os.path.exists(os.path.join(repo_root, obsolete)):
            raise AssertionError(f"Obsolete/legacy SVG asset still exists on disk: {obsolete}")

    for rel_path in referenced:
        full_path = os.path.join(repo_root, rel_path)
        if not os.path.isfile(full_path):
            raise AssertionError(f"Referenced SVG asset missing on disk: {rel_path}")
        try:
            tree = ET.parse(full_path)
            root = tree.getroot()
        except ET.ParseError as exc:
            raise AssertionError(f"Invalid SVG XML in {rel_path}: {exc}") from exc
        if not root.tag.endswith("svg"):
            raise AssertionError(f"Root tag in {rel_path} is not <svg>: {root.tag}")
        if "viewBox" not in root.attrib:
            raise AssertionError(f"SVG {rel_path} is missing a viewBox attribute")

        for elem in root.iter():
            local_tag = elem.tag.split("}", 1)[-1] if isinstance(elem.tag, str) else ""
            if local_tag.lower() in DISALLOWED_SVG_TEXT_TAGS:
                raise AssertionError(
                    f"SVG {rel_path} contains forbidden <{local_tag}> element; "
                    "all typography must be Source Serif 4 vector <path> outlines"
                )

    print(f"  ✓ All {len(referenced)} referenced SVG assets exist, parse cleanly & contain zero <text> elements.")


def extract_yaml_run_blocks(yaml_text: str) -> list[tuple[int, str]]:
    """Extract `(line_number, body)` pairs for every `run:` key in a YAML file (stdlib-only)."""
    lines = yaml_text.splitlines()
    blocks: list[tuple[int, str]] = []
    run_key_re = re.compile(r"^(\s*)(?:-\s*)?run\s*:\s*(.*)$")
    i = 0
    total = len(lines)

    while i < total:
        line = lines[i]
        stripped = line.lstrip()
        if not stripped or stripped.startswith("#"):
            i += 1
            continue
        match = run_key_re.match(line)
        if not match:
            i += 1
            continue

        prefix_ws = len(match.group(1))
        after_ws = line[prefix_ws:]
        key_indent = prefix_ws + (2 if after_ws.startswith("- ") else 0)
        rhs = match.group(2).strip()
        start_line = i + 1
        is_block_scalar = bool(re.match(r"^[|>][+-]?\d*(?:\s+#.*)?$", rhs))

        collected = [] if is_block_scalar else [rhs]
        i += 1
        while i < total:
            cur = lines[i]
            if not cur.strip():
                if is_block_scalar:
                    collected.append("")
                i += 1
                continue
            cur_indent = len(cur) - len(cur.lstrip(" "))
            if cur_indent <= key_indent:
                break
            if not is_block_scalar and re.match(r"^\s*(?:-\s*)?[A-Za-z0-9_.-]+\s*:", cur):
                break
            collected.append(cur)
            i += 1

        blocks.append((start_line, "\n".join(collected)))

    return blocks


def check_yaml_file_safety(path: str, rel_label: str) -> str:
    """Validate basic YAML formatting and verify zero `${{ ... }}` in any `run:` block."""
    with open(path, "r", encoding="utf-8") as f:
        text = f.read()

    scan_for_secrets(text, rel_label)
    for lineno, line in enumerate(text.splitlines(), start=1):
        if re.match(r"^[ ]*\t", line):
            raise AssertionError(f"Tab indentation detected in {rel_label}:{lineno}")

    for start_line, block in extract_yaml_run_blocks(text):
        if re.search(r"\$\{\{.*?\}\}", block, re.DOTALL):
            raise AssertionError(
                f"Unsafe GitHub expression interpolation '${{{{ ... }}}}' inside run: block in {rel_label}:{start_line}"
            )

    return text


def check_workflows(repo_root: str = REPO_ROOT) -> None:
    """Validate `.github/workflows/*.yml` and `.github/ISSUE_TEMPLATE/pond_action.yml`."""
    print("[4/5] Validating workflows and issue template security...")
    issue_template_path = os.path.join(repo_root, ".github", "ISSUE_TEMPLATE", "pond_action.yml")
    workflows_dir = os.path.join(repo_root, ".github", "workflows")

    if not os.path.isfile(issue_template_path):
        raise AssertionError(f"Missing issue template: {issue_template_path}")
    issue_tpl = check_yaml_file_safety(issue_template_path, ".github/ISSUE_TEMPLATE/pond_action.yml")
    for action in POND_ACTIONS:
        if action not in issue_tpl:
            raise AssertionError(f"Issue template missing action option: {action}")

    workflow_files = sorted(
        glob.glob(os.path.join(workflows_dir, "*.yml")) + glob.glob(os.path.join(workflows_dir, "*.yaml"))
    )
    if not workflow_files:
        raise AssertionError("No workflow files found under .github/workflows/")

    checked_names = set()
    for wf_path in workflow_files:
        rel_name = os.path.relpath(wf_path, repo_root)
        wf_text = check_yaml_file_safety(wf_path, rel_name)
        checked_names.add(os.path.basename(wf_path))
        if "on:" not in wf_text or "jobs:" not in wf_text:
            raise AssertionError(f"Workflow {rel_name} missing required 'on:' or 'jobs:' section")

    if "pond-interaction.yml" not in checked_names:
        raise AssertionError("Missing required workflow: .github/workflows/pond-interaction.yml")
    if "profile-refresh.yml" not in checked_names:
        raise AssertionError("Missing required workflow: .github/workflows/profile-refresh.yml")

    with open(os.path.join(workflows_dir, "pond-interaction.yml"), "r", encoding="utf-8") as f:
        pond_wf = f.read()
    for required_token in ("issues:", "permissions:", "concurrency:", "generate_assets.py --from-issue", "validate_profile.py"):
        if required_token not in pond_wf:
            raise AssertionError(f"pond-interaction.yml missing expected element: {required_token}")

    with open(os.path.join(workflows_dir, "profile-refresh.yml"), "r", encoding="utf-8") as f:
        refresh_wf = f.read()
    for required_token in ("workflow_dispatch:", "schedule:", "permissions:", "generate_assets.py", "validate_profile.py"):
        if required_token not in refresh_wf:
            raise AssertionError(f"profile-refresh.yml missing expected element: {required_token}")

    print(f"  ✓ Verified {len(workflow_files)} workflow(s) and pond_action.yml (zero `${{{{ ... }}}}` in run: blocks).")


def check_line_budget(readme_content: str) -> None:
    """Verify README.md stays concise (~25 lines) and clutter-free."""
    print("[5/5] Checking README line budget & clutter constraints...")
    line_count = len(readme_content.splitlines())
    if line_count > 45:
        raise AssertionError(f"README.md exceeded unified folio line budget ({line_count} lines > 45)")
    if "<table" in readme_content.lower():
        raise AssertionError("README.md should not contain <table> layouts")
    if "<details" in readme_content.lower():
        raise AssertionError("README.md should not contain <details> raw text blocks")
    print(f"  ✓ README.md is concise ({line_count} lines) with zero <table> or <details> clutter.")


def run_validation(repo_root: str = REPO_ROOT) -> int:
    """Execute all 5 validation stages against `repo_root`."""
    print("=== Running Profile Validation Suite ===")
    try:
        pond_state = check_pond_state(os.path.join(repo_root, "data", "pond_state.json"))
        readme_content = check_readme(pond_state, repo_root=repo_root)
        check_assets(readme_content, pond_state, repo_root=repo_root)
        check_workflows(repo_root=repo_root)
        check_line_budget(readme_content)
        print("\n==========================================")
        print("ALL TESTS PASSED: PROFILE READY & VERIFIED")
        print("==========================================")
        return 0
    except AssertionError as exc:
        print(f"\n❌ VALIDATION FAILED: {exc}")
        return 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate Buddhadeb-ss GitHub profile repository.")
    parser.add_argument(
        "--root",
        default=REPO_ROOT,
        help="Optional repository root directory to validate (defaults to parent of scripts/).",
    )
    args = parser.parse_args(argv)
    return run_validation(os.path.abspath(args.root))


if __name__ == "__main__":
    sys.exit(main())
