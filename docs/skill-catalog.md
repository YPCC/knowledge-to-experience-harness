# Skill Catalog & External Registries

The Knowledge-to-Experience Harness maintains a local skill catalog under `generated/skills/`.  
Each skill is a standard `SKILL.md` package plus `metadata.json` with provenance.

This catalog can optionally be synchronized with external skill registries:

- **SkillNet** (implemented) — public catalog search, local graph/index, routing
- **JFrog Artifactory Skills Repositories** (documented) — enterprise private registry with scanning/signing

## Local catalog

Generated skills live at:

```
generated/skills/<slug>/
  SKILL.md
  metadata.json
```

List them with:

```bash
python3 scripts/skill_generation.py   # or via MCP list_generated_skills_tool
```

## SkillNet integration (implemented)

Install:

```bash
pip install skillnet-ai
# For analyze/route:
pip install "skillnet-ai[graph]"
# Set OPENAI_API_KEY (or compatible endpoint) for advanced features
```

### CLI

```bash
# Status
python3 scripts/skillnet_client.py

# Search public catalog (no key required)
python3 scripts/skillnet_client.py search "policy analysis"
```

### MCP tools (cloud-plugin)

- `skillnet_status_tool` — installation and feature readiness
- `skillnet_search` — search public catalog
- `skillnet_download` — install a skill into the local catalog
- `skillnet_analyze` — build relationship graph/index on `generated/skills/`
- `skillnet_route` — route a task against the local index
- `skillnet_evaluate` — evaluate a skill
- `jfrog_publish_command` — return the exact `jf agent skills publish` command

Typical flow:

1. Generate skills with the harness (`generate_skills` or CLI).
2. Call `skillnet_analyze` (requires model endpoint).
3. Call `skillnet_route` with a task to get relevant local skills.
4. Optionally search the public catalog first to avoid duplicating existing skills.

## JFrog Artifactory Skills Repositories (optional sync)

JFrog provides a private Skills package type that indexes `SKILL.md` frontmatter.

Prerequisites:
- JFrog CLI ≥ 2.98.0
- Configured Artifactory instance with a Skills repository
- Optional: AI Catalog / Xray for scanning and evidence signing

Publish a harness-generated skill:

```bash
jf agent skills publish generated/skills/<slug> --repo skills-local
```

The harness exposes the exact command via the MCP tool `jfrog_publish_command`.

Version is read from `SKILL.md` YAML frontmatter. Add a `version:` field if needed.

## Hybrid workflow

1. Generate skills inside the harness (independent or handshake mode).
2. Use SkillNet to search the public catalog, analyze the local catalog, and route tasks.
3. Optionally publish approved skills to a private JFrog Skills repository for enterprise governance.

No automatic cross-project merge is performed. Similarities can be surfaced via SkillNet’s graph or future embedding-based logic. Project-scoped skills remain isolated.
