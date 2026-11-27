#!/usr/bin/env python3
"""
Simple persistent memory layer for Knowledge-to-Experience sessions.

Stores notes about sources, preferred styles, past decisions, and generation preferences.
Default location: memory/MEMORY.md (or JSON sidecar).
OpenHarness-inspired but lightweight and optional.
"""

from pathlib import Path
from datetime import datetime
from typing import Dict, Any, Optional
import json

ROOT = Path(__file__).resolve().parent.parent
MEMORY_DIR = ROOT / "memory"
MEMORY_MD = MEMORY_DIR / "MEMORY.md"
MEMORY_JSON = MEMORY_DIR / "memory.json"


def _ensure_dir():
    MEMORY_DIR.mkdir(exist_ok=True)


def append_memory(note: str, category: str = "general") -> Dict[str, Any]:
    """Append a timestamped note to MEMORY.md and update JSON index."""
    _ensure_dir()
    ts = datetime.utcnow().isoformat() + "Z"
    entry = f"- [{ts}] ({category}) {note}\n"

    with MEMORY_MD.open("a", encoding="utf-8") as f:
        if MEMORY_MD.stat().st_size == 0:
            f.write("# Knowledge-to-Experience Memory\n\n")
            f.write("Persistent notes across generation sessions.\n\n")
        f.write(entry)

    # Also keep a simple JSON log
    data = []
    if MEMORY_JSON.exists():
        try:
            data = json.loads(MEMORY_JSON.read_text())
        except Exception:
            data = []
    data.append({"ts": ts, "category": category, "note": note})
    MEMORY_JSON.write_text(json.dumps(data[-200:], indent=2))  # keep last 200

    return {"ok": True, "appended": entry.strip()}


def get_memory(limit: int = 20) -> Dict[str, Any]:
    """Return recent memory notes."""
    _ensure_dir()
    if not MEMORY_JSON.exists():
        return {"notes": [], "markdown": MEMORY_MD.read_text() if MEMORY_MD.exists() else ""}
    try:
        data = json.loads(MEMORY_JSON.read_text())
    except Exception:
        data = []
    return {
        "notes": data[-limit:],
        "markdown_path": str(MEMORY_MD.relative_to(ROOT)),
        "count": len(data),
    }


def set_preference(key: str, value: str) -> Dict[str, Any]:
    """Store a key-value preference (overwrites)."""
    prefs_path = MEMORY_DIR / "preferences.json"
    prefs = {}
    if prefs_path.exists():
        try:
            prefs = json.loads(prefs_path.read_text())
        except Exception:
            prefs = {}
    prefs[key] = {"value": value, "updated": datetime.utcnow().isoformat() + "Z"}
    prefs_path.write_text(json.dumps(prefs, indent=2))
    append_memory(f"Preference set: {key} = {value}", category="preference")
    return {"ok": True, "key": key, "value": value}


def get_preferences() -> Dict[str, Any]:
    prefs_path = MEMORY_DIR / "preferences.json"
    if not prefs_path.exists():
        return {}
    try:
        return json.loads(prefs_path.read_text())
    except Exception:
        return {}
