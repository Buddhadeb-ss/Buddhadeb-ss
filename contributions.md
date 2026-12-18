# Open Source Contributions

A running record of my pull requests across open-source projects and personal repositories.

- **Total PRs:** 12 &nbsp;·&nbsp; **Merged:** 12 &nbsp;·&nbsp; **Repositories:** 7
- **GitHub:** [@Buddhadeb-ss](https://github.com/Buddhadeb-ss)
- **Shareable link:** <https://github.com/Buddhadeb-ss/Buddhadeb-ss/blob/main/contributions.md>
- **Last updated:** 2026-12-19

## Pull Requests

Entries are ordered by merge date, newest first.

| Repository | PR | Title | Type | Status | Date | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| [beagleboard/greybus-zephyr](https://github.com/beagleboard/greybus-zephyr) | [#133](https://github.com/beagleboard/greybus-zephyr/pull/133) | uart: fix line coding flow control and receive size byte order | Bug fix | Merged | 2026-12-14 | Added the missing `break` in the `SET_LINE_CODING` flow-control switch so RTS/CTS requests no longer return `GB_OP_INVALID` and skip `uart_configure()`; fixed receive size byte order; added tests. |
| [beagleboard/greybus-zephyr](https://github.com/beagleboard/greybus-zephyr) | [#129](https://github.com/beagleboard/greybus-zephyr/pull/129) | Fix control core bugs | Bug fix | Merged | 2026-12-11 | Fixed the request leak and target cport handling in `control-gpb.c`, added a `NULL` check for invalid cports in `greybus_rx_handler()`, and added regression tests (15/15 twister suites passing). |
| [beagleboard/BeagleBoard-DeviceTrees](https://github.com/beagleboard/BeagleBoard-DeviceTrees) | [#130](https://github.com/beagleboard/BeagleBoard-DeviceTrees/pull/130) | fixes #129 | Bug fix | Merged | 2026-12-09 | Corrected mismatched, colliding, and misspelled `*.kernel` property names under `/chosen/overlays` across 11 arm64 overlays. |
| [beagleboard/BeagleBoard-DeviceTrees](https://github.com/beagleboard/BeagleBoard-DeviceTrees) | [#128](https://github.com/beagleboard/BeagleBoard-DeviceTrees/pull/128) | overlays: add missing /chosen/overlays timestamp nodes | Bug fix | Merged | 2026-12-07 | Added missing `/chosen/overlays` timestamp nodes to the device-tree overlays. |
| [scrutinydebugger/scrutiny-demos](https://github.com/scrutinydebugger/scrutiny-demos) | [#21](https://github.com/scrutinydebugger/scrutiny-demos/pull/21) | Add ESP32 Arduino PlatformIO demo | Feature | Merged | 2026-11-18 | Added an ESP32 Arduino demo built with PlatformIO and Scrutiny Embedded, with build/upload docs, server configuration, GUI dashboard, variable aliases, and prebuilt firmware. |
| [scrutinydebugger/scrutiny-main](https://github.com/scrutinydebugger/scrutiny-main) | [#470](https://github.com/scrutinydebugger/scrutiny-main/pull/470) | HMI : Add undo and redo support for widget addition and deletion | Feature | Merged | 2026-11-14 | Refactored undo/redo to use workzone state snapshots, covering widget add, delete, paste, move, resize, and z-order. |
| [scrutinydebugger/scrutiny-main](https://github.com/scrutinydebugger/scrutiny-main) | [#459](https://github.com/scrutinydebugger/scrutiny-main/pull/459) | HMI : Add redo support for widget movement and resizing | Feature | Merged | 2026-11-01 | Added redo support via native platform shortcuts (Ctrl+Y / Ctrl+Shift+Z / Cmd+Shift+Z) for widget movement and resizing. |
| [scrutinydebugger/scrutiny-main](https://github.com/scrutinydebugger/scrutiny-main) | [#455](https://github.com/scrutinydebugger/scrutiny-main/pull/455) | HMI : Add undo support for widget movement and resizing | Feature | Merged | 2026-10-30 | Added `Ctrl+Z` undo support for single/multi-selection widget moves and resize-handle edits in Edit mode. |
| [firstcontributions/first-contributions](https://github.com/firstcontributions/first-contributions) | [#125844](https://github.com/firstcontributions/first-contributions/pull/125844) | Add Buddhadeb to Contributors list | Docs | Merged | 2026-10-01 | Added my name to the first-contributions contributors list. |
| [pointblank-club/EBadge](https://github.com/pointblank-club/EBadge) | [#8](https://github.com/pointblank-club/EBadge/pull/8) | Added all the docs for the Ebadge also modified the README | Docs | Merged | 2026-08-13 | Added complete documentation for the EBadge project and updated the README. |
| [pointblank-club/EBadge](https://github.com/pointblank-club/EBadge) | [#1](https://github.com/pointblank-club/EBadge/pull/1) | FILE STRUCTURE | Chore | Merged | 2026-08-01 | Set up the initial files and folder structure for the project. |
| [Buddhadeb-ss/ESP32-Browser-Camera](https://github.com/Buddhadeb-ss/ESP32-Browser-Camera) | [#1](https://github.com/Buddhadeb-ss/ESP32-Browser-Camera/pull/1) | Add files via upload | Chore | Merged | 2026-01-27 | Initial upload of project files (personal repository). |

## Notes

- Status values: `Merged`, `Open`, `Closed`.
- Type values: `Bug fix`, `Feature`, `Docs`, `Chore`.
- All entries were verified against GitHub pull requests authored by `@Buddhadeb-ss`.
