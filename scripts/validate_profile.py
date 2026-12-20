#!/usr/bin/env python3
"""
validate_profile.py
Minimal pure-stdlib validator for Buddhadeb Banik's GitHub profile README.
"""

from __future__ import annotations

import os
import re
import sys
import xml.etree.ElementTree as ET

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
README_PATH = os.path.join(REPO_ROOT, "README.md")

REQUIRED_URLS = [
    "https://github.com/Buddhadeb-ss/Buddhadeb-ss/blob/main/contributions.md",
    "https://buddhadebbanik.pages.dev",
    "https://www.linkedin.com/in/buddhadeb-banik/",
    "https://www.youtube.com/@BBbuilds-ECE",
    "https://www.instagram.com/arc.buddha/",
    "https://leetcode.com/u/Buddha001/",
    "https://www.codechef.com/users/buddhadebbanik",
]

REQUIRED_SVGS = [
    "assets/header_dark.svg",
    "assets/header_light.svg",
]

FORBIDDEN_TEXT_PATTERNS = [
    (r"\bDSCE\b", "DSCE mention"),
    (r"(?<!BBbuilds-)\bECE\b", "ECE mention"),
    (r"\bBeagleBoard\b", "BeagleBoard mention"),
    (r"\bGSoC\b", "GSoC mention"),
    (r"capsule-render", "capsule-render reference"),
    (r"koi/koi\.gif", "git-koi reference"),
]


def main() -> int:
    with open(README_PATH, "r", encoding="utf-8") as f:
        content = f.read()

    for pat, label in FORBIDDEN_TEXT_PATTERNS:
        if re.search(pat, content, re.IGNORECASE):
            raise AssertionError(f"Unexpected {label} found in README.md")

    for url in REQUIRED_URLS:
        if url not in content:
            raise AssertionError(f"Missing required link in README.md: {url}")

    if not os.path.isfile(os.path.join(REPO_ROOT, "contributions.md")):
        raise AssertionError("contributions.md is missing")

    for rel in REQUIRED_SVGS:
        path = os.path.join(REPO_ROOT, rel)
        if not os.path.isfile(path):
            raise AssertionError(f"Missing required SVG: {rel}")
        root = ET.parse(path).getroot()
        for elem in root.iter():
            tag = elem.tag.rsplit("}", 1)[-1].lower()
            if tag in ("text", "tspan", "textpath"):
                raise AssertionError(f"SVG {rel} contains forbidden <{tag}> element")

    print("ALL TESTS PASSED: minimal animated README verified")
    return 0


if __name__ == "__main__":
    sys.exit(main())
