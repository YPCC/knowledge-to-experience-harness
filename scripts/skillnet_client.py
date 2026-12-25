#!/usr/bin/env python3
"""
SkillNet integration for the Knowledge-to-Experience Harness.

Wraps the official skillnet-ai SDK (when installed) so the harness can:
- Search the public SkillNet catalog
- Download skills into the local catalog
- Analyze the local generated/skills directory (build graph/index)
- Route a task against the local catalog
- Evaluate a skill

Falls back gracefully if skillnet-ai is not installed or credentials are missing.

Optional: notes on publishing the same SKILL.md packages to JFrog Artifactory Skills repositories.
"""

from pathlib import Path
from typing import Dict, Any, Optional, List
import json
import os
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_SKILLS_DIR = ROOT / "generated" / "skills"

try:
    from skillnet_ai import SkillNetClient
    HAS_SKILLNET = True
except ImportError:
    HAS_SKILLNET = False
    SkillNetClient = None


def _client() -> Optional[Any]:
    if not HAS_SKILLNET:
        return None
    # SkillNetClient reads OPENAI_API_KEY / base_url / etc. from environment
    try:
        return SkillNetClient()
    except Exception:
        return None


def skillnet_status() -> Dict[str, Any]:
    """Report whether SkillNet is available and what features can run."""
    status = {
        "installed": HAS_SKILLNET,
        "client_ready": False,
        "search_available": HAS_SKILLNET,  # public search needs no key
        "advanced_available": False,       # create/evaluate/analyze/route need model endpoint
        "skills_dir": str(DEFAULT_SKILLS_DIR),
        "notes": [],
    }
    if not HAS_SKILLNET:
        status["notes"].append("Install with: pip install skillnet-ai")
        status["notes"].append("For graph/route: pip install 'skillnet-ai[graph]' and configure an OpenAI-compatible endpoint")
        return status

    client = _client()
    status["client_ready"] = client is not None
    # Heuristic: advanced features need an API key or base URL
    has_key = bool(os.environ.get("OPENAI_API_KEY") or os.environ.get("SKILLNET_API_KEY"))
    status["advanced_available"] = has_key
    if not has_key:
        status["notes"].append("Set OPENAI_API_KEY (or SKILLNET_API_KEY) for evaluate / analyze / route")
    return status


def search_public(query: str, limit: int = 5, mode: str = "keyword") -> Dict[str, Any]:
    """Search the public SkillNet catalog. Works without API key."""
    if not HAS_SKILLNET:
        return {"error": "skillnet-ai not installed", "hint": "pip install skillnet-ai"}
    client = _client()
    if client is None:
        return {"error": "could not create SkillNetClient"}
    try:
        results = client.search(q=query, limit=limit, mode=mode)
        # Normalize to simple dicts
        out = []
        for r in results or []:
            if hasattr(r, "__dict__"):
                out.append({k: v for k, v in r.__dict__.items() if not k.startswith("_")})
            elif isinstance(r, dict):
                out.append(r)
            else:
                out.append({"raw": str(r)})
        return {"ok": True, "query": query, "results": out}
    except Exception as e:
        return {"error": str(e)}


def download_skill(url: str, dest_dir: Optional[str] = None) -> Dict[str, Any]:
    """Download a skill from a SkillNet / GitHub URL into the local catalog."""
    if not HAS_SKILLNET:
        return {"error": "skillnet-ai not installed"}
    client = _client()
    if client is None:
        return {"error": "could not create SkillNetClient"}
    dest = Path(dest_dir) if dest_dir else DEFAULT_SKILLS_DIR
    dest.mkdir(parents=True, exist_ok=True)
    try:
        path = client.download(url=url, target_dir=str(dest))
        return {"ok": True, "url": url, "local_path": str(path) if path else None}
    except Exception as e:
        return {"error": str(e)}


def analyze_local(skills_dir: Optional[str] = None) -> Dict[str, Any]:
    """Build SkillNet index / relationship graph for the local catalog.
    Requires model endpoint (advanced feature).
    """
    if not HAS_SKILLNET:
        return {"error": "skillnet-ai not installed"}
    client = _client()
    if client is None:
        return {"error": "could not create SkillNetClient"}
    d = Path(skills_dir) if skills_dir else DEFAULT_SKILLS_DIR
    if not d.exists():
        return {"error": f"skills directory not found: {d}"}
    try:
        analysis = client.analyze(str(d))
        # analysis object varies; capture what we can
        info = {"ok": True, "skills_dir": str(d)}
        for attr in ("index_dir", "skill_count", "relation_counts"):
            if hasattr(analysis, attr):
                info[attr] = getattr(analysis, attr)
        return info
    except Exception as e:
        return {"error": str(e), "hint": "analyze requires a configured model endpoint"}


def route_task(task: str, skills_dir: Optional[str] = None, k: int = 5) -> Dict[str, Any]:
    """Route a task against the local SkillNet index. Requires prior analyze + model endpoint."""
    if not HAS_SKILLNET:
        return {"error": "skillnet-ai not installed"}
    client = _client()
    if client is None:
        return {"error": "could not create SkillNetClient"}
    d = Path(skills_dir) if skills_dir else DEFAULT_SKILLS_DIR
    index_dir = d / ".skillnet"
    if not index_dir.exists():
        return {"error": "local index not found", "hint": "run analyze_local first"}
    try:
        recs = client.route(task=task, index_dir=str(index_dir), k=k)
        out = []
        for r in recs or []:
            if hasattr(r, "__dict__"):
                out.append({k: v for k, v in r.__dict__.items() if not k.startswith("_")})
            elif isinstance(r, dict):
                out.append(r)
            else:
                out.append({"raw": str(r)})
        return {"ok": True, "task": task, "recommendations": out}
    except Exception as e:
        return {"error": str(e)}


def evaluate_skill(path: str) -> Dict[str, Any]:
    """Evaluate a local skill (or GitHub URL). Requires model endpoint."""
    if not HAS_SKILLNET:
        return {"error": "skillnet-ai not installed"}
    client = _client()
    if client is None:
        return {"error": "could not create SkillNetClient"}
    try:
        result = client.evaluate(target=path)
        if hasattr(result, "__dict__"):
            return {"ok": True, "evaluation": {k: v for k, v in result.__dict__.items() if not k.startswith("_")}}
        return {"ok": True, "evaluation": result}
    except Exception as e:
        return {"error": str(e)}


def jfrog_publish_hint(skill_folder: str, repo: str = "skills-local") -> Dict[str, Any]:
    """Return the exact JFrog CLI command to publish a generated skill.
    Does not execute the publish (requires jf CLI + configured Artifactory).
    """
    folder = Path(skill_folder)
    if not (folder / "SKILL.md").exists():
        return {"error": "SKILL.md not found in folder", "folder": str(folder)}
    cmd = f"jf agent skills publish {folder} --repo {repo}"
    return {
        "ok": True,
        "command": cmd,
        "notes": [
            "Requires JFrog CLI >= 2.98.0 and a configured Skills repository",
            "Version is read from SKILL.md frontmatter (add version: x.y.z if missing)",
            "Optional: evidence signing and Xray scanning via AI Catalog",
        ],
    }


if __name__ == "__main__":
    print(json.dumps(skillnet_status(), indent=2))
    if len(sys.argv) > 1 and sys.argv[1] == "search" and len(sys.argv) > 2:
        print(json.dumps(search_public(sys.argv[2]), indent=2))
