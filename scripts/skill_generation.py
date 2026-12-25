#!/usr/bin/env python3
"""
Parallel skill-generation stage for the Knowledge-to-Experience Harness.

Can run independently or after video generation (handshake mode).
Produces SKILL.md packages (agentskills.io-compatible) plus metadata.
Supports project-scoped skills and basic similarity notes.
"""

from pathlib import Path
from datetime import datetime
from typing import Dict, Any, Optional, List
import json
import hashlib

ROOT = Path(__file__).resolve().parent.parent
SKILLS_OUT = ROOT / "generated" / "skills"


def generate_skill(
    source: str,
    source_text: str,
    skill_name: str,
    description: str,
    project: Optional[str] = None,
    handshake_context: Optional[Dict[str, Any]] = None,
    output_dir: Optional[Path] = None,
) -> Dict[str, Any]:
    """Generate a single SKILL.md package from source material."""
    out = Path(output_dir) if output_dir else SKILLS_OUT
    out.mkdir(parents=True, exist_ok=True)

    slug = skill_name.lower().replace(" ", "-").replace("_", "-")
    skill_dir = out / slug
    skill_dir.mkdir(exist_ok=True)

    # Provenance
    provenance = {
        "source": source,
        "generated_at": datetime.utcnow().isoformat() + "Z",
        "project": project or "global",
        "handshake": bool(handshake_context),
    }
    if handshake_context:
        provenance["handshake_artifacts"] = list(handshake_context.keys())

    # SKILL.md (open agentskills.io style)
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
1. Use the extracted concepts and structure from the source.
2. Prefer concrete examples and constraints present in the source material.
3. When a video or transcript is available (handshake mode), reference relevant timestamps.

## Evaluation Criteria
- Safety: no invented PHI or proprietary data
- Completeness: covers the core concepts of the source
- Executability: clear steps an agent can follow
- Maintainability: provenance recorded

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
        "similarity_notes": [],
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
    # Simple CLI demo
    import sys
    if len(sys.argv) < 3:
        print("Usage: python skill_generation.py <source> <skill_name>")
        sys.exit(1)
    result = generate_skill(sys.argv[1], "demo text", sys.argv[2], "Demo skill")
    print(json.dumps(result, indent=2))
