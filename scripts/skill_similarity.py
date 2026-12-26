#!/usr/bin/env python3
"""
Similarity and merge-proposal logic for the skill catalog.

Stops catalog bloat by surfacing related skills (even across projects).
Never auto-merges. Always returns a review proposal that a human or policy
gate must approve.

Uses lightweight token overlap (Jaccard) by default so it works offline.
Optionally upgrades to an LLM score when the harness LLM client is available.
"""

from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple
import json
import re
from datetime import datetime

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


def _tokenize(text: str) -> set:
    if not text:
        return set()
    words = re.findall(r"[a-z0-9]+", text.lower())
    return set(w for w in words if len(w) > 2)


def _skill_text(meta: Dict[str, Any]) -> str:
    parts = [
        meta.get("name", ""),
        meta.get("description", ""),
        " ".join(meta.get("tags") or []),
        meta.get("source", ""),
    ]
    return " ".join(p for p in parts if p)


def jaccard_similarity(a: Dict[str, Any], b: Dict[str, Any]) -> float:
    ta = _tokenize(_skill_text(a))
    tb = _tokenize(_skill_text(b))
    if not ta or not tb:
        return 0.0
    inter = len(ta & tb)
    union = len(ta | tb)
    return inter / union if union else 0.0


def llm_similarity_score(a: Dict[str, Any], b: Dict[str, Any]) -> Optional[float]:
    """Ask the configured LLM for a 0-1 similarity score. Returns None if unavailable."""
    if not HAS_LLM or not call_llm or not _resolve_provider:
        return None
    provider = _resolve_provider()
    if provider.get("provider") == "none":
        return None
    prompt = f"""Rate how similar these two agent skills are on a scale from 0.0 (completely different) to 1.0 (near-duplicates that should be merged).

Skill A:
- Name: {a.get('name')}
- Description: {a.get('description')}
- Tags: {a.get('tags')}
- Source: {a.get('source')}

Skill B:
- Name: {b.get('name')}
- Description: {b.get('description')}
- Tags: {b.get('tags')}
- Source: {b.get('source')}

Reply with ONLY a number between 0 and 1 (e.g. 0.82). No explanation.
"""
    try:
        raw = call_llm(prompt, provider, max_tokens=10)
        if not raw:
            return None
        m = re.search(r"0?\.\d+|1\.0|0|1", raw.strip())
        if m:
            return float(m.group(0))
    except Exception:
        pass
    return None


def load_all_skills(output_dir: Optional[Path] = None) -> List[Dict[str, Any]]:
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


def find_similar(
    skill_id: Optional[str] = None,
    skill_meta: Optional[Dict[str, Any]] = None,
    top_k: int = 5,
    threshold: float = 0.25,
    use_llm: bool = False,
    output_dir: Optional[Path] = None,
) -> List[Dict[str, Any]]:
    """Return the most similar skills (excluding itself)."""
    all_skills = load_all_skills(output_dir)
    if skill_meta is None:
        skill_meta = next((s for s in all_skills if s.get("id") == skill_id), None)
        if not skill_meta:
            return []
    results = []
    for other in all_skills:
        if other.get("id") == skill_meta.get("id"):
            continue
        score = jaccard_similarity(skill_meta, other)
        if use_llm:
            llm_score = llm_similarity_score(skill_meta, other)
            if llm_score is not None:
                score = (score + llm_score) / 2
        if score >= threshold:
            results.append({
                "id": other.get("id"),
                "name": other.get("name"),
                "description": other.get("description"),
                "project": other.get("project"),
                "score": round(score, 3),
                "path": other.get("path"),
            })
    results.sort(key=lambda x: x["score"], reverse=True)
    return results[:top_k]


def propose_merge(
    skill_a_id: str,
    skill_b_id: str,
    output_dir: Optional[Path] = None,
) -> Dict[str, Any]:
    """
    Produce a review-only merge proposal.
    Does NOT modify any files. A human or policy gate must approve before any merge.
    """
    skills = {s["id"]: s for s in load_all_skills(output_dir)}
    a = skills.get(skill_a_id)
    b = skills.get(skill_b_id)
    if not a or not b:
        return {"ok": False, "error": "one or both skills not found"}

    score = jaccard_similarity(a, b)
    llm_score = llm_similarity_score(a, b) if HAS_LLM else None
    combined = score if llm_score is None else (score + llm_score) / 2

    same_project = a.get("project") == b.get("project")
    recommended = combined >= 0.65 and (same_project or combined >= 0.85)

    proposal = {
        "ok": True,
        "type": "merge_proposal",
        "requires_review": True,
        "auto_applied": False,
        "skill_a": {"id": a["id"], "name": a.get("name"), "project": a.get("project")},
        "skill_b": {"id": b["id"], "name": b.get("name"), "project": b.get("project")},
        "jaccard": round(score, 3),
        "llm_score": round(llm_score, 3) if llm_score is not None else None,
        "combined_score": round(combined, 3),
        "same_project": same_project,
        "recommended": recommended,
        "reason": (
            "High overlap in name/description/tags; review recommended before merge."
            if recommended else
            "Moderate overlap. Keep separate unless a human confirms they are functionally identical."
        ),
        "proposed_at": datetime.utcnow().isoformat() + "Z",
        "note": "This is a proposal only. No files were modified. Approve via a review gate before any merge.",
    }
    return proposal


if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("Usage: python skill_similarity.py <skill_id> [top_k]")
        sys.exit(0)
    sid = sys.argv[1]
    k = int(sys.argv[2]) if len(sys.argv) > 2 else 5
    print(json.dumps(find_similar(skill_id=sid, top_k=k), indent=2))
