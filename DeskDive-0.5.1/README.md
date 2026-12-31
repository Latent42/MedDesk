> Vendored DeskDive source. For MedDesk use the [project installation guide](../docs/INSTALL.md). Links to external upstream documents follow their latest revision.

<div align="center">

# DeskDive

**Give any AI model or coding agent native desktop eyes and hands on Linux, macOS, and Windows.**
**One stripped Rust binary (`<= 21 MiB`). Any model. Physical input pauses automation and local Confirm stays outside MCP.**

<sub>Upgrading from v0.4? Read the <a href="https://deskdive.dev/notes/v0-5-architecture/">v0.5.0 upgrade and architecture note</a>.</sub>

<p>
  <strong>English</strong> |
  <a href="https://github.com/lymvista/DeskDive/blob/HEAD/README.zh-CN.md">简体中文</a> |
  <a href="https://github.com/lymvista/DeskDive/blob/HEAD/docs/i18n/README.de.md">Deutsch</a> |
  <a href="https://github.com/lymvista/DeskDive/blob/HEAD/docs/i18n/README.ja.md">日本語</a> |
  <a href="https://github.com/lymvista/DeskDive/blob/HEAD/docs/i18n/README.ko.md">한국어</a> |
  <a href="https://github.com/lymvista/DeskDive/blob/HEAD/docs/i18n/README.es.md">Español</a> |
  <a href="https://github.com/lymvista/DeskDive/blob/HEAD/docs/i18n/README.pt-BR.md">Português</a> |
  <a href="https://github.com/lymvista/DeskDive/blob/HEAD/docs/i18n/README.ru.md">Русский</a>
</p>

</div>

- **Human hands outrank ordinary automation.** Physical mouse or keyboard input pauses runs and releases held keys. Built-in `Confirm` cards require a local desktop click unreachable from any MCP tool.
- **Native OS daemon, zero browser runtime.** Talks directly to `MIT-SHM`, `ScreenShot2`, `ScreenCaptureKit`, and `Win32` with click-through HUD overlays and zero CUDA required by default.
- **Attach to your existing agent, or run standalone.** Plug DeskDive into 6 coding agents over stdio MCP, launch installed foreground agent CLIs, or run offline with local `Ollama`.

---

## Quick start

### Set up with your coding agent (recommended)

Paste this into Claude Code, Codex, OpenCode, Cursor, Antigravity, or GitHub Copilot CLI (or run `npx skills add lymvista/DeskDive`):

```text
Read https://raw.githubusercontent.com/lymvista/DeskDive/main/skills/deskdive/SKILL.md and set up DeskDive for me. Install the binary, run `deskdive self-check` and `deskdive doctor --json`, and register it with `deskdive connect <claude-code|codex|opencode|cursor|antigravity|github-copilot>` without changing existing providers or environment variables.
```

### Install directly and verify (no API keys required)

```sh
# Linux or macOS (Linux release archives include Wayland support)
curl -fsSL https://deskdive.dev/install.sh | sh
# From source (v0.5.0, Rust 1.89+; add --features wayland on Linux)
cargo install --locked --git https://github.com/lymvista/DeskDive
```

```powershell
# Windows (PowerShell)
irm https://deskdive.dev/install.ps1 | iex
```

Check readiness before adding any API key (note `self-check` is strictly offline; `doctor` probes configured endpoints):

```sh
deskdive self-check
deskdive doctor --json
```

<details>
<summary>Direct v0.5.0 archives, SHA256SUMS verification, and OS first-run notes</summary>

