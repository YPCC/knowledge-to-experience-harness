#!/usr/bin/env python3
"""
Optional TTS provider swap.

Loads config/tts-config.yaml (or K2E_TTS_CONFIG) when present.
Supports:
  - Gemini 3.x Flash TTS via Google Cloud Enterprise / ADC (google-genai)
  - OpenAI TTS (OPENAI_API_KEY)
  - ElevenLabs stub (ELEVENLABS_API_KEY)

When credentials / libraries are missing, returns None so the caller falls back
to structured metadata.
"""

from pathlib import Path
from typing import Optional, Dict, Any, List
import os
import json

try:
    import yaml  # type: ignore
except ImportError:
    yaml = None


def _load_tts_config() -> Dict[str, Any]:
    candidates = [
        os.environ.get("K2E_TTS_CONFIG"),
        "config/tts-config.yaml",
        "config/tts-config.example.yaml",
    ]
    for p in candidates:
        if not p:
            continue
        path = Path(p)
        if path.is_file():
            try:
                if yaml:
                    return yaml.safe_load(path.read_text()) or {}
                # minimal fallback if PyYAML not installed
                return {}
            except Exception:
                return {}
    return {}


def synthesize_turns(turns: List[Dict[str, str]], out_path: Path) -> Optional[Dict[str, Any]]:
    """
    Try live TTS. Returns metadata dict with audio path or None.
    """
    cfg = _load_tts_config()
    default = cfg.get("default_provider", "gemini-tts")
    providers = cfg.get("providers", {})

    # Prefer configured default, then fall back in order
    order = [default, "gemini-tts", "openai", "elevenlabs"]
    seen = set()
    for name in order:
        if name in seen:
            continue
        seen.add(name)
        prov = providers.get(name, {})
        if not prov.get("enabled", True):
            continue
        if name == "gemini-tts":
            result = _gemini_tts(turns, out_path, prov)
            if result:
                return result
        elif name == "openai":
            result = _openai_tts(turns, out_path, prov)
            if result:
                return result
        elif name == "elevenlabs":
            result = _elevenlabs_tts(turns, out_path, prov)
            if result:
                return result

    # Environment-only fallbacks (no config file)
    if os.environ.get("GOOGLE_CLOUD_PROJECT") or os.environ.get("GOOGLE_APPLICATION_CREDENTIALS"):
        result = _gemini_tts(turns, out_path, {})
        if result:
            return result
    if os.environ.get("OPENAI_API_KEY"):
        return _openai_tts(turns, out_path, {})
    return None


def _gemini_tts(turns: List[Dict[str, str]], out_path: Path, prov: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    try:
        from google import genai  # type: ignore
    except ImportError:
        return None

    project = os.environ.get(prov.get("project_env", "GOOGLE_CLOUD_PROJECT"))
    if not project:
        return None

    model = prov.get("model", "gemini-3.8-flash-tts")
    voice = prov.get("voice", "Kore")
    style = prov.get("style", "calm, warm, professional narrator; measured pace, clear diction")
    location = prov.get("location", "global")
    enterprise = prov.get("enterprise", True)

    text = " ".join(t.get("text", "") for t in turns).strip()
    if not text:
        return None
    # Keep under a reasonable length for unary calls
    text = text[:8000]

    try:
        client = genai.Client(
            enterprise=enterprise,
            project=project,
            location=location,
        )
        resp = client.models.generate_content(
            model=model,
            contents=[{
                "role": "user",
                "parts": [{
                    "text": text,
                    "speech_metadata": {"style": style},
                }],
            }],
            config={
                "response_modalities": ["AUDIO"],
                "speech_config": {"voice_config": {"voice": voice}},
            },
        )
        audio_bytes = resp.candidates[0].content.parts[0].inline_data.data
        out_path.parent.mkdir(parents=True, exist_ok=True)
        # Gemini returns WAV by default
        wav_path = out_path.with_suffix(".wav") if out_path.suffix.lower() != ".wav" else out_path
        wav_path.write_bytes(audio_bytes)
        return {
            "provider": "gemini-tts",
            "audio_path": str(wav_path),
            "model": model,
            "voice": voice,
            "style": style,
            "enterprise": enterprise,
        }
    except Exception:
        return None


def _openai_tts(turns: List[Dict[str, str]], out_path: Path, prov: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    if not os.environ.get(prov.get("api_key_env", "OPENAI_API_KEY")) and not os.environ.get("OPENAI_API_KEY"):
        return None
    try:
        from openai import OpenAI  # type: ignore
    except ImportError:
        return None
    try:
        client = OpenAI(api_key=os.environ.get(prov.get("api_key_env", "OPENAI_API_KEY")) or os.environ["OPENAI_API_KEY"])
        text = " ".join(t.get("text", "") for t in turns)[:4000]
        model = prov.get("model", "tts-1")
        voice = prov.get("voice", "alloy")
        resp = client.audio.speech.create(model=model, voice=voice, input=text)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        resp.stream_to_file(str(out_path))
        return {"provider": "openai-tts", "audio_path": str(out_path), "model": model, "voice": voice}
    except Exception:
        return None


def _elevenlabs_tts(turns: List[Dict[str, str]], out_path: Path, prov: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    return None
