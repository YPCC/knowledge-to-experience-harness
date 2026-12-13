# Optional Visual Tools — Installation Guide

The Knowledge-to-Experience Harness ships with thin adapter skills for two optional upstream tools. These are **not required** for the default educational multi-slide pipeline. Install them only when you want cinematic product-style videos or real interactive screen/click capture.

Both are discovered automatically by `scripts/skills_manager.py` once the adapter `SKILL.md` files are present (already in the repo). The upstream tools themselves must be installed separately on the machine that runs the agent or coding assistant.

---

## 1. video-shotcraft (cinematic Remotion product videos)

**Upstream**: [Vincentwei1021/video-shotcraft](https://github.com/Vincentwei1021/video-shotcraft)  
**Adapter skill**: `skills/video-shotcraft/SKILL.md`  
**Best for**: cinematic product promos, launch films, high-production treatments of live UIs or docs sites.

### Prerequisites

- Node.js (LTS) + npm
- ffmpeg and ffprobe on `PATH`
- (Recommended) a coding agent that supports skills: Claude Code, Codex, or compatible MCP client

### Install options

**A. Skills CLI (simplest for Claude Code / Codex)**

```bash
npx skills add Vincentwei1021/video-shotcraft
```

**B. Manual clone + symlink**

```bash
git clone https://github.com/Vincentwei1021/video-shotcraft.git
cd video-shotcraft

# Claude Code
ln -s "$(pwd)" ~/.claude/skills/video-shotcraft

# Codex
ln -s "$(pwd)" ~/.codex/skills/video-shotcraft
```

**C. Tell the agent**

```text
Install this skill for me: https://github.com/Vincentwei1021/video-shotcraft
```

### Verify

After install, ask the agent:

```text
List the video-shotcraft shot cards or open the gallery.
```

The skill can then capture real pages (Puppeteer, installed on-demand), select from the shot library, and render an editable Remotion project + MP4.

### Usage with the harness

Trigger phrases in user instructions: `cinematic`, `product promo`, `launch film`, `shotcraft`, specific shot names (e.g. `text-as-mask`), or `use Ink Press template`.

Outputs land in `generated/` with provenance so they still feed the consumption platform.

---

## 2. open-capture (interactive screen & click capture)

**Upstream**: [Shubhamsaboo/awesome-llm-apps → plugins/open-capture](https://github.com/Shubhamsaboo/awesome-llm-apps/tree/main/plugins/open-capture)  
**Adapter skill**: `skills/open-capture/SKILL.md`  
**Best for**: interactive walkthroughs, click-through demos, PR-style visual reviews of running UIs.

### Prerequisites

- Node.js ≥ 22
- ffmpeg and ffprobe on `PATH`
- For **desktop** capture: OS screen-recording permission (especially macOS)
- For **browser** capture: Playwright (used via CDP; no OS permission required)

### Install

```bash
# Clone the plugin (or the full awesome-llm-apps repo and navigate to the plugin)
git clone --depth 1 https://github.com/Shubhamsaboo/awesome-llm-apps.git
cd awesome-llm-apps/plugins/open-capture

# Link for local use
npm link

# Verify toolchain
node src/cli/index.mjs doctor --json
# or after linking:
open-capture doctor --json
```

### MCP / agent integration

**Claude Code**

```bash
claude mcp add open-capture -- open-capture mcp
# or
claude --plugin-dir /path/to/open-capture
```

**Codex**

```bash
codex mcp add open-capture -- open-capture mcp
```

**Any MCP client**

```json
{
  "mcpServers": {
    "open-capture": {
      "command": "open-capture",
      "args": ["mcp"]
    }
  }
}
```

### Usage with the harness

Trigger phrases: `walkthrough`, `record clicks`, `interactive demo`, `click-through`, `show the UI flow`, `capture the running app`.

Prefer the browser (Playwright CDP) path for web apps. The resulting Screenplay JSON + polished MP4/WebM/GIF can be written to `generated/` or composited into a larger educational video.

---

## Notes

- These tools are optional. The default harness pipeline (multi-slide visuals + ffmpeg) works without them.
- The adapter skills in `skills/` document routing and integration; the upstream repos contain the full implementation, shot libraries, and Screenplay engine.
- After installation, the agent loop or MCP plugin can load the relevant skill based on the user instruction.
- Provenance is preserved: record which tool, which screenshots or recording, and which instruction produced each output.
- For the cinematic conversion experiment, see the existing `videos/k2e_harness_overview_cinematic_v1.mp4` and the note in the README Example Videos section.

---

## Related

- Adapter skills: `skills/video-shotcraft/SKILL.md`, `skills/open-capture/SKILL.md`
- Main README “Optional Visual Skills” section
- `docs/STATUS.md` (optional visual skills marked implemented)
