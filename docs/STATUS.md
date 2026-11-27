# Implementation Status

Last updated: 2026-11-27

This file tracks what is implemented in the Knowledge-to-Experience Harness versus what is planned or next.

## Implemented

| Area | Status | Notes |
|------|--------|-------|
| Source ingestion | Done | GitHub URL, PDF, PPTX, raw text (stubs + generator server) |
| Video generation stages | Done | Script, multi-speaker voice metadata, title-card visual assembly, timestamps |
| Tagging & metadata | Done | JSON metadata, tags, provenance fields |
| Skills documents | Done | `docs/skills/` (voice, visual-style, tagging) + open-code-review skill |
| Skill discovery (Phase 2) | Done | `scripts/skills_manager.py` — on-demand loading, keyword relevance |
| Memory layer (Phase 2) | Done | `scripts/memory_layer.py` — MEMORY.md + preferences |
| Cloud plugin (MCP) | Done | `generate_videos`, skills tools, memory tools |
| Configurable LLM providers | Done | Gemini, Vertex, Grok/xAI, OpenAI, Claude, **AWS Bedrock** |
| Agent loop (Phase 3) | Done | `scripts/agent_loop.py` + `generate_with_agent` / `resolve_llm_provider` |
| Evaluation (basic) | Done | Clarity + accuracy scores in `scripts/evaluation.py` |
| Evaluation (Phase 4) | Done | Replay fixtures, regression check, lightweight trace |
| React consumption platform | Done | Search, tags, player, transcript, grounded chat placeholder |
| Generator console UI | Done | McKinsey-style stepper + local backend |
| YouTube publish path | Partial | Config + stub; resumable upload refinements remaining |
| CodeGraph indexing | Recommended | Local `codegraph init` for agent token savings |

## Next / Planned

| Area | Priority | Notes |
|------|----------|-------|
| Live LLM client wiring in agent loop | High | Replace keyword fallback with real provider calls (openai, google-genai, boto3, xai-sdk) |
| Live TTS provider swap | Medium | Voice stage currently writes structured turns; plug in real multi-speaker TTS |
| Richer visual generation | Medium | Beyond title cards (Manim, generated frames, progressive disclosure) |
| Sandboxing for code analysis | Medium | When ingesting executable GitHub repos |
| Phase 5 long-running / multi-agent | Later | ohmo-style mode for ongoing series |
| Full YouTube resumable upload | Later | Finish publish path |
| Automated SME / human review gate | Later | Optional high-stakes workflow |

## How to contribute a stage

Each stage (script, voice, visuals, tagging, evaluation) is modular and can be re-run independently. Prefer additive changes that keep existing contracts (`generate_videos`, metadata JSON shape) intact.
