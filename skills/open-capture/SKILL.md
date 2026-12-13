---
name: open-capture
description: "Optional interactive screen and click capture skill. Records browser (Playwright CDP) or desktop UI interactions with synchronized pointer/keyboard, then edits into polished demo videos with zooms, synthetic cursors, speedups, captions, and privacy redactions. Use when the user asks for a walkthrough, click-through demo, interactive how-it-works, or PR-style demo of actual UI behavior."
type: visual
lifecycle: optional
---

# Open Capture Skill (Optional)

Adapter for the open-capture plugin from [Shubhamsaboo/awesome-llm-apps](https://github.com/Shubhamsaboo/awesome-llm-apps/tree/main/plugins/open-capture).

Records real UI interactions (browser via Playwright + CDP or native desktop) and produces review-ready demo videos or Before/After comparisons. Declarative Screenplay v1 JSON drives zooms, synthetic cursor + click ripples, speedups, captions, highlights, and two-pass privacy redactions.

## Installation

See the full guide: [docs/optional-visual-tools.md](../../docs/optional-visual-tools.md)

Quick start:

```bash
git clone --depth 1 https://github.com/Shubhamsaboo/awesome-llm-apps.git
cd awesome-llm-apps/plugins/open-capture
npm link
node src/cli/index.mjs doctor --json
```

Then configure as an MCP server for your agent (Claude Code, Codex, Cursor, etc.).  
Prerequisites: Node.js ≥ 22, ffmpeg/ffprobe. Desktop capture needs OS screen-recording permission; browser path uses Playwright CDP.

## When to Use

Trigger on user instructions containing:
- "walkthrough", "record clicks", "interactive demo", "click-through"
- "show the UI flow", "capture the running app", "PR demo"
- Requests for real interaction footage rather than static slides or synthetic animation

## Skills Included Upstream

- `capture-plan` — draft shot list and sensitivity check
- `capture-video` — record browser or desktop
- `capture-edit` — author Screenplay JSON
- `capture-screenshot` — annotated / redacted stills or Before/After
- `capture-share` — format for PR/MR upload
- `capture-pr-offer` — heuristics for offering visual demos

## Integration with the Harness

1. **Instruction routing** — Detect interactive/walkthrough intent and load this skill.
2. **Record** — Prefer browser CDP capture of a local or deployed demo.
3. **Edit** — Produce Screenplay JSON + polished MP4 / WebM / GIF.
4. **Output** — Final video + Screenplay land in `generated/` with provenance.
5. **Reuse** — Clips or keyframes can be composited into a larger educational video via the existing ffmpeg stage.

## Usage Pattern

```text
User: "Record an interactive walkthrough of the key clicks on the dashboard and turn it into a how-it-works video."
→ Load this skill
→ Launch browser capture of the running app
→ Author Screenplay (zooms, captions, speedups, redactions)
→ Export MP4
→ Write to generated/ with metadata
```

## Notes

- Ideal for "how it works" videos that must show real clicks and flows.
- Desktop capture has OS permission requirements; browser path is lighter.
- Complements video-shotcraft: use open-capture for raw interaction footage, then optionally animate key frames with shotcraft.
