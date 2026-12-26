#!/usr/bin/env python3
"""
Knowledge-to-Experience Cloud Plugin (MCP Server)

Turns any source (GitHub URL, paper URL, document text, or file) into short educational videos
or reusable agent skills.

By default generates Executive (business overview) and Technical (architecture) videos.
Video types can be overridden via the instruction/prompt.

Skill generation is available as a parallel or handshake stage via generate_skills.
SkillNet integration (search public catalog, analyze/route local catalog) is available
when skillnet-ai is installed.

Optional visual backends (video-shotcraft, open-capture) are discovered via skills and
recommended when the instruction requests cinematic or interactive treatment.

Run as MCP server (stdio or HTTP):
  python cloud-plugin/server.py

Or with FastMCP HTTP for cloud:
  fastmcp run cloud-plugin/server.py --transport sse --port 8000
"""

import json
import os
import sys
from pathlib import Path
from datetime import datetime
from typing import Optional, List, Dict, Any

# Skill discovery & memory (OpenHarness-style)
try:
    from skills_manager import discover_skills, load_skill, get_relevant_skills
    from memory_layer import append_memory, get_memory, set_preference, get_preferences
    HAS_SKILLS_MEMORY = True
except ImportError:
    HAS_SKILLS_MEMORY = False
    discover_skills = load_skill = get_relevant_skills = None
    append_memory = get_memory = set_preference = get_preferences = None

try:
    from agent_loop import run_agent_loop, _resolve_provider
    HAS_AGENT = True
except ImportError:
    HAS_AGENT = False
    run_agent_loop = _resolve_provider = None

# Ensure we can import from the repo's scripts/
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

try:
    from generation_stages import run_stages
    from evaluation import run_evaluation
except ImportError as e:
    print(f"Warning: could not import generation stages: {e}")
    run_stages = None
    run_evaluation = None

try:
    from skill_generation import generate_skill, list_generated_skills
    HAS_SKILL_GEN = True
except ImportError as e:
    print(f"Warning: skill_generation not available: {e}")
    HAS_SKILL_GEN = False
    generate_skill = list_generated_skills = None

try:
    from skillnet_client import (
        skillnet_status,
        search_public,
        download_skill,
        analyze_local,
        route_task,
        evaluate_skill,
        jfrog_publish_hint,
    )
    HAS_SKILLNET = True
except ImportError as e:
    print(f"Warning: skillnet_client not available: {e}")
    HAS_SKILLNET = False
    skillnet_status = search_public = download_skill = analyze_local = route_task = evaluate_skill = jfrog_publish_hint = None

try:
    from fastmcp import FastMCP
except ImportError:
    print("fastmcp not installed. Install with: pip install fastmcp")
    sys.exit(1)

mcp = FastMCP(
    name="Knowledge-to-Experience Harness",
    instructions=(
        "Generate short educational/demo videos (executive + technical by default) "
        "or reusable agent skills from any source: GitHub repository, paper, document, or raw text. "
        "Provide a source URL or text and an optional instruction. "
        "Use generate_videos for video pipeline and generate_skills for parallel or handshake skill generation. "
        "SkillNet tools (skillnet_status, skillnet_search, skillnet_analyze, skillnet_route) are available when skillnet-ai is installed. "
        "Optional visual skills (video-shotcraft, open-capture) are available for cinematic or interactive treatment."
    ),
)

DEFAULT_VIDEOS = [
    {
        "id": "executive",
        "title": "Executive Overview",
        "type": "overview",
        "duration": "45–60s",
        "outline": "Problem context, key capabilities, business value, and high-level outcomes for decision-makers."
    },
    {
        "id": "technical",
        "title": "Technical Deep Dive",
        "type": "technical",
        "duration": "50–70s",
        "outline": "System structure, core components, data flow, architecture, and integration points."
    },
]

OPTIONAL_VISUAL_KEYWORDS = {
    "video-shotcraft": [
        "cinematic", "product promo", "launch film", "shotcraft", "promo video",
        "ink press", "text-as-mask", "deck-deal-flyin", "exploded-view",
    ],
    "open-capture": [
        "walkthrough", "record clicks", "interactive demo", "click-through",
        "click through", "show the ui", "capture the running", "pr demo",
        "screen capture", "click capture",
    ],
}

