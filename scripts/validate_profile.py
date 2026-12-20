#!/usr/bin/env python3
"""
validate_profile.py
Automated pure-stdlib validation suite for Buddhadeb Banik's simplified GitHub Profile.
Verifies:
  1. data/pond_state.json schema and value constraints.
  2. README.md minimal layout (Winter Workshop banner + 8 flush editorial links,
     including contributions.md, with zero raw prose, zero projects, and zero git-koi).
  3. Existence, valid SVG XML structure, and zero <text>/<tspan>/<textPath>
     elements for every referenced SVG asset (100% Source Serif 4 vector paths).
  4. Removal of obsolete project cards, pond buttons, koi/ artifacts, and bot workflows.
  5. Strict README line budget & anti-clutter constraints.
"""

from __future__ import annotations

import argparse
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

SANCTUARY_START = "<!-- START: SANCTUARY SCENE -->"
SANCTUARY_END = "<!-- END: SANCTUARY SCENE -->"

AUTHORITATIVE_URLS = [
    "https://github.com/Buddhadeb-ss/Buddhadeb-ss/blob/main/contributions.md",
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
    "koi/koi.gif",
    "git-koi",
    "START: GIT KOI",
    "END: GIT KOI",
    "pond_action.yml",
]

OBSOLETE_PATHS = [
    "koi",
    "scripts/generate_cards.py",
    ".github/ISSUE_TEMPLATE/pond_action.yml",
    ".github/workflows/pond-interaction.yml",
    ".github/workflows/profile-refresh.yml",
    "assets/banner.svg",
    "assets/signal_divider.svg",
    "assets/metrics_dashboard.svg",
    "assets/coding_platforms.svg",
    "assets/header_builds.svg",
    "assets/header_us.svg",
    "assets/sanctuary-koi.svg",
    "assets/btn_lights.svg",
    "assets/btn_snow.svg",
    "assets/btn_koi.svg",
    "assets/btn_ornament.svg",
    "assets/card_tinycv.svg",
    "assets/card_sih.svg",
    "assets/card_gamedev.svg",
    "assets/card_circuitex.svg",
    "assets/card_fruitfly.svg",
    "assets/card_wakelock.svg",
    "assets/card_opensource.svg",
    "assets/card_beyond.svg",
    "assets/card_archive.svg",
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
VALID_LIGHTS = {"warm", "festive", "aurora"}
VALID_SNOW = {"gentle", "flurry", "clear"}

EXPECTED_LINKS = (
    ("https://github.com/Buddhadeb-ss/Buddhadeb-ss/blob/main/contributions.md", "assets/link_contributions.svg"),
    ("https://github.com/Buddhadeb-ss", "assets/link_github.svg"),
    ("https://buddhadebbanik.pages.dev", "assets/link_portfolio.svg"),
    ("https://www.linkedin.com/in/buddhadeb-banik/", "assets/link_linkedin.svg"),
    ("https://www.youtube.com/@BBbuilds-ECE", "assets/link_youtube.svg"),
    ("https://www.instagram.com/arc.buddha/", "assets/link_instagram.svg"),
    ("https://leetcode.com/u/Buddha001/", "assets/link_leetcode.svg"),
    ("https://www.codechef.com/users/buddhadebbanik", "assets/link_codechef.svg"),
)

REQUIRED_STATIC_ASSETS = [asset for _, asset in EXPECTED_LINKS]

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

    state = json.loads(raw)
    if not isinstance(state, dict):
        raise AssertionError("data/pond_state.json root must be a JSON object")

    required_keys = {"revision", "lights", "snow", "koi_fed", "last_visitor", "ornaments"}
    missing = sorted(required_keys - state.keys())
    if missing:
        raise AssertionError(f"data/pond_state.json missing required keys: {missing}")

    rev = state["revision"]
    if not isinstance(rev, int) or isinstance(rev, bool) or rev < 1:
        raise AssertionError(f"Invalid pond_state.revision: {rev!r}")
    if state["lights"] not in VALID_LIGHTS:
        raise AssertionError(f"Invalid pond_state.lights: {state['lights']!r}")
    if state["snow"] not in VALID_SNOW:
        raise AssertionError(f"Invalid pond_state.snow: {state['snow']!r}")

    print(f"  ✓ Pond state valid (rev={rev}, lights={state['lights']}, snow={state['snow']}).")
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


def _check_flush_links(content: str) -> None:
    """Verify the flush horizontal bar of 8 `<a><img .../></a>` editorial links."""
    pattern = r'<a\s+href="https://[^"]+"[^>]*>\s*<img\b[^>]*\bsrc="assets/link_[a-z]+\.svg"[^>]*>\s*</a>'
    matches = re.findall(pattern, content)
    if len(matches) != len(EXPECTED_LINKS):
        raise AssertionError(f"Expected {len(EXPECTED_LINKS)} link items, found {len(matches)}")

    joined = "".join(matches)
    if content.find(joined) == -1:
        raise AssertionError("Footer link <a> tags must be flush with zero spaces/newlines between </a><a")

    for snippet, (expected_url, expected_asset) in zip(matches, EXPECTED_LINKS):
        if f'href="{expected_url}"' not in snippet:
            raise AssertionError(f"Link slot expected href {expected_url!r}, got {snippet!r}")
        if f'src="{expected_asset}"' not in snippet:
            raise AssertionError(f"Link slot expected asset {expected_asset!r}, got {snippet!r}")
        if 'width="12.5%"' not in snippet:
            raise AssertionError(f"Link asset {expected_asset!r} must specify width=\"12.5%\"")


def check_readme(pond_state: dict, repo_root: str = REPO_ROOT) -> str:
    """Validate README.md minimal layout, banner, flush links, and absence of removed blocks."""
    print("[2/5] Validating README.md minimal layout & zero raw prose...")
    readme_path = os.path.join(repo_root, "README.md")
    if not os.path.isfile(readme_path):
        raise AssertionError("README.md is missing!")

    with open(readme_path, "r", encoding="utf-8") as f:
        content = f.read()

    scan_for_secrets(content, "README.md")

    for bad_frag in FORBIDDEN_EXTERNAL_FRAGMENTS:
        if bad_frag.lower() in content.lower():
            raise AssertionError(f"Forbidden/removed fragment in README.md: {bad_frag}")

    parser = _check_no_raw_prose(content)

    sanctuary_block = check_markers(content, SANCTUARY_START, SANCTUARY_END, "sanctuary scene")
    expected_scene = f"assets/sanctuary-{pond_state['revision']}.svg"
    if expected_scene not in sanctuary_block:
        raise AssertionError(f"Sanctuary block does not reference '{expected_scene}'")

    if len(parser.images) != 1 + len(EXPECTED_LINKS):
        raise AssertionError(
            f"Expected exactly {1 + len(EXPECTED_LINKS)} images (1 banner + {len(EXPECTED_LINKS)} links), found {len(parser.images)}"
        )

    scene_imgs = [img for img in parser.images if img["src"] == expected_scene]
    if not scene_imgs or scene_imgs[0]["width"] != "100%":
        raise AssertionError(f"Sanctuary scene {expected_scene} must be rendered at width=\"100%\"")

    _check_flush_links(content)

    linked_hrefs = {img["href"] for img in parser.linked_images}
    for url in AUTHORITATIVE_URLS:
        if url not in linked_hrefs:
            raise AssertionError(f"Authoritative link href missing from README.md: {url}")

    if not os.path.isfile(os.path.join(repo_root, "contributions.md")):
        raise AssertionError("contributions.md is missing on disk!")

    print("  ✓ Minimal README (banner + 8 flush links including contributions.md) verified.")
    return content


def check_assets(readme_content: str, pond_state: dict, repo_root: str = REPO_ROOT) -> None:
    """Verify every referenced SVG exists, parses via ET.parse, and has ZERO <text> elements."""
    print("[3/5] Validating all referenced SVG assets & XML integrity...")
    referenced = sorted(set(re.findall(r"assets/[A-Za-z0-9_./-]+\.svg", readme_content)))
    expected_scene = f"assets/sanctuary-{pond_state['revision']}.svg"
    for req in [expected_scene, *REQUIRED_STATIC_ASSETS]:
        if req not in referenced:
            raise AssertionError(f"Expected SVG asset not referenced in README.md: {req}")

    for rel_path in referenced:
        full_path = os.path.join(repo_root, rel_path)
        if not os.path.isfile(full_path):
            raise AssertionError(f"Referenced SVG asset missing on disk: {rel_path}")
        tree = ET.parse(full_path)
        root = tree.getroot()
        if not root.tag.endswith("svg"):
            raise AssertionError(f"Root tag in {rel_path} is not <svg>")
        if "viewBox" not in root.attrib:
            raise AssertionError(f"SVG {rel_path} is missing viewBox")
        for elem in root.iter():
            local_tag = elem.tag.split("}", 1)[-1] if isinstance(elem.tag, str) else ""
            if local_tag.lower() in DISALLOWED_SVG_TEXT_TAGS:
                raise AssertionError(f"SVG {rel_path} contains forbidden <{local_tag}> element")

    print(f"  ✓ All {len(referenced)} referenced SVG assets exist, parse cleanly & contain zero <text> elements.")


def check_cleanup(repo_root: str = REPO_ROOT) -> None:
    """Verify removed cards, buttons, git-koi, and auto-commit workflows are gone."""
    print("[4/5] Verifying removal of git-koi, project cards, buttons & auto-commit workflows...")
    for rel in OBSOLETE_PATHS:
        if os.path.exists(os.path.join(repo_root, rel)):
            raise AssertionError(f"Obsolete/disabled path still exists on disk: {rel}")
    print("  ✓ All removed assets, koi/, and auto-commit workflows are cleanly absent.")


def check_line_budget(readme_content: str) -> None:
    """Verify README.md stays ultra-minimal (<= 15 lines)."""
    print("[5/5] Checking README line budget & clutter constraints...")
    line_count = len(readme_content.splitlines())
    if line_count > 15:
        raise AssertionError(f"README.md exceeded simple line budget ({line_count} lines > 15)")
    print(f"  ✓ README.md is ultra-minimal ({line_count} lines).")


def run_validation(repo_root: str = REPO_ROOT) -> int:
    """Execute all 5 validation stages against `repo_root`."""
    print("=== Running Profile Validation Suite ===")
    try:
        pond_state = check_pond_state(os.path.join(repo_root, "data", "pond_state.json"))
        readme_content = check_readme(pond_state, repo_root=repo_root)
        check_assets(readme_content, pond_state, repo_root=repo_root)
        check_cleanup(repo_root=repo_root)
        check_line_budget(readme_content)
        print("\n==========================================")
        print("ALL TESTS PASSED: PROFILE READY & VERIFIED")
        print("==========================================")
        return 0
    except AssertionError as exc:
        print(f"\n❌ VALIDATION FAILED: {exc}")
        return 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate Buddhadeb-ss simplified GitHub profile repository.")
    parser.add_argument(
        "--root",
        default=REPO_ROOT,
        help="Optional repository root directory to validate.",
    )
    args = parser.parse_args(argv)
    return run_validation(os.path.abspath(args.root))


if __name__ == "__main__":
    sys.exit(main())
