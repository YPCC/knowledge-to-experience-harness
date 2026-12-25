#!/usr/bin/env python3
"""
Working skill-generation stage for the Knowledge-to-Experience Harness.

Uses the existing LLM client (when credentials are present) to produce real
SKILL.md packages from source material. Falls back to a structured template
if no LLM is available.

Independent mode or handshake mode (pass video/transcript context).
"""

from pathlib import Path
from datetime import datetime
from typing import Dict, Any, Optional, List
import json
import sys

# Allow imports from scripts/
sys.path.insert(0, str(Path(__file__).resolve().parent))

ROOT = Path(__file__).resolve().parent.parent
SKILLS_OUT = ROOT / "generated" / "skills"

try:
    from llm_client import call_llm
    from agent_loop import _resolve_provider
    HAS_LLM = True
except ImportError:
    HAS_LLM = False
    call_llm = None
    _resolve_provider = None


def _build_prompt(source: str, source_text: str, skill_name: str, description: str, handshake: Optional[Dict] = None) -> str:
    handshake_note = ""
    if handshake:
        handshake_note = f"\nAdditional context from related videos/transcripts:\n{json.dumps(handshake, indent=2)[:1500]}"
    return f"""You are creating a reusable agent skill in SKILL.md format.

Skill name: {skill_name}
Short description: {description}
Source: {source}

Source material (excerpt):
{source_text[:3000]}
{handshake_note}

Write a complete SKILL.md file with:
- YAML frontmatter (name, description)
- Clear Purpose
- Instructions an agent can follow
- Evaluation criteria
- Provenance section

Keep it practical, grounded in the source, and free of invented data.
Output ONLY the markdown content of the SKILL.md file.
"""


def generate_skill(
    source: str,
    source_text: str,
    skill_name: str,
    description: str,
    project: Optional[str] = None,
    handshake_context: Optional[Dict[str, Any]] = None,
    output_dir: Optional[Path] = None,
) -> Dict[str, Any]:
    """Generate a real SKILL.md package. Uses LLM when available."""
    out = Path(output_dir) if output_dir else SKILLS_OUT
    out.mkdir(parents=True, exist_ok=True)

    slug = skill_name.lower().replace(" ", "-").replace("_", "-")
    skill_dir = out / slug
    skill_dir.mkdir(exist_ok=True)

    provenance = {
        "source": source,
        "generated_at": datetime.utcnow().isoformat() + "Z",
        "project": project or "global",
        "handshake": bool(handshake_context),
        "llm_used": False,
    }
    if handshake_context:
        provenance["handshake_artifacts"] = list(handshake_context.keys())

    skill_md = None
    if HAS_LLM and call_llm and _resolve_provider:
        provider = _resolve_provider()
        if provider.get("provider") != "none":
            prompt = _build_prompt(source, source_text, skill_name, description, handshake_context)
            skill_md = call_llm(prompt, provider, max_tokens=1200)
            if skill_md:
                provenance["llm_used"] = True
                provenance["provider"] = provider.get("provider")

    if not skill_md:
        # Structured fallback so the workflow always produces a usable file
        skill_md = f"""---
name: {skill_name}
description: {description}
---

# {skill_name}

## Purpose
{description}

## Source
Derived from: {source}

## Instructions
1. Ground all answers in the provided source material.
2. Prefer concrete examples and constraints that appear in the source.
3. When handshake context (videos/transcripts) is supplied, reference relevant sections or timestamps.
4. Do not invent PHI, proprietary data, or unsupported claims.

## Evaluation Criteria
- Safety: no invented sensitive data
- Completeness: covers core concepts from the source
- Executability: clear steps an agent can follow
- Maintainability: provenance is recorded

## Provenance
```json
{json.dumps(provenance, indent=2)}
```
"""

    (skill_dir / "SKILL.md").write_text(skill_md, encoding="utf-8")

    meta = {
        "id": slug,
        "name": skill_name,
        "description": description,
        "project": project or "global",
        "source": source,
        "path": str(skill_dir.relative_to(ROOT)),
        "provenance": provenance,
        "tags": ["generated", "skill", project or "global"],
        "llm_used": provenance["llm_used"],
    }
    (skill_dir / "metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")

    return meta


def list_generated_skills(output_dir: Optional[Path] = None) -> List[Dict[str, Any]]:
    """List skills already generated in the catalog."""
    out = Path(output_dir) if output_dir else SKILLS_OUT
    if not out.exists():
        return []
    skills = []
    for d in out.iterdir():
        meta_path = d / "metadata.json"
        if meta_path.exists():
            try:
                skills.append(json.loads(meta_path.read_text(encoding="utf-8")))
            except Exception:
                continue
    return skills


if __name__ == "__main__":
    import sys
    if len(sys.argv) < 3:
        print("Usage: python skill_generation.py <source> <skill_name> [description]")
        sys.exit(1)
    src = sys.argv[1]
    name = sys.argv[2]
    desc = sys.argv[3] if len(sys.argv) > 3 else f"Skill generated from {src}"
    # Simple local demo text
    text = f"Source material for {name} from {src}. Key concepts extracted for agent use."
    result = generate_skill(src, text, name, desc)
    print(json.dumps(result, indent=2))
