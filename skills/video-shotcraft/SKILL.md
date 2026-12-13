---
name: video-shotcraft
description: "Optional cinematic product/promo video skill using Remotion. Captures real pages with Puppeteer, selects from a large library of shot recipe cards, animates, beat-syncs audio, and delivers an editable Remotion project + MP4. Use when the user asks for a cinematic, product-style, launch film, promo, or high-production visual treatment of a live UI, docs site, or GitHub demo."
type: visual
lifecycle: optional
---

# Video Shotcraft Skill (Optional)

Adapter for [Vincentwei1021/video-shotcraft](https://github.com/Vincentwei1021/video-shotcraft) — an agent skill that turns Claude Code / Codex (or this harness agent) into a motion-design studio for cinematic product videos.

Every frame is drawn by Remotion code from real screenshots and copy (not generative video). Output is an editable Remotion project + 1920×1080 MP4 with sound design + optional Motion Workbench.

## Installation

See the full guide: [docs/optional-visual-tools.md](../../docs/optional-visual-tools.md)

Quick options:

```bash
# Skills CLI (Claude Code / Codex)
npx skills add Vincentwei1021/video-shotcraft

# Or manual
git clone https://github.com/Vincentwei1021/video-shotcraft.git
ln -s "$(pwd)/video-shotcraft" ~/.claude/skills/video-shotcraft   # Claude Code
ln -s "$(pwd)/video-shotcraft" ~/.codex/skills/video-shotcraft    # Codex
```

Prerequisites: Node.js + npm, ffmpeg/ffprobe. Puppeteer and Remotion are handled by the skill.

## When to Use

Trigger on user instructions containing:
- "cinematic", "product promo", "launch film", "shotcraft", "promo video"
- Specific shot names (e.g. `text-as-mask`, `deck-deal-flyin`, `exploded-view`)
- "use Ink Press template"
- Requests for high-production visuals of a live web UI, docs site, or demo

Default educational multi-slide path remains for pure explainers. This is an optional visual backend.

## Integration with the Harness

1. **Instruction routing** — In the agent loop or MCP plugin, detect cinematic intent and load this skill.
2. **Capture** — Use the skill's Puppeteer scripts to screenshot the source URL or local demo server.
3. **Storyboard & animate** — Agent selects shots from the recipe library, builds a Remotion composition.
4. **Output** — MP4 + Remotion source land in `generated/` with full provenance (shot list, screenshots, instruction).
5. **Platform** — The MP4 + timestamps (if generated) still feed the React consumption platform and grounded chat.

## Usage Pattern

```text
User: "Make a cinematic product-style overview of this repo's demo UI using shotcraft."
→ Load this skill
→ Capture real pages
→ Select shots + storyboard
→ Render Remotion project
→ Write MP4 + metadata to generated/
```

See the upstream SKILL.md and references/ for full pipeline, shot cards, and modes (template / free / guided).

## Notes

- Strongest when the source has a real web UI that can be screenshotted.
- Complements the existing progressive multi-slide visuals; does not replace them.
- Future: convert an existing educational MP4 into a cinematic treatment by extracting key frames and re-animating with shot cards.
