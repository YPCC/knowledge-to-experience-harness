#!/usr/bin/env python3
"""
OpenHarness-style skill discovery and loading for the Knowledge-to-Experience Harness.

Skills are Markdown files (docs/skills/*.md or skills/**/SKILL.md).
Loaded on demand by name or simple keyword relevance.
Compatible with existing skill documents; no format changes required.
"""

from pathlib import Path
from typing import List, Dict, Any, Optional
import re

ROOT = Path(__file__).resolve().parent.parent

SKILL_DIRS = [
    ROOT / "docs" / "skills",
    ROOT / "skills",
]


def _parse_frontmatter(content: str) -> tuple[Dict[str, Any], str]:
    """Very light frontmatter support (optional)."""
    if content.startswith("---"):
        end = content.find("---", 3)
        if end != -1:
            fm_text = content[3:end].strip()
            body = content[end + 3 :].strip()
            meta = {}
            for line in fm_text.splitlines():
                if ":" in line:
                    k, v = line.split(":", 1)
                    meta[k.strip()] = v.strip()
            return meta, body
    return {}, content


def discover_skills() -> List[Dict[str, Any]]:
    """Scan known directories for skill markdown files."""
    skills = []
    seen = set()

    for base in SKILL_DIRS:
        if not base.exists():
            continue
        for path in base.rglob("*.md"):
            # Prefer SKILL.md or top-level skill files
            if path.name.lower() not in ("skill.md", "readme.md") and base.name == "skills":
                # still include any .md under skills/
                pass
            rel = path.relative_to(ROOT)
            key = str(rel)
            if key in seen:
                continue
            seen.add(key)

            try:
                raw = path.read_text(encoding="utf-8")
            except Exception:
                continue
            meta, body = _parse_frontmatter(raw)
            name = meta.get("name") or path.stem
            description = meta.get("description") or _first_paragraph(body)

            skills.append({
                "name": name,
                "path": str(rel),
                "description": description[:400],
                "source": "docs" if "docs" in str(path) else "skills",
            })
    return skills


def _first_paragraph(text: str) -> str:
    lines = [ln.strip() for ln in text.splitlines() if ln.strip() and not ln.startswith("#")]
    return " ".join(lines[:4]) if lines else ""


def load_skill(name: str) -> Optional[Dict[str, Any]]:
    """Load a skill by name (stem or exact)."""
    name_lower = name.lower().replace(" ", "-")
    for skill in discover_skills():
        if skill["name"].lower() == name_lower or skill["path"].endswith(f"{name}.md"):
            path = ROOT / skill["path"]
            if path.exists():
                raw = path.read_text(encoding="utf-8")
                meta, body = _parse_frontmatter(raw)
                return {
                    **skill,
                    "content": body,
                    "full": raw,
                    "meta": meta,
                }
    return None


def get_relevant_skills(query: str, limit: int = 3) -> List[Dict[str, Any]]:
    """Simple keyword relevance scoring."""
    if not query:
        return discover_skills()[:limit]
    q = query.lower()
    scored = []
    for skill in discover_skills():
        text = (skill["name"] + " " + skill["description"]).lower()
        score = sum(1 for word in q.split() if word in text)
        if score > 0:
            scored.append((score, skill))
    scored.sort(key=lambda x: -x[0])
    return [s for _, s in scored[:limit]] or discover_skills()[:limit]


if __name__ == "__main__":
    print("Discovered skills:")
    for s in discover_skills():
        print(f"  - {s['name']} ({s['path']})")
