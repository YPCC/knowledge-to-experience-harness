# Voice Skill — Multi-Speaker Narration

Reusable guidance for consistent, clear voice generation in Knowledge-to-Experience videos.

## Principles

- **Clarity first**: Neutral, professional pace. Avoid heavy accent or extreme expressiveness unless the content demands it.
- **Match the content**: Technical deep-dives use steady, authoritative voices. Business explainers can be slightly warmer.
- **Multi-speaker when useful**: Use different voices for dialogue-style or contrasting viewpoints (e.g., “business” vs “technical”).
- **Consistent casting**: Prefer the same voice across a video series for brand continuity (e.g., Kore or Orion for primary technical narration).
- **Timestamps**: Always generate with character-level or word-level timestamps for transcript alignment.

## Available Voices (examples)

- Gemini prebuilt voices (Kore, Charon, etc.) — clear, stable for long narration when using Enterprise/ADC TTS
- Orion / Atlas / Helios — clear male technical (OpenAI / other providers)
- Ara / Aurora / Celeste — clear female professional
- Use multi-speaker tool for dialogue turns with controlled gaps.

## Implementation Notes

- Primary tool: `scripts/tts_provider.py` (config-driven). Prefer Gemini 3.x Flash TTS via Google Cloud Enterprise / ADC for educational narration; OpenAI TTS remains available as a fallback.
- Configuration: `config/tts-config.example.yaml` + `docs/tts-configuration.md`. Style/delivery instructions go in the config `style` field, not inside the spoken text.
- Output: WAV (Gemini) or MP3 (OpenAI) + timestamps JSON.
- Keep intermediate audio for re-assembly or captioning.
- Language hint: “en” or “auto”.

This skill can be swapped for different TTS providers while keeping the same prompt and casting conventions.
