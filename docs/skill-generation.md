# Skill Generation Feature

Working parallel (or post-video handshake) stage that turns source material into reusable agent skills.

## Status

Working. Uses the live LLM client when credentials are present; falls back to a structured template otherwise.  
Exposed via MCP tools `generate_skills` and `list_generated_skills_tool`.

## Workflow

1. **Ingestion** (shared with video pipeline)  
   Accept GitHub URL, paper, docs, or user-supplied text.

2. **Independent mode**  
   Extract concepts from the source → generate one or more `SKILL.md` packages → write to catalog with provenance.

3. **Handshake mode**  
   After videos, transcripts, and tags exist, pass them as additional context (`handshake_context`). Skills can reference video timestamps; videos can later link to the skills they explain.

4. **Catalog**  
   Skills live under `generated/skills/<slug>/` (`SKILL.md` + `metadata.json`).  
   Project-scoped skills are marked. Similarities can be surfaced later; auto-merge across projects is intentionally not performed.

5. **Similarity & Merge** (working)  
   `scripts/skill_similarity.py` computes Jaccard token overlap (plus optional LLM score).  
   `find_similar` surfaces related skills even across projects.  
   `propose_merge` returns a review-only proposal — never auto-applies. A human or policy gate must approve any merge.  
   MCP tool: `find_similar_skills`.

## How to invoke

### CLI
```bash
python3 scripts/skill_generation.py "https://github.com/YPCC/cms-policy-as-code" "CMS Policy Analyzer" "Analyzes CMS policies as code"
python3 scripts/skill_similarity.py <skill_id> 5
```

### MCP / cloud-plugin
Tools:
- `generate_skills(source, skill_name, description=None, project=None, handshake_context=None, output_dir=None)`
- `list_generated_skills_tool(output_dir=None)`
- `find_similar_skills(skill_id, top_k=5, use_llm=false)`

Example (after starting `python cloud-plugin/server.py`):
- Call `generate_skills` with a source URL and skill name.
- Optionally pass `handshake_context` as a JSON string containing video/transcript metadata.
- Call `list_generated_skills_tool` to confirm the catalog.
- Call `find_similar_skills` to surface related skills and avoid duplicates.

### Generator Console
POST `/api/generate_skills` (or use the "Generate Skills" button in the Videos panel) produces SKILL.md packages from the current source.

### Agent loop
The agent loop can call skill generation after (or instead of) video generation.

## Provenance

Every generated skill records:
- Source URL/text
- Generation timestamp
- Project scope (or "global")
- Whether handshake context was used
- Whether the LLM was used and which provider

## Knowledge graph option

For richer relationships across skills, videos, concepts, and sources:

- **Recommended**: [Graphiti](https://github.com/getzep/graphiti) (temporal knowledge graph).  
  Ingest skill metadata, video transcripts, and source summaries as episodes.  
  Query for related skills, historical changes, and persona-aware recommendations.

- **Code-graph alternative**: tools like [graffiti](https://github.com/amazopic/graffiti) turn a source repo into a queryable code graph (useful for the code side of a skill).

The harness starts with a simple JSON catalog and can later plug Graphiti without changing the skill format.

## Next steps

- Optional Graphiti adapter
- Wire richer embedding models when available
