# Changelog

All notable changes to Studium are recorded here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and version numbers follow [Semantic Versioning](https://semver.org/spec/v2.0.0.html). The release process is described in [docs/versioning.md](docs/versioning.md).

## [Unreleased]

## [0.4.0] - 2026-12-04

### Added

- A `default` skin: pure black and white, no warm or cool cast. Surfaces, text, accent, and the semantic colours all sit on a grey ramp, so the interface separates layers by lightness alone. It is listed first in the settings panel.
- `paper` becomes the flagship palette, listed second and pinned as `DEFAULT_PALETTE`, so a first visit and the general reset both land on it. `docs/appearance.md` records the order and the reason `default` is not the boot choice.

### Changed

- The drop shadow on the light face derives from the palette's own ink instead of a fixed warm brown, so a neutral skin no longer casts a tinted shadow.

### Removed

- The `stone` skin. `default` covers the neutral slot with a stricter reading of black and white, and keeping two near-neutral greys in a seven-slot row made the choice harder than it needed to be.

### Fixed

- `scripts/palette_check.cjs` reports the palette order and the boot palette, and `tests/test_palette.py` asserts that `default` leads, `paper` follows, and `paper` is the boot default.

## [0.3.0] - 2026-12-04

### Added

- The settings panel is split into three tabs. General holds display and input habits, model holds the key and pricing, and about reports the version, the course pack, the data location, and the licences. Each tab carries only the fields it owns, so the save button no longer sits under unrelated switches.
- General preferences beyond appearance: reading size, tool trace display, send key, and motion. They live in `web/prefs.js`, persist in `localStorage`, and are applied from a script in `head`, so a reload draws the chosen size and trace shape in the first frame.
- The tool trace has three modes. Expanded keeps every call visible, folded keeps a one-line summary that expands on click, and hidden records the calls without showing the panel.
- The send key can be either Enter or Ctrl+Enter, with the IME composition guard in both.
- A `stone` palette: neutral grey, no warm or cool cast, in both faces.

### Changed

- The about tab reports the course title, module and concept counts, the database that holds sessions and the key, and the MIT and CC BY-NC-SA split.
- `docs/settings.md` records the tab split, the preference model, and the four places to touch when adding a general option.

### Removed

- The `jetbrains` palette. A public release should not name a colour scheme after a third-party product, so the neutral slot is now `stone`.

## [0.2.0] - 2026-12-04

### Added

- Seven calm palettes — `warm-ink`, `fog-pine`, `clay`, `celadon`, `paper`, `sky`, `jetbrains` — each carrying a light and a dark face. The settings panel gains an appearance switch with system, light, and dark, plus a swatch for every palette showing its four key colours.
- Palette derivation layer in `web/palette.js`. Each skin declares fourteen base colours; the layer expands them into thirty-two tokens for surfaces, borders, hover, status, buttons, and overlays. Both faces share one derivation, so a new skin means one base block.
- The `paper` skin overlays a fibre and grain texture generated from SVG turbulence, blended with multiply on the light face and screen on the dark face.
- Appearance and palette choices persist in `localStorage` and apply from a script in `head`, so a reload paints the chosen colours before the first frame.
- Contrast validation runs in the test suite through `scripts/palette_check.cjs`. Each palette declares its own band, and the check rejects text, secondary, tertiary, code, accent, and link values outside it.

### Changed

- Every colour in `style.css` now reads a token. Links, blockquotes, scrollbars, the tool trace panel, the composer focus ring, the modal overlay, and the message bubbles no longer fall back to fixed values.
- Primary buttons use the palette's ink fill instead of a fixed blue, and the send button, save button, tabs, and mastery dots all follow the active skin.

## [0.1.0] - 2026-12-04

First public release. The two packages in this repository share one release line.

### Added

- Course pack format: `course.yaml`, `curriculum.yaml`, concept files with frontmatter, problem files with grading metadata, lecture sources, glossary, and review records.
- Linear algebra course pack adapted from MIT 18.06SC: three modules, 32 concepts, 192 problems (101 compute, 59 judge, 32 proof), status `ready`.
- FastAPI host with 14 teaching tools covering course outline, concept text, prerequisite chains, source location, problem selection, grading, expression verification, mastery, notes, and attempt history.
- Replaceable agent core speaking JSON Lines over stdio, with streaming text, reasoning, tool calls, and step events forwarded to the browser as SSE.
- MySQL 8.4 data layer with entity-generated schema, checksum-based structural sync, and repositories for sessions, messages, mastery, attempts, notes, model calls, and settings.
- Symbolic grading with SymPy behind an AST whitelist, plus rubric-based proof grading.
- Mastery states `untouched`, `heard`, `solve`, `prove`, `transfer`, with upgrades verified by the host against stored attempts.
- Single-page frontend with a resizable three-pane layout, KaTeX and markdown-it rendering, session history, per-turn progress indicator, tool run list, and a cost dashboard.
- `course-pack-builder` with `intake`, `index`, `extract`, `scaffold`, `review`, `publish`, `validate`, and `report` commands, plus a reusable skill.
- Strict course validation covering problem counts, objective item coverage, grading self-consistency, review records, and source completeness.
- Local model proxy recording tokens, unit price, cost, and latency per call, with the key stored in the database.
- Application icon, version reported by `/health` and shown in the settings panel, and `--version` on the `course-pack` command.
- Licensing split: source code under MIT in `LICENSE`, the linear algebra pack under CC BY-NC-SA 4.0 in `agent/courses/linalg/LICENSE` with attribution in `ATTRIBUTION.md`, and third-party notices in `NOTICE`. The reasoning is written up in `docs/licensing.md`.
- Vendored license texts for KaTeX 0.16.11 and markdown-it 14.1.0.

### Changed

- Enter sends a message; Shift+Enter and Ctrl+Enter insert a newline. Enter during IME composition only confirms the candidate.
- Streaming assistant text stays as plain text until the turn ends, so formula delimiters are never split across chunks.
- An assistant turn renders as one message card. Text, steps, and tool calls of the same turn are grouped, and the card carries a tool run panel that names every call with its argument hint and status. Session history groups the stored rows the same way, so a reloaded session looks identical to the live turn.
- The lesson pauses after a concept is taught. The teacher names the two spots most likely to trip a student, asks whether either needs to be taken apart again, and waits for the reply. Problems come only after the student answers.
- Session rows in the sidebar report turns instead of stored rows, so the count matches the number of cards in the chat.
- Both READMEs document a MySQL 8.4 instance you provide instead of describing a local install that ships with the working copy, and every setup command is relative to the repository root.