| Platform | Archive (`SHA256SUMS` alongside) | Target triple |
| --- | --- | --- |
| Windows x64 | [`deskdive-x86_64-pc-windows-msvc.zip`](https://github.com/lymvista/DeskDive/releases/download/v0.5.0/deskdive-x86_64-pc-windows-msvc.zip) | `x86_64-pc-windows-msvc` |
| macOS Apple Silicon | [`deskdive-aarch64-apple-darwin.tar.gz`](https://github.com/lymvista/DeskDive/releases/download/v0.5.0/deskdive-aarch64-apple-darwin.tar.gz) | `aarch64-apple-darwin` |
| macOS Intel | [`deskdive-x86_64-apple-darwin.tar.gz`](https://github.com/lymvista/DeskDive/releases/download/v0.5.0/deskdive-x86_64-apple-darwin.tar.gz) | `x86_64-apple-darwin` |
| Linux x86_64 | [`deskdive-x86_64-unknown-linux-gnu.tar.gz`](https://github.com/lymvista/DeskDive/releases/download/v0.5.0/deskdive-x86_64-unknown-linux-gnu.tar.gz) | `x86_64-unknown-linux-gnu` |
| Linux ARM64 | [`deskdive-aarch64-unknown-linux-gnu.tar.gz`](https://github.com/lymvista/DeskDive/releases/download/v0.5.0/deskdive-aarch64-unknown-linux-gnu.tar.gz) | `aarch64-unknown-linux-gnu` |

- **Windows**: Release builds ship via GitHub Actions while production signing completes setup; verify checksums against [`SHA256SUMS`](https://github.com/lymvista/DeskDive/releases/download/v0.5.0/SHA256SUMS)
- **macOS**: Unsigned and not notarized yet. Run `xattr -d com.apple.quarantine "$(command -v deskdive)"` after verifying checksums, then grant Screen Recording and Accessibility. [docs/macos.md](https://github.com/lymvista/DeskDive/blob/HEAD/docs/macos.md)
- **Linux X11 / Wayland**: Includes `--features wayland`, targets `GLIBC 2.39` (Ubuntu 24.04). KDE Plasma users run `deskdive register` once. [docs/wayland.md](https://github.com/lymvista/DeskDive/blob/HEAD/docs/wayland.md)
- Official downloads live only on GitHub Releases and `deskdive.dev`. Signing status: [SECURITY.md](https://github.com/lymvista/DeskDive/blob/HEAD/SECURITY.md#current-signing-and-audit-status)

</details>

### Four ways to use DeskDive

1. **Give your coding agent desktop tools over MCP**: `deskdive connect claude-code` (also `codex`, `opencode`, `cursor`, `antigravity`, `github-copilot`; 6 stdio tools and `workflow_v1` up to 12 steps with per-step admission).
2. **Launch an installed foreground agent from DeskDive**: configure `agent_shell` across 14 named CLIs + `custom` (each CLI keeps its own auth and permissions; `dsh` has no `connect dsh` command and works as a preset or manual stdio MCP; `cline` requires `desktop = "off"`).
3. **Run locally with Ollama**: route `brain` to `http://127.0.0.1:11434` and keep default local `motor`/`verify` with zero cloud calls (`deskdive.dev/local-first/`).
4. **Live voice, annotations, or Guide mode**: highlight targets on screen without clicking a thing (`Guide` never clicks unless you switch modes).

| Mode / policy | Behavior | Boundary |
| --- | --- | --- |
| `Standard` | Prompts for risky steps via local HUD `Confirm` | Default; MCP cannot approve `Confirm` |
| `Reduced` | Skips prompts for routine edits | Explicit rules, denials, protected entry stay active |
| `Unattended` | Also skips built-in high-impact prompts | Local startup only; pause disarms to `Standard` |
| `Guide` | Observation and visual annotations only | Zero input injection until mode changes |
| `Watch` | Passive condition checks (default off) | Pause can leave `Watch`/recording active until stopped |

---

## Measured across 4 desktop environments

Stripped `acc5e6b` reference builds span **`14.3-18.1 MiB`** under the `21 MiB` ceiling (`392` `Cargo.lock` packages; Windows official release ships `msvc`, `15.191 MiB` below is the GNU ref build).

| Environment | Ref size | Measured highlights | Scope |
| --- | --- | --- | --- |
| **Linux X11** | `17.182 MiB` | `5.74 ms` 1080p capture, `10.74 ms` Stop ack, `2,791/0/12` on `X11 :98` (`066d12e`) | Full capture, input, HUD, local Confirm |
| **Linux Wayland** | `18.057 MiB` | KWin `ScreenShot2` `21.24 ms`, Sway scale `1.0 <-> 1.5` | Capture-only; native input & `evdev` hardware-gated |
| **macOS ARM64** | `14.342 MiB` | `5.57-10.63 ms p50` takeover, `60.7 ms` Vision OCR (M4) | Native ScreenCaptureKit scaling; USB HID gated |
| **Windows x64** | `15.191 MiB` (GNU ref) | `2.57 ms` QMP Esc release, `69.09 ms` UIA FocusedEntry | WGC vs GDI `unmeasured`; official archive is `msvc` |

Complete 6-build table, deltas, and unmeasured hardware limits: [docs/benchmarks.md](https://github.com/lymvista/DeskDive/blob/HEAD/docs/benchmarks.md) · [inside-deskdive](https://deskdive.dev/inside-deskdive/).

---

## Architecture

Four layers keep safety outside the model: entry surfaces (`ui`, `mcp`, `agent_shell`, CLI, HUD), a single-writer daemon (`0600` Unix socket in `0700` dir or SID-locked Named Pipe) with `PolicyGate` and local `Confirm`, a 5-role router with per-step `workflow_v1` admission, and four native desktop backends plus opt-in `ExternalSurface` and clean `Frame Tap`. See [docs/architecture.md](https://github.com/lymvista/DeskDive/blob/HEAD/docs/architecture.md).

---

## Safety and data boundary

| Command / mode | What leaves this computer | Destination |
| --- | --- | --- |
| `deskdive self-check` | Nothing (strictly offline local checks) | Local machine |
| `doctor` / `doctor --auth` | Unauth probes / auth HTTP catalog + WS handshakes (no media) | Configured endpoints |
| Local `Ollama` on `127.0.0.1` | Nothing leaves device (LAN hosts DO leave device) | Loopback `127.0.0.1` |
| Cloud HTTP / Realtime APIs | HUD-excluded frames, prompts, optional mic audio | Configured provider URL |

No built-in analytics or crash uploader. Full data-flow matrix, `zeroize` limits, and operational logging guarantees: [SECURITY.md](https://github.com/lymvista/DeskDive/blob/HEAD/SECURITY.md) · [what-leaves-your-computer](https://deskdive.dev/what-leaves-your-computer/).

---

## DeskDive vs OpenAI Skydive

| Dimension | DeskDive | OpenAI Skydive |
| --- | --- | --- |
| License | `MIT OR Apache-2.0` | Proprietary |
| Models | Any local or cloud model across 5 roles | OpenAI models only |
| Platforms | Linux (X11 & Wayland), macOS, Windows | macOS & Windows ChatGPT app (no Linux) |
| Interfaces | 8-lang TUI, 18/19 CLI (`--json`), MCP, `agent_shell` | Consumer desktop app UI |
| Distribution | Single binary (`<= 21 MiB`), BYO keys or local | Subscription tier (see dated pages) |

Dated pricing, regional access, and tradeoff notes: [comparison](https://deskdive.dev/openai-skydive-alternative/) · [cost math](https://deskdive.dev/skydive-cost-math/) · [EEA/UK/CH](https://deskdive.dev/openai-skydive-alternative-eu-uk/).

---

## FAQ

- **Do I need a GPU or paid API key?** No. `self-check`, `doctor`, and default `motor`/`verify` run without CUDA; local `Ollama` works offline on loopback.
- **Does DeskDive replace my coding agent?** No. Hosts launch `deskdive mcp` keeping their providers intact, or DeskDive launches an installed CLI (`dsh` has no `connect dsh` command; `cline` requires `desktop = "off"`).
- **What works on Wayland, macOS, and Windows?** X11 is full-featured; Wayland is capture-only pending hardware verification; macOS and Windows run natively with documented hardware-gated items in [docs/benchmarks.md](https://github.com/lymvista/DeskDive/blob/HEAD/docs/benchmarks.md).
- **What data leaves my computer?** Only `127.0.0.1`, `::1`, and `localhost` stay on device; LAN and cloud providers receive configured payloads. See [what-leaves-your-computer](https://deskdive.dev/what-leaves-your-computer/).
- **Can MCP approve Confirm or override Unattended?** No. `Confirm` requires a local HUD click. `Unattended` can skip built-in high-impact prompts when chosen at local startup, while denials and protected entry remain active.
- **How do I verify official binaries?** Download only from GitHub Releases or `deskdive.dev` and check `SHA256SUMS`. Current signing disclosure: [SECURITY.md](https://github.com/lymvista/DeskDive/blob/HEAD/SECURITY.md#current-signing-and-audit-status).

---

## Documentation and community

- **Guides**: [Architecture](https://github.com/lymvista/DeskDive/blob/HEAD/docs/architecture.md) · [Configuration](https://github.com/lymvista/DeskDive/blob/HEAD/docs/configuration.md) · [CLI &amp; TUI](https://github.com/lymvista/DeskDive/blob/HEAD/docs/cli-and-tui.md) · [Host Protocol](https://github.com/lymvista/DeskDive/blob/HEAD/docs/host-protocol.md) · [Realtime](https://github.com/lymvista/DeskDive/blob/HEAD/docs/realtime.md) · [Session Events](https://github.com/lymvista/DeskDive/blob/HEAD/docs/session-events.md) · [Benchmarks](https://github.com/lymvista/DeskDive/blob/HEAD/docs/benchmarks.md) · [macOS](https://github.com/lymvista/DeskDive/blob/HEAD/docs/macos.md) · [Windows](https://github.com/lymvista/DeskDive/blob/HEAD/docs/windows.md) · [Wayland &amp; X11](https://github.com/lymvista/DeskDive/blob/HEAD/docs/wayland.md)
- **Web & AI**: [deskdive.dev](https://deskdive.dev/) · [v0.5.0 Note](https://deskdive.dev/notes/v0-5-architecture/) · [Privacy](https://deskdive.dev/what-leaves-your-computer/) · [`latest.json`](https://deskdive.dev/latest.json) · [`llms.txt`](https://deskdive.dev/llms.txt) · [`SKILL.md`](https://github.com/lymvista/DeskDive/blob/HEAD/skills/deskdive/SKILL.md)
- **Community**: [Discussions](https://github.com/lymvista/DeskDive/discussions) · [CONTRIBUTING.md](https://github.com/lymvista/DeskDive/blob/HEAD/CONTRIBUTING.md) · [GOVERNANCE.md](https://github.com/lymvista/DeskDive/blob/HEAD/GOVERNANCE.md) · [CODE_OF_CONDUCT.md](https://github.com/lymvista/DeskDive/blob/HEAD/CODE_OF_CONDUCT.md) · [ACCESSIBILITY.md](https://github.com/lymvista/DeskDive/blob/HEAD/ACCESSIBILITY.md) · [SECURITY.md](https://github.com/lymvista/DeskDive/blob/HEAD/SECURITY.md#current-signing-and-audit-status) · [NOTICE](NOTICE) · [`MIT`](LICENSE-MIT) OR [`Apache-2.0`](LICENSE-APACHE)
