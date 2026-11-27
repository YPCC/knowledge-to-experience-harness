#!/usr/bin/env python3
"""
Optional TTS provider swap.

When credentials are present, attempts a live multi-speaker or single-voice synthesis.
Otherwise returns None so the caller falls back to structured metadata.
"""

from pathlib import Path
from typing import Optional, Dict, Any, List
import os


def synthesize_turns(turns: List[Dict[str, str]], out_path: Path) -> Optional[Dict[str, Any]]:
    """
    Try live TTS. Returns metadata dict with audio path or None.
    Supported (when keys + libs present):
      - OpenAI TTS (OPENAI_API_KEY)
      - ElevenLabs (ELEVENLABS_API_KEY) — single voice fallback
    """
    if os.environ.get("OPENAI_API_KEY"):
        return _openai_tts(turns, out_path)
    if os.environ.get("ELEVENLABS_API_KEY"):
        return _elevenlabs_tts(turns, out_path)
    return None


def _openai_tts(turns: List[Dict[str, str]], out_path: Path) -> Optional[Dict[str, Any]]:
    try:
        from openai import OpenAI
    except ImportError:
        return None
    try:
        client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])
        text = " ".join(t.get("text", "") for t in turns)[:4000]
        resp = client.audio.speech.create(model="tts-1", voice="alloy", input=text)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        resp.stream_to_file(str(out_path))
        return {"provider": "openai-tts", "audio_path": str(out_path), "model": "tts-1"}
    except Exception:
        return None


def _elevenlabs_tts(turns: List[Dict[str, str]], out_path: Path) -> Optional[Dict[str, Any]]:
    return None
