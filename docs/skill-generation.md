# Skill Generation Feature

Parallel (or post-video handshake) stage that turns source material into reusable agent skills.

## Workflow

1. **Ingestion** (shared with video pipeline)  
   Accept GitHub URL, paper, docs, or user-supplied text + tools.

2. **Independent mode**  
   Extract concepts → optional interactive Q&A → generate one or more `SKILL.md` packages → evaluate & tag → write to catalog.

3. **Handshake mode**  
   After videos, transcripts, and tags exist, pass them as additional context. Skills can reference video timestamps; videos can later link to the skills they explain.

4. **Catalog**  
   Skills live under `generated/skills/<slug>/` (`SKILL.md` + `metadata.json`).  
   Project-scoped skills are marked and never auto-merged across projects; similarities are still surfaced.

5. **Similarity & Merge** (future)  
   Embedding + structural signals → propose merges only when policy allows and functional bounds are preserved. Review gate required.

## How a user invokes it

- **Generator console / backend**: new endpoint or stage flag (`--skills` or post-video handshake).
- **MCP / cloud-plugin**: new tool `generate_skills(source, instruction, project=None)`.
- **Agent loop**: agent can call skill generation after (or instead of) video generation.
- **CLI**: `python scripts/skill_generation.py <source> <skill_name>`

## Repositories & storage

- Skills are first-class artifacts in the harness repo under `generated/skills/`.
- Source repos (e.g. `cms-policy-as-code`) remain the primary truth; skills record provenance.
- Optional external skill registries can be imported later.

## Knowledge graph option

For richer relationships across skills, videos, concepts, and sources:

- **Recommended**: [Graphiti](https://github.com/getzep/graphiti) (temporal knowledge graph).  
  Ingest skill metadata, video transcripts, and source summaries as episodes.  
  Query for related skills, historical changes, and persona-aware recommendations.  
  Works with Neo4j, FalkorDB, or embedded modes.

- **Code-graph alternative**: tools like [graffiti](https://github.com/amazopic/graffiti) turn a source repo into a queryable code graph (useful for the code side of a skill, less so for the content catalog).

The harness can start with a simple JSON index + embeddings and later plug Graphiti for enterprise-scale temporal relationships without changing the skill format.

## Next steps

- Wire into `generator_server.py` and cloud-plugin.
- Add similarity scoring stub.
- Optional Graphiti adapter under `scripts/` or `cloud-plugin/`.
