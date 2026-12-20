# 🌍 Open Source Contributions

A running record of my pull requests, organized into GSoC and other open-source work.

| Track | PRs | ✅ Merged | Where |
| --- | --- | --- | --- |
| 🎯 GSoC | 5 | 5 | 🐾 BeagleBoard (2 repos) |
| 🌟 Other | 8 | 8 | scrutinydebugger, pointblank-club, firstcontributions, personal (5 repos) |
| **Total** | **13** | **13** | **7 repositories** |

- **GitHub:** [@Buddhadeb-ss](https://github.com/Buddhadeb-ss)
- **Shareable link:** <https://github.com/Buddhadeb-ss/Buddhadeb-ss/blob/main/contributions.md>
- **Last updated:** 2026-12-19

---

## 🎯 GSoC Contributions

Pull requests for my Google Summer of Code (GSoC) organizations. Only GSoC orgs go here — new organizations (e.g. RTEMS) get their own subsection below as contributions land.

### 🐾 BeagleBoard

**5 PRs · 5 ✅ merged · 2 repositories**

| Repository | PR | Title | Type | Status | Date | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| [`beagleboard/greybus-zephyr`](https://github.com/beagleboard/greybus-zephyr) | [#133](https://github.com/beagleboard/greybus-zephyr/pull/133) | uart: fix line coding flow control and receive size byte order | 🐛 Bug fix | ✅ Merged | 2026-12-14 | Fixed `SET_LINE_CODING` flow-control fallthrough and receive-size byte order; added UART integration tests. |
| [`beagleboard/greybus-zephyr`](https://github.com/beagleboard/greybus-zephyr) | [#129](https://github.com/beagleboard/greybus-zephyr/pull/129) | Fix control core bugs | 🐛 Bug fix | ✅ Merged | 2026-12-11 | Fixed request leak and target cport handling in `control-gpb.c`, added invalid-cport `NULL` check, and added regression tests. |
| [`beagleboard/BeagleBoard-DeviceTrees`](https://github.com/beagleboard/BeagleBoard-DeviceTrees) | [#130](https://github.com/beagleboard/BeagleBoard-DeviceTrees/pull/130) | fixes #129 | 🐛 Bug fix | ✅ Merged | 2026-12-09 | Fixed mismatched, colliding, and misspelled `*.kernel` property names under `/chosen/overlays` across 11 arm64 overlays. |
| [`beagleboard/BeagleBoard-DeviceTrees`](https://github.com/beagleboard/BeagleBoard-DeviceTrees) | [#128](https://github.com/beagleboard/BeagleBoard-DeviceTrees/pull/128) | overlays: add missing /chosen/overlays timestamp nodes | 🐛 Bug fix | ✅ Merged | 2026-12-07 | Added missing `/chosen/overlays` timestamp nodes to the device-tree overlays. |

<!-- Future GSoC organizations: copy this template under the BeagleBoard subsection.

### 🟢 RTEMS

**0 PRs · 0 ✅ merged · 0 repositories**

| Repository | PR | Title | Type | Status | Date | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| [`rtems/<repo>`](https://github.com/rtems) | [#0](https://github.com/rtems) | Short PR title | ✨ Feature | ✅ Merged | YYYY-MM-DD | One-line note. |
-->

---

## 🌟 Other Open Source Contributions

Pull requests outside GSoC, including community projects, docs, and personal repositories.

**8 PRs · 8 ✅ merged · 5 repositories**

| Repository | PR | Title | Type | Status | Date | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| [`scrutinydebugger/scrutiny-demos`](https://github.com/scrutinydebugger/scrutiny-demos) | [#21](https://github.com/scrutinydebugger/scrutiny-demos/pull/21) | Add ESP32 Arduino PlatformIO demo | ✨ Feature | ✅ Merged | 2026-11-18 | Added an ESP32 Arduino PlatformIO demo with docs, server config, GUI dashboard, and prebuilt firmware. |
| [`scrutinydebugger/scrutiny-main`](https://github.com/scrutinydebugger/scrutiny-main) | [#470](https://github.com/scrutinydebugger/scrutiny-main/pull/470) | HMI : Add undo and redo support for widget addition and deletion | ✨ Feature | ✅ Merged | 2026-11-14 | Snapshot-based undo/redo covering widget add, delete, paste, move, resize, and z-order. |
| [`scrutinydebugger/scrutiny-main`](https://github.com/scrutinydebugger/scrutiny-main) | [#459](https://github.com/scrutinydebugger/scrutiny-main/pull/459) | HMI : Add redo support for widget movement and resizing | ✨ Feature | ✅ Merged | 2026-11-01 | Added redo for widget movement and resizing using native platform shortcuts. |
| [`scrutinydebugger/scrutiny-main`](https://github.com/scrutinydebugger/scrutiny-main) | [#455](https://github.com/scrutinydebugger/scrutiny-main/pull/455) | HMI : Add undo support for widget movement and resizing | ✨ Feature | ✅ Merged | 2026-10-30 | Added `Ctrl+Z` undo for moving and resizing widgets in Edit mode. |
| [`firstcontributions/first-contributions`](https://github.com/firstcontributions/first-contributions) | [#125844](https://github.com/firstcontributions/first-contributions/pull/125844) | Add Buddhadeb to Contributors list | 📝 Docs | ✅ Merged | 2026-10-01 | Added my name to the first-contributions contributors list. |
| [`pointblank-club/EBadge`](https://github.com/pointblank-club/EBadge) | [#8](https://github.com/pointblank-club/EBadge/pull/8) | Added all the docs for the Ebadge also modified the README | 📝 Docs | ✅ Merged | 2026-08-13 | Added EBadge project documentation and updated the README. |
| [`pointblank-club/EBadge`](https://github.com/pointblank-club/EBadge) | [#1](https://github.com/pointblank-club/EBadge/pull/1) | FILE STRUCTURE | 🧹 Chore | ✅ Merged | 2026-08-01 | Set up the initial project files and folder structure. |
| [`Buddhadeb-ss/ESP32-Browser-Camera`](https://github.com/Buddhadeb-ss/ESP32-Browser-Camera) | [#1](https://github.com/Buddhadeb-ss/ESP32-Browser-Camera/pull/1) | Add files via upload | 🧹 Chore | ✅ Merged | 2026-01-27 | Initial upload of project files (personal repository). |

---

## 📖 Legend

| Emoji | Meaning |
| --- | --- |
| ✅ | Merged |
| 🟡 | Open |
| ❌ | Closed without merge |
| 🐛 | Bug fix |
| ✨ | Feature |
| 📝 | Docs |
| 🧹 | Chore |
| 🎯 | GSoC contributions |
| 🌟 | Other open-source contributions |
| 🐾 | BeagleBoard (GSoC org) |

## 📌 Notes

- Entries within each section are ordered by merge date, newest first.
- Only BeagleBoard PRs belong in the 🎯 GSoC section; add a new org subsection (e.g. RTEMS) there when needed.
- All entries were verified against GitHub pull requests authored by `@Buddhadeb-ss`.