def _detect_optional_visuals(instruction: Optional[str]) -> List[str]:
    """Return skill names recommended by the instruction."""
    if not instruction:
        return []
    instr = instruction.lower()
    recommended = []
    for skill, keywords in OPTIONAL_VISUAL_KEYWORDS.items():
        if any(k in instr for k in keywords):
            recommended.append(skill)
    return recommended

def _select_videos(instruction: Optional[str]) -> List[Dict[str, Any]]:
    """Select video types based on instruction; default to executive + technical."""
    if not instruction:
        return DEFAULT_VIDEOS
    instr = instruction.lower()
    selected = []
    if any(k in instr for k in ["executive", "business", "overview", "summary", "decision"]):
        selected.append(DEFAULT_VIDEOS[0])
    if any(k in instr for k in ["technical", "architecture", "deep dive", "deep-dive", "how it works", "engineering"]):
        selected.append(DEFAULT_VIDEOS[1])
    if "dialogue" in instr or "conversation" in instr:
        selected.append({
            "id": "dialogue",
            "title": "Concept Dialogue",
            "type": "dialogue",
            "duration": "55–75s",
            "outline": "Multi-speaker conversation exploring trade-offs and design rationale."
        })
    if "how it works" in instr or "walkthrough" in instr:
        selected.append({
            "id": "howitworks",
            "title": "How It Works",
            "type": "walkthrough",
            "duration": "40–55s",
            "outline": "Step-by-step walkthrough of the primary workflow."
        })
    return selected or DEFAULT_VIDEOS

def _fetch_source_text(source: str) -> str:
    """Best-effort text extraction from URL or raw text."""
    if source.startswith(("http://", "https://")):
        try:
            import httpx
            with httpx.Client(timeout=30.0, follow_redirects=True) as client:
                r = client.get(source)
                r.raise_for_status()
                content = r.text
                if "github.com" in source and "/raw/" not in source:
                    content = f"Source URL: {source}\n\n{content[:8000]}"
                return content[:20000]
        except Exception as e:
            return f"[Could not fetch {source}: {e}]"
    return source[:20000]

@mcp.tool
def generate_videos(
    source: str,
    instruction: Optional[str] = None,
    output_dir: Optional[str] = None,
) -> Dict[str, Any]:
    """Generate educational videos from a source."""
    if run_stages is None:
        return {"error": "Generation stages not available. Run from the repository root."}

    out = Path(output_dir or os.environ.get("K2E_OUTPUT_DIR", "/tmp/k2e-generated"))
    out.mkdir(parents=True, exist_ok=True)

    source_text = _fetch_source_text(source)
    videos_to_make = _select_videos(instruction)
    optional_visuals = _detect_optional_visuals(instruction)

    results = []
    for item in videos_to_make:
        stem = Path(source.split("/")[-1] or "source").stem
        item = dict(item)
        item["title"] = f"{stem} · {item['title']}"

        stage_result = run_stages(item, source_text, out)
        vid_id = stage_result["id"]
        script = stage_result["script"]
        voice = stage_result["voice"]

        eval_result = {}
        if run_evaluation:
            eval_result = run_evaluation(vid_id, script, voice.get("turns", []), source_text, out)

        meta = {
            "id": vid_id,
            "title": item["title"],
            "type": item["type"],
            "description": item["outline"],
            "duration": item["duration"],
            "source": source,
            "instruction": instruction or "default (executive + technical)",
            "generated_at": datetime.utcnow().isoformat() + "Z",
            "status": "ready",
            "tags": [item["type"], "generated", "harness", "cloud-plugin"],
            "transcript": voice.get("turns", []),
            "speakers": voice.get("speakers", []),
            "evaluation": eval_result,
            "video_path": stage_result.get("video_path"),
            "artifacts_dir": str(out),
        }
        meta_path = out / f"{vid_id}.metadata.json"
        meta_path.write_text(json.dumps(meta, indent=2))
        results.append(meta)

    note = "Videos are short title-card assemblies. Configure LLM + TTS for full narration."
    if optional_visuals:
        note += (
            f" Optional visual skills recommended by instruction: {', '.join(optional_visuals)}. "
            "Load them with get_skill or relevant_skills. Upstream tools must be installed separately "
            "(see docs/optional-visual-tools.md)."
        )

    return {
        "ok": True,
        "source": source,
        "instruction": instruction,
        "videos": results,
        "optional_visual_skills": optional_visuals,
        "output_dir": str(out),
        "note": note,
    }

