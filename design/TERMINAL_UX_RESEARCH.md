# Terminal UX & Animation Research (Anomaly ecosystem + terminal graphics)

Research snapshot (Dec 2026) from anomalyco repos (opentui, rune, baku, anomaly-rune-ui)
and wider terminal UI/graphics projects. Full raw report: /tmp/opencode/research/anomaly-terminal-graphics.md (local session only).

## Key findings
- Blood 0.0.19 ships `pkg/terminal`, `pkg/tui`, `pkg/fuzzy`, `pkg/md`, `pkg/ansi` in its package store. RadSim Blood keeps zero new runtime dependencies by implementing the selected capabilities natively in Blood.
- OpenTUI (`anomalyco/opentui`) concepts worth porting: inline TUI mode over native scrollback, capability detection/probes, OSC 52 clipboard matrix, OSC 8 link autodetection, test renderer snapshots, Kitty/Sixel/iTerm2 image protocol selection, keymap/shortcue overlays.
- Rune (`anomalyco/rune`): headless PNG snapshots (`--snap`), spring motion, OKLab colour interpolation, reduced-motion policies, layer effects.
- Baku (`anomalyco/baku`): headless Blender 5.3 with Psychoscript, blood fluid presets, render QA and contact sheets — used here to render the 3D Sanguine Blood Wraith reference in `design/baku-blood-wraith.png`.
- Picked terminal protocols for RadSim Blood (implemented in `blood/app/terminal_ux.blood`):
  - OSC 0/2 window/tab title with turn state and active provider/model.
  - OSC 9;4 progress (`3` indeterminate, `1;N` percent, `2;N` error, `0` clear).
  - OSC 777 desktop notifications on completion/failure for turns >= 2.5s (opt-out `RADSIM_NOTIFY=off`).
  - DECSCUSR cursor shapes (steady bar at prompt `CSI 6 q`, steady block while thinking `CSI 2 q`, restore `CSI 0 q`).
  - OSC 8 clickable hyperlinks.
  - OSC 52 clipboard for `/copy` (works over SSH/tmux; host `wl-copy`/`xclip`/`pbcopy` fallback).
- Terminal compatibility highlights: Ghostty and Kitty support Kitty graphics + OSC 9;4 + OSC 52; WezTerm supports Kitty/Sixel/iTerm2 + OSC 9;4; iTerm2 supports OSC 9;4 (3.6.6+) and 777 notifications; generic terminals silently ignore unknown OSC.
- Higher-effort future items: raw-mode line editor with history/completion on `pkg/terminal`, streaming Markdown via `pkg/md`, full-screen/inline `pkg/tui` shell, syntax-highlighted diffs with undercurl, Sixel/iTerm2 image fallbacks, transactional file-edit undo journal.

## Implemented in this change
- `blood/app/terminal_ux.blood` — OSC/DEC chrome + clipboard + notifications + hyperlink helpers.
- `blood/app/font.blood` + `design/fonts/` — the **Sanguine** custom RadSim agent typeface (Sanguine.ttf/.woff2/.bdf/.psf + native Blood renderer) for agent identity distinct from user chat; design renders in `design/renders/`.
- Native fuzzy subsequence search for live OpenRouter models.
- Wired chrome into turn start/tool progress/finish/exit and `/copy`.
