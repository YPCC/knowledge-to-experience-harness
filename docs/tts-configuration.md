# TTS / Voice-over Configuration

The Knowledge-to-Experience Harness treats voice generation as a modular, independently configurable stage. A dedicated TTS config lets you choose the narration provider without touching the LLM backends used for scripts, chat, or tagging.

**Supported TTS providers**:
- **Gemini 3.x Flash TTS** (Google Cloud Enterprise / Application Default Credentials) — recommended for long, stable educational narration
- **OpenAI TTS** — API key
- **ElevenLabs** — API key (stub / optional)

Credentials stay outside the repository (environment variables or ADC). The example config never contains real secrets.

## Quick Setup

```bash
# 1. Optional structured config
cp config/tts-config.example.yaml config/tts-config.yaml
# edit if you want to change model, voice, style, or default provider

# 2. For Gemini Enterprise / ADC TTS (preferred)
gcloud auth application-default login
export GOOGLE_CLOUD_PROJECT=your-project-id
# optional: export GOOGLE_APPLICATION_CREDENTIALS=/path/to/service-account.json

pip install -U google-genai    # >= 2.33 recommended
```

Add `config/tts-config.yaml` to `.gitignore` if you customize it.

The harness looks for `config/tts-config.yaml` (or the path in `K2E_TTS_CONFIG`). If the file is absent it falls back to environment-variable detection.

## Gemini 3.x Flash TTS (Enterprise / ADC)

This path uses the Gemini platform API (not the older Cloud Text-to-Speech API). The model treats the supplied text as an exact transcript; put delivery instructions in the `style` field rather than inside the spoken text.

Typical usage inside the harness (or a one-off script):

```python
from google import genai

client = genai.Client(
    enterprise=True,
    project=os.environ["GOOGLE_CLOUD_PROJECT"],
    location="global",
)
response = client.models.generate_content(
    model="gemini-3.8-flash-tts",
    contents=[{
        "role": "user",
        "parts": [{
            "text": "Here is the narration line.",
            "speech_metadata": {"style": "calm, warm, professional narrator; measured pace"},
        }],
    }],
    config={
        "response_modalities": ["AUDIO"],
        "speech_config": {"voice_config": {"voice": "Kore"}},
    },
)
# response.candidates[0].content.parts[0].inline_data.data is WAV bytes
```

- Unary requests return WAV by default.
- Generate line-by-line when you need tight timing control; the provider records duration so the assembly stage can flag lines that run long.
- Enterprise data terms of your Google Cloud project apply. The harness itself stores no PHI; keep narration generic.

## OpenAI TTS

Set `OPENAI_API_KEY`. The provider uses the official OpenAI SDK (`tts-1` / configurable voice).

## How the harness uses it

`scripts/tts_provider.py` (`synthesize_turns`) loads the config, prefers the configured default provider, and returns a metadata dict containing the audio path (or `None` so the caller falls back to structured timing metadata). Intermediate audio is kept for re-assembly or captioning.

See also:
- `docs/skills/voice.md` — casting and style conventions
- `docs/llm-configuration.md` — LLM backends (separate concern)
- `config/tts-config.example.yaml`