@mcp.tool
def generate_skills(
    source: str,
    skill_name: str,
    description: Optional[str] = None,
    project: Optional[str] = None,
    handshake_context: Optional[str] = None,
    output_dir: Optional[str] = None,
) -> Dict[str, Any]:
    """Generate a reusable agent skill (SKILL.md) from a source.

    Independent mode by default. Pass handshake_context (JSON string of video/transcript info)
    to run in handshake mode after videos have been generated.
    Uses the configured LLM when available; falls back to a structured template otherwise.
    """
    if not HAS_SKILL_GEN or generate_skill is None:
        return {"error": "skill_generation module not available"}

    source_text = _fetch_source_text(source)
    desc = description or f"Skill generated from {source}"
    handshake = None
    if handshake_context:
        try:
            handshake = json.loads(handshake_context)
        except Exception:
            handshake = {"raw": handshake_context}

    out = Path(output_dir) if output_dir else None
    result = generate_skill(
        source=source,
        source_text=source_text,
        skill_name=skill_name,
        description=desc,
        project=project,
        handshake_context=handshake,
        output_dir=out,
    )
    return {
        "ok": True,
        "skill": result,
        "note": "Skill written to generated/skills/. LLM used when credentials are present.",
    }

@mcp.tool
def list_generated_skills_tool(output_dir: Optional[str] = None) -> Dict[str, Any]:
    """List skills already generated in the catalog."""
    if not HAS_SKILL_GEN or list_generated_skills is None:
        return {"error": "skill_generation module not available"}
    out = Path(output_dir) if output_dir else None
    return {"skills": list_generated_skills(out)}

@mcp.tool
def find_similar_skills(skill_id: str, top_k: int = 5, use_llm: bool = False, output_dir: Optional[str] = None) -> Dict[str, Any]:
    """Find skills similar to the given skill_id (review-only; never auto-merges)."""
    try:
        from skill_similarity import find_similar
    except ImportError:
        return {"error": "skill_similarity module not available"}
    out = Path(output_dir) if output_dir else None
    related = find_similar(skill_id=skill_id, top_k=top_k, use_llm=use_llm, output_dir=out)
    return {"ok": True, "skill_id": skill_id, "related": related, "note": "Review proposals only. No automatic merge."}

# ---------- SkillNet integration tools ----------

@mcp.tool
def skillnet_status_tool() -> Dict[str, Any]:
    """Report SkillNet installation and feature availability."""
    if not HAS_SKILLNET or skillnet_status is None:
        return {"error": "skillnet_client not available", "hint": "pip install skillnet-ai"}
    return skillnet_status()

@mcp.tool
def skillnet_search(query: str, limit: int = 5, mode: str = "keyword") -> Dict[str, Any]:
    """Search the public SkillNet catalog (no API key required)."""
    if not HAS_SKILLNET or search_public is None:
        return {"error": "skillnet_client not available"}
    return search_public(query, limit, mode)

@mcp.tool
def skillnet_download(url: str, dest_dir: Optional[str] = None) -> Dict[str, Any]:
    """Download a skill from SkillNet/GitHub into the local catalog."""
    if not HAS_SKILLNET or download_skill is None:
        return {"error": "skillnet_client not available"}
    return download_skill(url, dest_dir)

@mcp.tool
def skillnet_analyze(skills_dir: Optional[str] = None) -> Dict[str, Any]:
    """Analyze local catalog and build SkillNet relationship graph/index.
    Requires skillnet-ai[graph] and a configured model endpoint.
    """
    if not HAS_SKILLNET or analyze_local is None:
        return {"error": "skillnet_client not available"}
    return analyze_local(skills_dir)

