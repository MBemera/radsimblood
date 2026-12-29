# radsim-blood

Native Blood (`0.0.19`) rewrite of Matthew Bright's **RadSim** terminal coding agent.

This repository is Blood-native: application sources live under `blood/`, shared vendored Blood libraries under `blood/lib/`, and the embedded memory engine under `vendor/blood-brain-barrier/` (sharing the common HTTP/regex/TLS libraries at build time). Legacy Python implementation, tests, docs and assets were removed to keep the repo lean; the comparison numbers below are historical measurements against RadSim 1.8.0 taken before that cleanup.

## Quick Start

### Prerequisites
- Blood `0.0.19` at `/home/box/.blood/bin/blood` and LLD linker wrapper `/home/box/.blood/bin/blood-cc-lld`
- Optional: `/usr/bin/ffmpeg` for MP4 encoding in `--export-scene`

### Build & Test

```sh
export PATH=/home/box/.blood/bin:$PATH
export BLOOD_CC=/home/box/.blood/bin/blood-cc-lld

# Build optimized, stripped release binary -> blood/bin/radsim-blood
# Also builds the vendored Blood Brain Barrier memory binary -> blood/bin/bbb
./build.sh

# Run Blood unit tests, typecheck, and lint
# app/radsim_tests.blood covers the reasoning toggle, skill learning, and RunPod wiring
cd blood
blood test app/radsim_tests.blood
blood check app/
blood lint app/
```

### Run

```sh
# Interactive REPL (OpenRouter default, reads OPENROUTER_API_KEY / RADSIM_API_KEY / ~/.radsim/.env)
./blood/bin/radsim-blood

# Non-interactive single-shot mode
./blood/bin/radsim-blood --print --yes "Explain the layout of this repo"

# Select provider and model
./blood/bin/radsim-blood --provider claude --model claude-sonnet-4-6 "Fix the failing test"
./blood/bin/radsim-blood --provider openai --model gpt-5.4 --print "Summarize git status"
./blood/bin/radsim-blood --list-models glm

# Local OpenAI-compatible server / vLLM / mock server
RADSIM_BASE_URL=http://127.0.0.1:18923/v1 ./blood/bin/radsim-blood --print --yes "Inspect RADSIM_SYSTEM_PROMPT.txt"

# Graphics & procedural scene export
./blood/bin/radsim-blood --preview-banner
./blood/bin/radsim-blood --render-logo /tmp/radsim-logo.png
./blood/bin/radsim-blood --render-logo /tmp/radsim-logo.svg
./blood/bin/radsim-blood --export-scene /tmp/radsim-scene
```

## Measured Comparison: Python RadSim vs radsim-blood

All numbers below were measured on this Linux x86-64 box on 23 December 2026 (Melbourne time).
The historical Python baseline is the original RadSim 1.8.0 installed from its wheel into a fresh virtualenv
(`/workspace/radsim-core-venv`, core dependencies only). Timings are medians; startup uses 15 runs
and the end-to-end run uses 10 runs. Peak memory is the median of `ru_maxrss` from `os.wait4`.

| Metric | Python RadSim 1.8.0 | radsim-blood (Blood 0.0.19) |
|---|---|---|
| Installed size | 70,254,826 bytes site-packages (core deps), plus a system Python 3.13 (25,554,826 bytes stdlib + 6,832,784 bytes interpreter); wheel alone 665,757 bytes | 2,501,088 bytes single binary, linked only against libc |
| `--version` wall time | 125.8 ms | 0.8 ms |
| `--help` wall time | 122.8 ms | 0.8 ms |
| Peak RSS, `--version` | 30,216 KB | 12,520 KB |
| End-to-end mock run (local OpenAI-compatible server, 7 tool calls, `--print --yes`) | 1,700.3 ms | 5.9 ms |
| Same, `--no-stream` | 1,676.7 ms | 5.7 ms |
| Peak RSS, end-to-end mock run | 111,440 KB | 12,520 KB |
| Test suite | `pytest`: 3,219 passed, 120 skipped | `blood test`: 44 passed, 0 failed |

The end-to-end mock replies instantly over loopback HTTP, so it measures the agent's own overhead
(startup, request building, tool execution, rendering), not model latency. The Python run used the
`runpod` provider with `RUNPOD_BASE_URL` pointing at the mock, because that is the original's
supported way to target a local OpenAI-compatible endpoint. The Blood run used `RADSIM_BASE_URL`.

