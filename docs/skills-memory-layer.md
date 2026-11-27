# Skills & Memory Layer (Phase 2)

Added OpenHarness-style skill discovery and lightweight persistent memory.

## New Modules

- `scripts/skills_manager.py` — discovers and loads Markdown skills from `docs/skills/` and `skills/`.
- `scripts/memory_layer.py` — append-only MEMORY.md + JSON log + named preferences.

## Cloud Plugin Expansion

`cloud-plugin/server.py` now exposes:

- `list_skills`
- `get_skill`
- `relevant_skills`
- `memory_append` / `memory_get`
- `memory_set_preference` / `memory_get_preferences`

All tools are optional (graceful fallback if imports fail) and do not change the existing `generate_videos` contract.

## Usage

```bash
# From repo root
python -c "from scripts.skills_manager import discover_skills; print(discover_skills())"
python -c "from scripts.memory_layer import append_memory; print(append_memory('test note', 'demo'))"
```

Existing skill documents (`voice.md`, `visual-style.md`, `tagging.md`) continue to work unchanged.
