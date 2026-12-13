# Knowledge-to-Experience Cloud Plugin

Cloud-ready MCP (Model Context Protocol) plugin that turns any source material into short educational videos.

## What it does

Given:
- **Source**: any GitHub URL, paper URL, document text, or raw content
- **Instruction** (optional): natural-language description of the videos you want

It generates videos. By default it produces:
- **Executive / Business Overview**
- **Technical Deep Dive / Architecture**

You can override the defaults with the instruction (keywords: executive, business, technical, architecture, dialogue, how it works, walkthrough).

**Optional visual skills** (discovered automatically):
- `video-shotcraft` — cinematic Remotion product videos (trigger: cinematic, product promo, shotcraft, …)
- `open-capture` — interactive screen/click capture (trigger: walkthrough, record clicks, interactive demo, …)

When the instruction matches these, the plugin returns the recommended skill names. Load the skill with `get_skill` or `relevant_skills`. Upstream tools must be installed separately — see [docs/optional-visual-tools.md](../docs/optional-visual-tools.md).

Outputs: short MP4s, timestamped transcripts, metadata JSON, and evaluation notes — written to an output directory.

## Usage as MCP Server

### Local (stdio — Claude Desktop, Cursor, etc.)

```bash
cd knowledge-to-experience-harness
pip install -r cloud-plugin/requirements.txt
python cloud-plugin/server.py
```

Add to your MCP client config:

```json
{
  "mcpServers": {
    "k2e-harness": {
      "command": "python",
      "args": ["/absolute/path/to/knowledge-to-experience-harness/cloud-plugin/server.py"]
    }
  }
}
```

Then ask: "Generate executive and technical videos from https://github.com/YPCC/cms-policy-as-code"

### Cloud / HTTP (SSE)

```bash
fastmcp run cloud-plugin/server.py --transport sse --port 8000
```

Or with Docker:

```bash
docker build -f cloud-plugin/Dockerfile -t k2e-cloud-plugin .
docker run -p 8000:8000 -v $(pwd)/generated:/data/generated k2e-cloud-plugin
```

## Tools

| Tool | Description |
|------|-------------|
| `generate_videos` | Main entry point. `source` + optional `instruction`. Returns videos plus any recommended optional visual skills. |
| `list_default_video_types` | Shows the default executive + technical set, available keywords, and optional visual skills. |
| `list_skills` | OpenHarness-style discovery of all skills in docs/skills and skills/. |
| `get_skill` | Load full content of a skill by name (voice, visual-style, tagging, video-shotcraft, open-capture, …). |
| `relevant_skills` | Keyword-ranked skills for a query. |
| `memory_append` | Append a persistent note to MEMORY.md. |
| `memory_get` | Retrieve recent memory notes. |
| `memory_set_preference` / `memory_get_preferences` | Store and read named preferences. |

## Configuration

- Set `K2E_OUTPUT_DIR` to control where artifacts are written (default `/tmp/k2e-generated` or `/data/generated` in Docker).
- LLM and TTS providers are optional; the plugin falls back to the harness's structured script + title-card assembly when they are not configured.
- See the root `docs/llm-configuration.md` for full LLM setup.
- Optional visual tools: [docs/optional-visual-tools.md](../docs/optional-visual-tools.md).

## Notes

This plugin reuses the modular stages already present in `scripts/generation_stages.py` and `scripts/evaluation.py`. It is designed to be dropped into any MCP-compatible agent environment or deployed as a cloud service.

The optional visual skills (`video-shotcraft`, `open-capture`) are adapters. The actual Remotion rendering and Playwright/desktop capture run in a coding agent that has the upstream tools installed. The plugin surfaces the recommendation and skill content so the agent can route correctly.

## Skills & Memory (Phase 2)

The plugin now includes OpenHarness-style on-demand skill discovery and a lightweight persistent memory layer.

- Skills live in `docs/skills/*.md` and `skills/**/SKILL.md`. No format change required for existing documents.
- Memory is written to `memory/MEMORY.md` (and a JSON log). Optional and fully additive.
- Use the new tools from any MCP client to inspect skills or record preferences before generating videos.

Example: “List skills, load the voice skill, then generate an executive video from <source> while noting the preferred technical voice in memory.”

Example with optional visuals: “Generate a cinematic product overview of https://github.com/YPCC/knowledge-to-experience-harness using shotcraft.” → plugin recommends the `video-shotcraft` skill.
