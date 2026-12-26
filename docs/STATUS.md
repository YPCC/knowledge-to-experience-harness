# Implementation Status

Last updated: 2026-12-26 (Similarity/merge + multi-speaker TTS + skill button)

This file tracks what is implemented in the Knowledge-to-Experience Harness versus what is planned or next.

## Implemented

| Area | Status | Notes |
|------|--------|-------|
| Source ingestion | Done | GitHub URL, PDF, PPTX, raw text (stubs + generator server) |
| Video generation stages | Done | Script, multi-speaker voice metadata, progressive multi-slide visual assembly, timestamps |
| Tagging & metadata | Done | JSON metadata, tags, provenance fields |
| **Hybrid semantic tagging** | Done | `scripts/mesh_tagger.py` — MeSH concepts (real URIs) + MedBiquitous-style competencies + platform facets + SKOS hierarchical expansion. See [docs/mesh-tagging.md](docs/mesh-tagging.md). |
| Skills documents | Done | `docs/skills/` (voice, visual-style, tagging) + open-code-review skill |
| Skill discovery (Phase 2) | Done | `scripts/skills_manager.py` — on-demand loading, keyword relevance |
| Memory layer (Phase 2) | Done | `scripts/memory_layer.py` — MEMORY.md + preferences |
| Cloud plugin (MCP) | Done | `generate_videos`, `generate_skills`, SkillNet tools, skills tools, memory tools, agent tools |
| Configurable LLM providers | Done | Gemini, Vertex, Grok/xAI, OpenAI, Claude, **AWS Bedrock** |
| Agent loop (Phase 3) | Done | `scripts/agent_loop.py` + `generate_with_agent` / `resolve_llm_provider` |
| Live LLM client | Done | `scripts/llm_client.py` wired into agent loop and skill generation |
| TTS provider swap | Done | `scripts/tts_provider.py` + dedicated `config/tts-config.example.yaml`; **Gemini 3.x Flash TTS via Enterprise/ADC** + OpenAI fallback |
| **Multi-speaker TTS casting** | Working | Per-speaker voice selection from `speakers:` map in TTS config; segments synthesized and concatenated with ffmpeg. |
| Evaluation (basic + Phase 4) | Done | Clarity/accuracy, replay fixtures, regression, traces |
| React consumption platform | Done | Search, tags, player, transcript, grounded chat placeholder |
| Generator console UI | Done | McKinsey-style stepper + local backend |
| **Generator console skill button** | Working | POST `/api/generate_skills` + UI button that produces SKILL.md packages from the current source. |
| Sandboxing | Done | `scripts/sandbox.py` (local timeout or optional Docker) |
| YouTube publish path | Partial | Chunked resumable upload with retries |
| CodeGraph indexing | Recommended | Local `codegraph init` for agent token savings |
| Optional visual skills | Done | `skills/video-shotcraft/` (cinematic Remotion) and `skills/open-capture/` (interactive screen/click capture); instruction-triggered |
| Skill generation (parallel) | Working | `scripts/skill_generation.py` (LLM-backed + fallback) + MCP tools `generate_skills` / `list_generated_skills_tool`. Independent or handshake mode. |
| **Similarity / merge logic** | Working | `scripts/skill_similarity.py` — Jaccard + optional LLM score, find_similar, review-only propose_merge. Surfaces related skills across projects. Never auto-merges. MCP tool included. |
| SkillNet integration | Working | `scripts/skillnet_client.py` + MCP tools (`skillnet_search`, `skillnet_analyze`, `skillnet_route`, etc.). Public search works without key; analyze/route require model endpoint. |
| JFrog Skills publish | Documented | MCP tool returns exact `jf agent skills publish` command. Execution left to user CLI. |

## Next / Planned

| Area | Priority | Notes |
|------|----------|-------|
| Knowledge graph adapter | Medium | Optional Graphiti (temporal) or graffiti (code graph) for richer relationships |
| Further visual richness | Medium | Manim or generated frames beyond progressive slides |
| Phase 5 long-running / multi-agent | Later | ohmo-style mode for ongoing series |
| YouTube publish refinements | Later | Additional metadata, thumbnails, playlist support |
| Automated SME / human review gate | Later | Optional high-stakes workflow |
| Cinematic conversion experiment | Later | Test converting an existing educational MP4 (e.g. harness overview) into a cinematic treatment using video-shotcraft |

## How to contribute a stage

Each stage (script, voice, visuals, tagging, evaluation, skill generation) is modular and can be re-run independently. Prefer additive changes that keep existing contracts (`generate_videos`, metadata JSON shape) intact.