@mcp.tool
def skillnet_route(task: str, skills_dir: Optional[str] = None, k: int = 5) -> Dict[str, Any]:
    """Route a task against the local SkillNet index (run analyze first)."""
    if not HAS_SKILLNET or route_task is None:
        return {"error": "skillnet_client not available"}
    return route_task(task, skills_dir, k)

@mcp.tool
def skillnet_evaluate(path: str) -> Dict[str, Any]:
    """Evaluate a local skill path or GitHub skill URL."""
    if not HAS_SKILLNET or evaluate_skill is None:
        return {"error": "skillnet_client not available"}
    return evaluate_skill(path)

@mcp.tool
def jfrog_publish_command(skill_folder: str, repo: str = "skills-local") -> Dict[str, Any]:
    """Return the exact JFrog CLI command to publish a generated skill folder.
    Does not execute the publish.
    """
    if not HAS_SKILLNET or jfrog_publish_hint is None:
        return {"error": "skillnet_client not available"}
    return jfrog_publish_hint(skill_folder, repo)

# ---------- remaining original tools ----------

@mcp.tool
def list_default_video_types() -> Dict[str, Any]:
    """Return the default video types produced by the plugin."""
    return {
        "default": DEFAULT_VIDEOS,
        "available_keywords": [
            "executive", "business", "technical", "architecture", "dialogue",
            "how it works", "walkthrough",
            "cinematic", "product promo", "shotcraft",
            "interactive demo", "click-through", "record clicks",
        ],
        "optional_visual_skills": list(OPTIONAL_VISUAL_KEYWORDS.keys()),
    }

@mcp.tool
def list_skills() -> Dict[str, Any]:
    """List all discovered skills (docs/skills and skills/)."""
    if not HAS_SKILLS_MEMORY:
        return {"error": "skills_manager not available"}
    return {"skills": discover_skills()}

@mcp.tool
def get_skill(name: str) -> Dict[str, Any]:
    """Load a full skill document by name."""
    if not HAS_SKILLS_MEMORY:
        return {"error": "skills_manager not available"}
    skill = load_skill(name)
    if not skill:
        return {"error": f"Skill '{name}' not found", "available": [s["name"] for s in discover_skills()]}
    return skill

@mcp.tool
def relevant_skills(query: str, limit: int = 3) -> Dict[str, Any]:
    """Return skills most relevant to a natural-language query."""
    if not HAS_SKILLS_MEMORY:
        return {"error": "skills_manager not available"}
    return {"query": query, "skills": get_relevant_skills(query, limit)}

@mcp.tool
def memory_append(note: str, category: str = "general") -> Dict[str, Any]:
    """Append a persistent note to the harness memory."""
    if not HAS_SKILLS_MEMORY:
        return {"error": "memory_layer not available"}
    return append_memory(note, category)

@mcp.tool
def memory_get(limit: int = 20) -> Dict[str, Any]:
    """Retrieve recent memory notes."""
    if not HAS_SKILLS_MEMORY:
        return {"error": "memory_layer not available"}
    return get_memory(limit)

@mcp.tool
def memory_set_preference(key: str, value: str) -> Dict[str, Any]:
    """Store a named preference."""
    if not HAS_SKILLS_MEMORY:
        return {"error": "memory_layer not available"}
    return set_preference(key, value)

@mcp.tool
def memory_get_preferences() -> Dict[str, Any]:
    """Return all stored preferences."""
    if not HAS_SKILLS_MEMORY:
        return {"error": "memory_layer not available"}
    return get_preferences()

@mcp.tool
def generate_with_agent(
    source: str,
    instruction: Optional[str] = None,
    output_dir: Optional[str] = None,
) -> Dict[str, Any]:
    """Phase 3 agent loop: resolve configured LLM provider and generate."""
    if not HAS_AGENT or run_agent_loop is None:
        return {"error": "agent_loop not available"}
    source_text = _fetch_source_text(source)
    out = Path(output_dir) if output_dir else None
    return run_agent_loop(source, source_text, instruction, out)

@mcp.tool
def resolve_llm_provider() -> Dict[str, Any]:
    """Report which LLM provider the agent loop would use (no secrets)."""
    if not HAS_AGENT or _resolve_provider is None:
        return {"error": "agent_loop not available"}
    return _resolve_provider()

if __name__ == "__main__":
    mcp.run()
