#!/usr/bin/env python3
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
"""
Lightweight agent loop for the Knowledge-to-Experience Harness (Phase 3).

Wraps the existing generation stages in a simple decide → act → observe cycle.
Provider-agnostic: uses the configured LLM backend when available, otherwise falls back
to the existing keyword-based video selection.

Configurable CSPs / providers: Gemini, Vertex, Grok/xAI, OpenAI, Claude, AWS Bedrock.
"""

from typing import Dict, Any, List, Optional
import json
import os

try:
    from generation_stages import run_stages
    from evaluation import run_evaluation
except ImportError:
    run_stages = None
    run_evaluation = None

try:
    from skills_manager import get_relevant_skills, load_skill
    from memory_layer import append_memory, get_preferences
    HAS_SKILLS = True
except ImportError:
    HAS_SKILLS = False


def _resolve_provider() -> Dict[str, Any]:
    preferred = os.environ.get("K2E_LLM_PROVIDER", "").lower()
    candidates = []
    if preferred:
        candidates.append(preferred)
    candidates.extend(["grok", "gemini", "vertex", "openai", "claude", "bedrock"])
    info = {"provider": "none", "model": None, "reason": "no credentials found"}
    for p in candidates:
        if p == "grok" and os.environ.get("XAI_API_KEY"):
            info = {"provider": "grok", "model": os.environ.get("XAI_MODEL", "grok-4"), "reason": "XAI_API_KEY present"}
            break
        if p == "gemini" and (os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")):
            info = {"provider": "gemini", "model": os.environ.get("GEMINI_MODEL", "gemini-2.5-flash"), "reason": "GEMINI_API_KEY present"}
            break
        if p == "vertex" and os.environ.get("GOOGLE_CLOUD_PROJECT") and os.environ.get("GOOGLE_GENAI_USE_VERTEXAI", "").lower() in ("1", "true", "yes"):
            info = {"provider": "vertex", "model": os.environ.get("VERTEX_MODEL", "gemini-2.5-flash"), "reason": "Vertex ADC / project set"}
            break
        if p == "openai" and os.environ.get("OPENAI_API_KEY"):
            info = {"provider": "openai", "model": os.environ.get("OPENAI_MODEL", "gpt-4o"), "reason": "OPENAI_API_KEY present"}
            break
        if p == "claude" and os.environ.get("ANTHROPIC_API_KEY"):
            info = {"provider": "claude", "model": os.environ.get("ANTHROPIC_MODEL", "claude-3-5-sonnet-20241022"), "reason": "ANTHROPIC_API_KEY present"}
            break
        if p == "bedrock" and (os.environ.get("AWS_DEFAULT_REGION") or os.environ.get("AWS_REGION")):
            info = {"provider": "bedrock", "model": os.environ.get("BEDROCK_MODEL_ID", "anthropic.claude-3-5-sonnet-20241022-v2:0"), "reason": "AWS region set (credentials via IAM/chain)"}
            break
    return info


def _llm_decide_videos(source_text: str, instruction: Optional[str], provider_info: Dict[str, Any]) -> Optional[List[Dict[str, Any]]]:
    try:
        from llm_client import call_llm
    except ImportError:
        return None
    prompt = (
        "You are planning short educational videos. "
        "Given the source excerpt and user instruction, return a JSON array of 1-3 video objects. "
        "Each object must have: id, title, type (overview|technical|dialogue|walkthrough), duration, outline. "
        "Reply with ONLY valid JSON.\n\n"
        f"Instruction: {instruction or 'executive and technical'}\n\n"
        f"Source excerpt:\n{(source_text or '')[:1500]}"
    )
    raw = call_llm(prompt, provider_info, max_tokens=600)
    if not raw:
        return None
    try:
        start = raw.find("[")
        end = raw.rfind("]") + 1
        if start >= 0 and end > start:
            raw = raw[start:end]
        data = json.loads(raw)
        if isinstance(data, list) and data:
            return data
    except Exception:
        pass
    return None


def run_agent_loop(
    source: str,
    source_text: str,
    instruction: Optional[str] = None,
    output_dir: Optional[Path] = None,
    max_steps: int = 4,
) -> Dict[str, Any]:
    if run_stages is None:
        return {"error": "generation stages not available"}
    out = Path(output_dir or os.environ.get("K2E_OUTPUT_DIR", "/tmp/k2e-generated"))
    out.mkdir(parents=True, exist_ok=True)
    provider_info = _resolve_provider()
    trace = [{"step": "resolve_provider", "info": provider_info}]
    skill_context = []
    if HAS_SKILLS and instruction:
        skill_context = get_relevant_skills(instruction, limit=2)
        trace.append({"step": "skills", "relevant": [s["name"] for s in skill_context]})
    prefs = get_preferences() if HAS_SKILLS else {}
    if prefs:
        trace.append({"step": "memory_prefs", "keys": list(prefs.keys())})
    decided = _llm_decide_videos(source_text, instruction, provider_info)
    if decided is None:
        decided = _keyword_select(instruction)
        trace.append({"step": "decide", "method": "keyword_fallback", "count": len(decided)})
    else:
        trace.append({"step": "decide", "method": f"llm:{provider_info['provider']}", "count": len(decided)})
    results = []
    for i, item in enumerate(decided[:max_steps]):
        stage_result = run_stages(item, source_text, out)
        vid_id = stage_result["id"]
        script = stage_result["script"]
        voice = stage_result["voice"]
        eval_result = {}
        if run_evaluation:
            eval_result = run_evaluation(vid_id, script, voice.get("turns", []), source_text, out)
        meta = {
            "id": vid_id,
            "title": item.get("title"),
            "type": item.get("type"),
            "evaluation": eval_result,
            "video_path": stage_result.get("video_path"),
        }
        results.append(meta)
        trace.append({"step": f"generate_{i}", "id": vid_id, "type": item.get("type")})
        if HAS_SKILLS:
            append_memory(f"Generated {vid_id} ({item.get('type')}) from source via agent loop", category="generation")
    return {
        "ok": True,
        "provider": provider_info,
        "trace": trace,
        "videos": results,
        "output_dir": str(out),
        "note": "Agent loop completed. Live LLM used when available; otherwise keyword fallback.",
    }


def _keyword_select(instruction: Optional[str]) -> List[Dict[str, Any]]:
    default = [
        {"id": "executive", "title": "Executive Overview", "type": "overview", "duration": "45–60s", "outline": "Business value and high-level outcomes."},
        {"id": "technical", "title": "Technical Deep Dive", "type": "technical", "duration": "50–70s", "outline": "Architecture and integration points."},
    ]
    if not instruction:
        return default
    instr = instruction.lower()
    selected = []
    if any(k in instr for k in ["executive", "business", "overview"]):
        selected.append(default[0])
    if any(k in instr for k in ["technical", "architecture", "deep"]):
        selected.append(default[1])
    if "dialogue" in instr:
        selected.append({"id": "dialogue", "title": "Concept Dialogue", "type": "dialogue", "duration": "55–75s", "outline": "Multi-speaker exploration."})
    return selected or default


if __name__ == "__main__":
    print(json.dumps(_resolve_provider(), indent=2))