Build: `./build.sh` = `blood build --release --opt z --lto thin` followed by `strip -s`.
`blood check` passes. `blood lint app/` exits 1 with non-fatal warnings only (see caveats).

## Feature Parity

### Ported (working in `radsim-blood`)
- **CLI flags:** positional `[prompt]`, `--version`/`-v`, `--help`/`-h`, `--provider`/`-p`, `--model`/`-m`, `--api-key`/`-k`, `--print`, `--yes`/`-y`, `--safe`/`--confirm`, `--direct`/`--yolo`, `--no-stream`, `--reasoning`/`--no-reasoning` (alias `--show-reasoning`), `--list-models [SEARCH]`, `--continue`/`-c`, `--session <ID|PATH>`, `--quiet`/`-q`, `--banner`, `--preview-banner`, `--context-file`, `--no-context-files`/`-nc`, `--verbose`/`-V`, plus `--render-logo <PATH>` and `--export-scene <DIR>`.
- **Providers & Auth:** OpenAI-compatible `/chat/completions` for **OpenRouter** (default `https://openrouter.ai/api/v1`), **OpenAI** (`https://api.openai.com/v1`), and **RunPod/vLLM** (`RUNPOD_BASE_URL` / `RADSIM_BASE_URL`); **Anthropic Messages API** (`/v1/messages`) for `claude`. Key lookup follows `--api-key` -> `RADSIM_API_KEY` -> provider env var (`OPENROUTER_API_KEY`, `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `RUNPOD_API_KEY`) -> `~/.radsim/.env`.
- **Boot Bleed (`blood/app/bleed.blood`, `blood/assets/bleed/`, `design/boot-bleed/`):** With `/animations full`, starting `radsim` (or `/banner`) runs glossy 3D blood down over whatever is on the terminal; once the screen is covered the old text moves to the scrollback, and the blood drains away to reveal the RadSim banner. The Wraith then taps the R and leans against it. Playback takes about 3.25 seconds. Any key skips to the final banner. The tap uses 27 transparent frames from `blood/assets/wraith/`, regenerated with `python3 design/wraith.py` and `rsvg-convert`. Missing tap frames leave the original bleed and banner available. A synthesised wet blood sound plays along (`/settings boot_sound off` mutes it). The 73 frames are rendered in Baku and drawn with the Kitty graphics protocol, so it needs Ghostty, Kitty or WezTerm running locally (not tmux or SSH), at least 70x14 cells, and the source checkout; otherwise the in-place banner animation plays. `/animations subtle` always uses the in-place animation and `off` prints the banner.
- **Sanguine — Custom RadSim Agent Font (`blood/app/font.blood`, `design/fonts/`):** A from-scratch 5×8 faceted display typeface called **Sanguine** (font family `Sanguine`, `Sanguine Regular`) with 95 printable ASCII glyphs, packaged as `Sanguine.ttf`, `Sanguine.woff2`, `Sanguine.bdf`, and `Sanguine.psf` with a reproducible `design/fonts/build_font.py` generator, specimen, and `design/fonts/render_designs.py` render pipeline. The native pure-Blood renderer draws Sanguine directly in the terminal (Unicode braille 2-row text, solid block badges) for the boot loader and banner; there is no per-turn header. On TTY sessions the assistant's chat text itself is rendered in Sanguine: agent output is mapped to Private Use Area aliases (`U+E3E4..`) baked into `Sanguine.ttf` so Ghostty/Kitty/WezTerm fall back to Sanguine for the agent's prose while your typed ASCII prompt stays in the terminal's normal JetBrains Mono font; `/copy` still returns the raw ASCII reply. Terminals load fonts at startup, so RadSim only does this when the hosting terminal started after the font was installed; otherwise replies stay plain and `/font` says why (`RADSIM_AGENT_FONT=force` skips the check, e.g. in tmux or over SSH). Mouse-selecting a Sanguine reply copies the aliased code points, so use `/copy`. Four Sanguine agent text styles are built in and selectable with `/font agent 1-4` (1 Classic, 2 Bold, 3 Italic, 4 Bold Italic; style 5/shadow is intentionally not offered) or `/font agent off` for plain mono; default is Classic. The assistant reply renders in bold crimson (`#ff3355`) while tool lines, reasoning, and user input keep their own styles. Duplicate reasoning fields (`reasoning`, `reasoning_content`, `reasoning_details`) are de-duplicated so traces print once. The font is installed/refreshed automatically by the setup wizard (`--setup`) and via `/font install`; install manually with `cp design/fonts/Sanguine.ttf ~/.local/share/fonts/ && fc-cache -f`. Sanguine is also published as its own public Blood package at https://github.com/MBemera/sanguine (Blood-native font generator, renderer, CLI, and README examples). Design renders live in `design/renders/` (`sanguine-specimen.png`, `sanguine-agent-terminal.png`, `sanguine-hero.png`, `sanguine-lockup.png`, `sanguine-agent-font-options.png`). Piped/`--print` output remains plain and machine-friendly.
- **Terminal Chrome & UX (`blood/app/terminal_ux.blood`):** Native OSC/DEC sequences with zero external deps: OSC 0/2 window title (idle/thinking/tools), OSC 9;4 taskbar/tab progress (indeterminate during turns, percentage during tool batches, error state, clear on finish), OSC 777 completion notifications for turns over 2.5s, DECSCUSR cursor shapes (bar at prompt, block while thinking, restore on exit), OSC 8 hyperlinks (OpenRouter model browser), OSC 52 clipboard for `/copy` with `wl-copy`/`xclip`/`pbcopy` fallback, and `RADSIM_UX=off`, `RADSIM_NOTIFY=off`, `RADSIM_CLIPBOARD=host|off` overrides. OpenRouter live model search uses native fuzzy subsequence scoring.
- **Agent Loop & Live Streaming:** Multi-turn tool-calling loop with true incremental SSE over Blood's `http.Client.Reactor`: reasoning deltas render dimmed live and answer text streams as it arrives in interactive mode, with buffered fallback for `--no-stream` and `--print`. Supports OpenAI-compatible (OpenRouter/OpenAI/RunPod) and Anthropic formats, plus system prompt (`RADSIM_BASE_SYSTEM_PROMPT`) and provenance-wrapped context loading (`AGENTS.md`, `CLAUDE.md`, `RADSIM.md`, `~/.agents/AGENTS.md`, `--context-file`).
- **OpenRouter cards** — Use `/model add https://openrouter.ai/author/model`, `/model add author/model:free`, or paste a one-line JSON card with an `id` after `/model add`. Run `/login openrouter` first if needed. The command switches the current chat and saves the exact ID without a catalog lookup. The first prompt checks availability. A pasted link never determines the API endpoint.
- **Model Selection & Live OpenRouter Catalog (`blood/app/openrouter.blood`):** `--model`, `/model [ID|search]` (interactive picker or direct ID), `/models [search|refresh|sync|update]`, `/provider` (switch provider + pick model), and `--list-models [Q]`. For OpenRouter, RadSim queries the live `https://openrouter.ai/api/v1/models` catalog itself, filters/searches it, and caches it at `~/.radsim/openrouter_models.json` (override with `RADSIM_OPENROUTER_MODELS_FILE`) with the static catalog as fallback. Selected provider/model persist to both `~/.radsim/settings.json` (`last_provider` / `last_model`) and `~/.radsim/.env` (`RADSIM_PROVIDER` / `RADSIM_MODEL`, preserving API keys, mode 0600), and saved selections take precedence over stale `.env` values on the next start. Explicit CLI flags or real process environment variables (`RADSIM_PROVIDER` / `RADSIM_MODEL`) still override saved values.
- **Steps display** — The status line shows the active model, context usage and generation speed when space allows. Select the trace label or press Alt+R to switch between an open trace and a timed folded row. Tool branches mark completion and failure. Use `/usage` for detailed token counts. OpenRouter context limits come from the cached catalog after `/models refresh` and model selection. Older entries use 128k until refreshed.
- **Terminal verification** — After `./build.sh`, run `python3 design/test-steps.py` on Linux with Python 3.11 or newer for two local streaming tests. Run `design/trace-motion/preview` to compare five scripted motions in Blood.
- **Reasoning Trace Toggle:** Live display of model reasoning is controllable via `--reasoning`/`--no-reasoning` (and the `--show-reasoning` alias), `RADSIM_REASONING=on|off`, the persistent `show_reasoning` setting in `~/.radsim/settings.json`, and interactive `/reasoning [on|off|toggle]`. Reasoning details are still captured and preserved in history/messages for API continuity; only live rendering is toggled.
- **Learned Procedures / Skill Learning (`blood/app/learning.blood`):** Successful tool-using turns are auto-learned into reusable procedures stored in `~/.radsim/learning/skills.json` (override directory with `RADSIM_LEARNING_DIR`). Matching skills are injected into the agent context each turn and can be recalled on demand via the `skill` tool (`learn`, `recall`/`find`/`apply`, `list`, `forget`, `stats`), making repeat and similar tasks faster. Interactive `/skills [list|stats|forget Q]` inspects and manages the library.
- **RunPod / Self-Hosted Local GPU Wiring (`blood/app/runpod.blood`):** The `runpod` tool and `/runpod` command (`status`, `list`, `models`, `deploy`, `connect`, `use`, `stop`, `terminate`) manage a billable RunPod GPU pod running `vllm/vllm-openai:latest` via `runpodctl`, exposing an OpenAI-compatible endpoint at `https://<pod-id>-8000.proxy.runpod.net/v1`. `deploy`/`connect` verify `/v1/models` and self-wire RadSim (provider `runpod`, base URL, model, and pod id persisted in `~/.radsim/settings.json` as `runpod_base_url`, `runpod_model`, `runpod_pod_id`, `last_provider`, `last_model`), switching the live agent session via tool-result `switch` fields. API key resolution falls back to `~/.runpod/config.toml` (`apikey`) when `RUNPOD_API_KEY`/`RADSIM_API_KEY` are not set. runpodctl calls receive the resolved platform key through a `RUNPOD_API_KEY` environment wrapper (keys stored only in `~/.radsim/.env` now work for deploy/list/stop/terminate), self-wiring also syncs provider/model into `~/.radsim/.env` and `settings.json`, and self-hosted RunPod proxy / localhost vLLM inference endpoints never receive the RunPod platform key (set optional `RUNPOD_VLLM_API_KEY` or `--api-key` if your vLLM server uses `--api-key`). Verified end-to-end against a local OpenAI-compatible mock: `/runpod use <url> <model>` persisted the endpoint and the next session sent inference requests with no bearer token.
- **HTTP Resilience:** Chat requests use a 10s connect, 120s headers, 120s idle and no total-cap timeout so long-running/reasoning streams are not cut off, and transient failures (connection resets, connect/header/total timeouts, `429`, `5xx`) are retried up to 4 attempts with capped exponential backoff and jitter.
- **Core Tools (22):** `read_file`, `read_many_files`, `write_file`, `replace_in_file`, `multi_edit`, `list_directory`, `create_directory`, `glob_files`, `grep_search` (real regular expressions via vendored pure-Blood `pkg/regex`, plus `file_pattern` glob filtering, `ignore_case`, `context_lines`, and `output_mode`), `search_files`, `run_shell_command`, `git_status`, `git_diff`, `git_log`, `todo_read`, `todo_write`, `submit_completion`, `memory` (Blood Brain Barrier persistent temporal memory), `blood_self` (Blood self-hosting status/check/test/build), `skill` (learned procedure management), `runpod` (RunPod GPU pod deployment and endpoint wiring), and `custom_command` (create/list/show/delete/run user or agent custom slash commands persisted in `~/.radsim/commands.json` or `RADSIM_COMMANDS_FILE`, with prompt templates supporting `{{args}}` and `$ARGUMENTS`).
- **Self-Hosting & Blood Language Awareness:** The system prompt identifies RadSim Blood as a Blood 0.0.19 program, surfaces its source checkout path, and explicitly authorizes autonomous self-evolution in Blood. `blood_self` runs `blood check app/`, `blood test app/radsim_tests.blood`, and `./build.sh` from any cwd; the build script rebuilds atomically so a running agent can rebuild itself and pick up the new binary on restart. `blood guide`, `blood guide std`, and `blood guide list` are available for exact Blood syntax/stdlib lookup.
- **Blood Brain Barrier Memory Integration:** The `MBemera/blood-brain-barrier` repository is vendored under `vendor/blood-brain-barrier` (upstream commit `e2c6aa4`) and built into `blood/bin/bbb`. The `memory` tool exposes `remember`, `observe`, `recall`, `history`, `forget`, `consolidate`, and `stats` with local persistence under `~/.radsim/blood-brain-barrier` (override with `BBB_DATA` or `RADSIM_BBB_BIN`). RadSim automatically recalls relevant BBB memories at the start of every user turn and immediately before executing tool calls, injecting bounded, lower-authority memory context into the model request. Set `RADSIM_AUTO_MEMORY=off` to disable automatic recall. Failed lookups emit a warning without blocking the turn. The system prompt also teaches targeted recalls and remembering durable non-secret facts, preferences, and self-improvement lessons.
- **Tool/Search Performance:** Directory walks canonicalize the search root once and check secret names without per-file `Fs.resolve` calls, glob matching uses non-backtracking dynamic programming, `grep_search` stops content-mode scanning after its 200-line cap, tool schemas are built once per session, and `--print` mode skips diff preview generation it would never display.
- **Safety Guardrails:** Catastrophic shell command blocking (`rm -rf /`, `rm -rf /*`, `mkfs.*`, `dd of=/dev/*`, fork bomb, `chmod -R 777 /`, `> /dev/sda`, `shutdown`/`reboot`); canonical-path secret-read protection on `read_file` and `read_many_files` (`.env`, `.env.*`, `*.env`, `id_rsa*`, `id_dsa*`, `id_ecdsa*`, `id_ed25519*`, `*.pem`, `*.key`, `*.pfx`, `*.p12`, `*.keystore`, `*.jks`, `.npmrc`, `.pypirc`, `.netrc`, `.git-credentials`, `credentials`, `credentials.json`, `secrets.json`, `service-account*.json`, and files under `.ssh`/`.aws`/`.gnupg`/`.kube`/`.docker`/`.gcloud`) requiring explicit non-bypassable terminal confirmation even with `--yes` and refusing in `--print` / non-TTY mode; secret-file skipping in `glob_files`, `grep_search`, and `search_files`; unconditional canonical-path write/edit/mkdir protection anywhere under `~/.radsim`; `--safe` secret-pattern blocking and interactive `[y/N]` confirmation prompts.
- **Interactive REPL, Core Slash Commands & Custom Commands:** JSON session persistence in `~/.radsim/sessions/` for `--continue`, `--session`, and `/resume [id|latest]`. Core slash commands: `/help [/h /?] [topic]`, `/commands` (`/cmds`), `/exit` (`/quit` `/q`), `/clear` (`/c` `/new` `/fresh`, also resets turn stats and todos), `/save`, `/resume`, `/export [path]` (markdown transcript), `/copy` (`/cp`), `/undo` (status stub), `/kill` (`/stop` `/abort`), `/model` (`/models`), `/provider` (`/switch` `/swap`), `/login [provider]`, `/logout [provider]`, `/free` (OpenRouter DeepSeek V4.1 Flash), `/ratelimit [N]` (`/rl` `/limit`, 5..500, persisted), `/reasoning`, `/thinking [low|medium|high]`, `/teach` (`/t`, persisted teach-mode prompt injection), `/direct`, `/safe`, `/auto [on|off]`, `/modes`, `/settings` (`/set`, persists and applies live), `/theme` (`/palette`), `/font` (`/glyphs`), `/animations` (`/anim`), `/banner`, `/setup` (`/onboarding`), `/show` (last written file), `/tools`, `/cost` (`/usage`), `/tasks`, `/memory` (`/mem`), `/skills`, `/runpod`, `/self` (`/selfmod`), `/evolve`, `/stats`, `/reset skills`, `/good` (`/+`), `/improve` (`/-`), `/cmd`, and `/plan` (`/p`, read-only planning prompt). Custom slash commands persist in `~/.radsim/commands.json` (override `RADSIM_COMMANDS_FILE`) and can be created by the agent with the `custom_command` tool or by the user with `/cmd create <name> <prompt>` / `/cmd create <name> | <description> | <prompt>`, then invoked as `/<name> args...` with `{{args}}`/`$ARGUMENTS` expansion; learned skills and custom commands persist across sessions. Not-yet-ported Python workflow commands (`/subagent`, `/background`, `/job`, `/cron`, `/mcp`, `/telegram`, `/live`, `/awake`, `/sandbox`, `/panning`, `/complexity`, `/stress`, `/archaeology`, `/dead`, `/hook`, `/trust`) print graceful stub messages instead of failing.

### Partial
- **Session Format:** Saves and loads clean JSON (`id`, `provider`, `model`, `cwd`, `messages`) in `~/.radsim/sessions/`, compatible in structure with RadSim sessions but without full metadata/branching fields.

### Not Ported
- Browser automation (`browser_open`/`click`/`type`/`screenshot`), Telegram integration, MCP client, ChatGPT Codex OAuth subscription flow, interactive onboarding wizard, sub-agent spawning, `repo_map` tree-sitter indexing, `apply_patch`, `web_fetch`/`http_request` tools, Omarchy desktop launcher, macOS seatbelt sandbox, and custom hot-loaded Python tools. Newly added native equivalents: custom slash commands (`/cmd`, `custom_command` tool) and core REPL/session commands above (stubbed where a Python workflow is not ported yet).

## Graphical Features (Blood Native)

Built using vendored pure-Blood packages (`motion`, `timeline`, `image`, `diff`) with zero external image libraries. The look is a **Sanguine Blood** redesign: arterial crimson, ember accents, plasma highlights, and a hooded blood-drop wraith mascot with a graphical blood-bleed loader.

1. **Procedural Sanguine Blood Wraith (`blood/app/graphics.blood`):**
   - Pure-Blood RGBA8 rasterizer for a pointed blood-drop hooded wraith with obsidian visor, glowing arterial red eyes, bleeding eye-trail streaks, fangs, a glowing blood-drop chest sigil, hem drips, clotted-to-arterial faceting, and a diagonal plasma sheen sweep. Palette: `#e11d48` primary, `#ff5a3c` ember accent, `#782036` clotted muted, `#fff1f2` plasma white.
   - Encoded on the fly with `image.png_encode` and displayed via the **Kitty Graphics Protocol** (`\x1b_Ga=T,f=100,...`) on Ghostty, Kitty, and WezTerm using the regenerated embedded blood wrapper PNG.
   - Automatic **24-bit TrueColor half-block (`▀`/`▄`/`█`)** fallback paired with the 6-row beveled `RADSIM` wordmark, a crimson `◉` hairline divider, and an animated graphical-bleed drip row beneath it.
   - Crisp vector SVG (`--render-logo x.svg`) with blood-drop gradients, glowing eyes, bleed trails, fangs, sigil, and drip paths.
2. **Sanguine Boot Loader (default interactive startup):**
   - Running `radsim` / `radsim-blood` on a truecolor TTY now plays the redesigned blood loader by default: radial crimson ignition, blood-streaked shutter reveal of the RADSIM wordmark, plasma sheen sweep, and blood drips growing beneath the hairline. `--banner` or `/banner` replays it; piped/non-TTY output still degrades to the plain settled banner instantly; `--quiet` uses the compact `◉ RADSIM` header.
   - Uses `timeline.frame_to_ns(f, timeline.Fps(30u32))` for drift-free frame timestamps and `motion.sample(motion.POP.enter, ...)` + `motion.ease_at(motion.Ease.glide(), ...)` for reveal, eye pulse, and sheen sweep, wrapped in DEC 2026 Synchronized Output (`\x1b[?2026h ... \x1b[?2026l`).
   - Blood-pump spinner cycle, crimson-to-ember gradient progress bars, crimson sparklines, blood-themed task panel and prompt (`❯ radsim>`), and ember generation-speed readout.
3. **Design Pipeline Artifacts (`design/`):**
   - `baku-blood-wraith.png` + `baku-blood-wraith-scene.js`: the 3D blood-drop wraith rendered in headless Blender 5.3 via **Anomaly Baku** (Psychoscript scene, EEVEE).
   - `rune-loader-preview.png` + `rune-loader-preview.rs`: loader/mascot layout mockup rendered headlessly with **Anomaly Rune**.
   - `opentui-loader-frame.txt` + `opentui-loader-prototype.mjs`: **OpenTUI** terminal loader prototype (test-renderer snapshot).
   - `blood-logo.png`: the embedded 256×256 Blood Wraith emblem.
4. **Graphical Terminal Status & Diffs:**
   - Colored unified diffs on file edits (`write_file`, `replace_in_file`, `multi_edit`) via `pkg/diff` (`diff.format_unified`).
   - TrueColor gradient progress bars, Unicode sparklines (`▁▂▃▄▅▆▇█`), token-usage meters (`/usage`, `/cost`), motion-eased blood-pump spinners, and a box-drawn live task panel (`/tasks` and on `todo_write`).
5. **Logo & Deterministic Scene Export (`--render-logo`, `--export-scene`):**
   - `--render-logo <path.png|path.svg>` renders a 256×256 RGBA8 PNG or 512×512 vector SVG of the Blood Wraith.
   - `--export-scene <dir>` renders 30 deterministic 256×256 PNG frames (`frames/frame_0000.png`..`frame_0029.png`), `emblem.svg`, a deterministic `scene_plan.json` (sanguine wraith zone, blood-bleed reveal and plasma sweep beats, per-frame camera `pos`/`target`/`focal_mm`/`fstop`/`vol_density`/`specular_phase`/`eye_glow` ready for downstream Blender/Baku/Bloodshot rendering), and encodes `radsim_emblem.mp4` when `/usr/bin/ffmpeg` is installed.

## Performance Optimisations (Blood Native)

Measured on this machine with interleaved runs; see `design/bench.py` + `design/bench-mock-server.py` for the reproducible harness.

- **Release build:** `build.sh` now compiles with `--opt 3 --lto full` (was `--opt z --lto thin`) and strips the binary.
- **Pre-rendered tool schemas (`blood/app/tool_schemas.blood`):** the ~17 KB OpenAI/Anthropic tool JSON is embedded as static strings instead of rebuilding 22 schema entries and joining them on every session start.
- **Single-pass startup config (`config.blood`):** `~/.radsim/.env` and `settings.json` are read once for the whole `resolve_config()` path (previously 4-5 dotenv reads and multiple settings reads); provider/model/key/base-url/reasoning/auto/teach/max-turns all derive from that snapshot.
- **Session-cached BBB recall (`agent.blood`, `memory_auto.blood`):** `bbb` is only spawned when the BBB store has data, and the per-turn recall is cached/reused before tool batches (invalidated after `memory` writes). This cuts a 7-tool-turn run from 8+ bbb spawns to 1 and avoids spawning entirely when no memory store exists; repeated identical queries are free.
- **SSE parser fast path (`api.blood`):** byte-index line scanning avoids two temporary string allocations per SSE event, plain content chunks take a zero-JSON fast path, and text accumulates in a `Bytes` buffer instead of repeated string pushes.
- **Literal grep fast path (`tools.blood`):** literal patterns skip regex compilation and whole-file `lines()` allocation, scanning offsets directly and materializing only matching lines (context mode still uses line arrays).
- **Allocation-free secret-path checks (`safety.blood`):** directory walks check credential directories and secret basenames with zero-allocation case-insensitive byte scans instead of splitting/normalizing paths and lowercasing every file.
- **In-process OpenRouter live catalog (`openrouter.blood`):** `--list-models` / `/models refresh` fetch `/models` through Blood's `http.Client` instead of spawning curl (~3x faster live catalog).
- **Fuzzy model search (`openrouter.blood`):** ordered subsequence matching with substring/prefix bonuses replaces plain substring filtering, so queries like `glm53f` find `z-ai/glm-5.3-flash`.

Measured before vs after on this machine (medians over 25 runs, local mock OpenAI server, temp HOME):

| Case | Before | After | Speedup |
|---|---:|---:|---:|
| E2E `--print --yes` 3 tool turns (stream) | 9.35 ms | 4.76 ms | 1.96x |
| E2E same, `--no-stream` | 9.28 ms | 4.48 ms | 2.07x |
| Piped REPL `/settings` + `/exit` | 1.18 ms | 1.04 ms | 1.13x |
| Live OpenRouter `/models` fetch (200-model mock) | 8.2 ms | 2.6 ms | 3.1x |
| `grep_search` literal content over repo | 5.6 ms | 4.5 ms | 1.24x |
| Large SSE body (1000 chunks) | ~8.9 ms | ~7.7 ms | ~15% |
| E2E with populated BBB store | 10.1 ms | ~6.3 ms | ~1.6x |

Blood profile on the 3-tool E2E run dropped from 21.6M instructions / 4.8K allocations to 4.7M instructions / 3.3K allocations (~4.6x fewer instructions), and further schema/safety fixes reduced allocations again.

## Project Layout

```text
build.sh                        # Release build -> blood/bin/radsim-blood + blood/bin/bbb (atomic replace)
README-BLOOD.md                 # This document
design/                         # Blood redesign artifacts (Baku/Blender render, Rune mockup, OpenTUI prototype, logo, fonts, Sanguine renders, bench harness)
blood/
  workspace.blood               # Blood workspace manifest
  app/
    package.blood               # radsim_blood package manifest & capability grants
    main.blood                  # CLI entrypoint & dispatch
    config.blood                # CLI parser, provider config, .env loader, model catalog
    prompts.blood               # System prompt: Blood awareness, self-evolution, memory protocol
    safety.blood                # Catastrophic command & path safety guardrails
    tools.blood                 # 22 core tools + OpenAI/Anthropic JSON schemas + colored diffs
    custom_commands.blood       # User/agent custom slash commands (~/.radsim/commands.json, /cmd, custom_command tool)
    learning.blood              # Learned procedures / skill library (~/.radsim/learning/skills.json)
    runpod.blood                # RunPod GPU pod deploy/connect + local endpoint wiring
    openrouter.blood            # Live OpenRouter /models check, cache, search, and formatting
    memory.blood                # Blood Brain Barrier (bbb) memory tool + binary/data discovery
    memory_auto.blood           # Automatic BBB recall at turn start and immediately before tool calls (RADSIM_AUTO_MEMORY=off disables)
    selfdev.blood               # Self-hosting source discovery, status, Blood check/test/build
    api.blood                   # OpenAI/OpenRouter/RunPod & Anthropic HTTP + SSE parsers
    graphics.blood              # Procedural Blood Wraith emblem, bleed loader/banner, widgets, scene export
    emblem_png.blood            # Embedded 256x256 Blood Wraith PNG (base64) for Kitty Graphics overlay
    font.blood                  # Native RadSim Blood custom bitmap font renderer (braille, block, badges, agent header)
    tool_schemas.blood          # Pre-rendered OpenAI/Anthropic tool JSON constants
    terminal_ux.blood           # OSC 0/2 title, OSC 9;4 progress, OSC 777 notify, OSC 52/8, cursor shapes
    session.blood               # Session JSON save/load (--continue, --session)
    agent.blood                 # Multi-turn agent loop & interactive REPL
    radsim_tests.blood          # Blood unit tests (incl. reasoning toggle, skill learning, RunPod wiring)
  lib/                          # Minimal vendored Blood packages (non-test sources only)
    motion/ timeline/ image/ diff/ regex/ schedule/ tls/ tls_io/ http/
  mock/
    mock_server.py              # Local mock OpenAI-compatible server for E2E testing
  bin/
    radsim-blood                # Compiled release binary (generated by ./build.sh)
    bbb                         # Compiled Blood Brain Barrier binary (generated by ./build.sh)
vendor/
  blood-brain-barrier/          # Vendored MBemera/blood-brain-barrier source (commit e2c6aa4)
```

## Blood 0.0.19 Caveats

- **Pre-alpha TLS/Crypto:** Blood's `pkg/http` + `pkg/tls` TLS 1.3 implementation is explicitly marked pre-alpha and unaudited by the Blood authors. Do not rely on it for security-critical production workloads.
- **IPv4-only dialer:** `pkg/http`'s `ClientFetch` dialer connects over IPv4 only.
- **Vendored package stripping:** Vendored packages in `blood/lib/` omit `*_tests.blood`, `refusals/`, `http/h3/` (which depends on `quic`), and `image/cabi/` to keep builds fast and binary size minimal.
- **Shell access to secrets:** `run_shell_command` can still read secret files (for example `cat ~/.radsim/.env`). The original RadSim behaves the same way in direct mode when tested against the same mock, so this is a shared gap, not a regression, but it means the secret-read guard on the file tools is not a complete barrier.
- **Live provider calls:** providers were exercised against local mock servers only. No request was sent to OpenRouter, OpenAI or Anthropic with a real key.
- **Lint warnings:** `blood lint app/` currently reports non-fatal `empty_catch_swallow` / `silent_catch` warnings on defensive fallback `catch` blocks (e.g. optional JSON fields and best-effort stdout writes) and `unmarked_copy` advice on `Usage`; `blood check app/` passes cleanly (`ok: check`).
