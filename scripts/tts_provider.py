#!/usr/bin/env python3
"""
Optional TTS provider swap.

Loads config/tts-config.yaml (or K2E_TTS_CONFIG) when present.
Supports:
  - Gemini 3.x Flash TTS via Google Cloud Enterprise / ADC (google-genai)
  - OpenAI TTS (OPENAI_API_KEY)
  - ElevenLabs stub (ELEVENLABS_API_KEY)

Multi-speaker casting: when config contains a `speakers` map, each speaker
is synthesized with its own voice and the segments are concatenated with ffmpeg.

When credentials / libraries are missing, returns None so the caller falls back
to structured metadata.
"""

from pathlib import Path
from typing import Optional, Dict, Any, List
import os
import json
import shutil
import subprocess
import tempfile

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
                return {}
            except Exception:
                return {}
    return {}


def _synthesize_one(text: str, voice: str, provider_cfg: Dict[str, Any], tmp_path: Path) -> Optional[Path]:
    """Synthesize a single text segment. Returns path to audio or None."""
    name = provider_cfg.get("name", "gemini-tts")
    if name == "gemini-tts":
        return _gemini_single(text, voice, provider_cfg, tmp_path)
    if name == "openai":
        return _openai_single(text, voice, provider_cfg, tmp_path)
    return None


def _gemini_single(text: str, voice: str, prov: Dict[str, Any], out_path: Path) -> Optional[Path]:
    try:
        from google import genai  # type: ignore
    except ImportError:
        return None
    project = os.environ.get(prov.get("project_env", "GOOGLE_CLOUD_PROJECT"))
    if not project:
        return None
    model = prov.get("model", "gemini-3.8-flash-tts")
    style = prov.get("style", "calm, warm, professional narrator; measured pace, clear diction")
    location = prov.get("location", "global")
    enterprise = prov.get("enterprise", True)
    text = text[:8000].strip()
    if not text:
        return None
    try:
        client = genai.Client(enterprise=enterprise, project=project, location=location)
        resp = client.models.generate_content(
            model=model,
            contents=[{"role": "user", "parts": [{"text": text, "speech_metadata": {"style": style}}]}],
            config={
                "response_modalities": ["AUDIO"],
                "speech_config": {"voice_config": {"voice": voice}},
            },
        )
        audio_bytes = resp.candidates[0].content.parts[0].inline_data.data
        out_path.parent.mkdir(parents=True, exist_ok=True)
        wav = out_path.with_suffix(".wav")
        wav.write_bytes(audio_bytes)
        return wav
    except Exception:
        return None


def _openai_single(text: str, voice: str, prov: Dict[str, Any], out_path: Path) -> Optional[Path]:
    key = os.environ.get(prov.get("api_key_env", "OPENAI_API_KEY")) or os.environ.get("OPENAI_API_KEY")
    if not key:
        return None
    try:
        from openai import OpenAI  # type: ignore
        client = OpenAI(api_key=key)
        model = prov.get("model", "tts-1")
        resp = client.audio.speech.create(model=model, voice=voice, input=text[:4000])
        out_path.parent.mkdir(parents=True, exist_ok=True)
        resp.stream_to_file(str(out_path))
        return out_path
    except Exception:
        return None


def _concat_audio(segments: List[Path], out_path: Path) -> Optional[Path]:
    if not segments or not shutil.which("ffmpeg"):
        return segments[0] if segments else None
    with tempfile.TemporaryDirectory() as td:
        list_file = Path(td) / "list.txt"
        list_file.write_text("\n".join(f"file '{s}'" for s in segments))
        cmd = ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(list_file), "-c", "copy", str(out_path)]
        try:
            subprocess.run(cmd, capture_output=True, timeout=30)
            return out_path if out_path.exists() else None
        except Exception:
            return None


def synthesize_turns(turns: List[Dict[str, str]], out_path: Path) -> Optional[Dict[str, Any]]:
    """
    Try live TTS. Returns metadata dict with audio path or None.
    Honors multi-speaker casting when config.speakers is present.
    """
    cfg = _load_tts_config()
    speakers_cfg = cfg.get("speakers") or {}
    default_provider = cfg.get("default_provider", "gemini-tts")
    providers = cfg.get("providers", {})

    prov = providers.get(default_provider, {})
    prov = dict(prov)
    prov["name"] = default_provider

    if not turns:
        return None

    # Multi-speaker path
    if speakers_cfg and any(t.get("speaker") for t in turns):
        segments = []
        used_voices = {}
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            for i, turn in enumerate(turns):
                spk = turn.get("speaker", "Narrator")
                text = turn.get("text", "").strip()
                if not text:
                    continue
                spk_cfg = speakers_cfg.get(spk) or speakers_cfg.get(spk.lower()) or {}
                voice = spk_cfg.get("voice") or prov.get("voice", "Kore")
                used_voices[spk] = voice
                seg_path = td_path / f"seg{i}.wav"
                audio = _synthesize_one(text, voice, prov, seg_path)
                if audio:
                    segments.append(audio)
            if not segments:
                return None
            final = _concat_audio(segments, out_path)
            if not final:
                return None
            return {
                "provider": default_provider,
                "audio_path": str(final),
                "multi_speaker": True,
                "voices": used_voices,
                "segments": len(segments),
            }

    # Single-speaker fallback
    text = " ".join(t.get("text", "") for t in turns).strip()
    if not text:
        return None
    voice = prov.get("voice", "Kore")
    audio = _synthesize_one(text, voice, prov, out_path)
    if not audio:
        return None
    return {
        "provider": default_provider,
        "audio_path": str(audio),
        "voice": voice,
        "multi_speaker": False,
    }


def _gemini_tts(turns, out_path, prov):
    return synthesize_turns(turns, out_path)


def _openai_tts(turns, out_path, prov):
    return synthesize_turns(turns, out_path)


def _elevenlabs_tts(turns, out_path, prov):
    return None
