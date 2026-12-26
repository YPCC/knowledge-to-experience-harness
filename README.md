# Knowledge-to-Experience Harness

Reusable pipeline that turns source material — GitHub repositories, papers, PowerPoint, PDFs, or document sets — into short educational/demo videos, transcripts, metadata, reusable agent skills, and an interactive consumption experience with grounded chat.

## Architecture

C4 model diagrams for the Knowledge-to-Experience Harness.

### System Context (Executive View)

![C4 System Context — Executive View](https://github.com/YPCC/knowledge-to-experience-harness/raw/main/docs/images/c4-system-context.jpg)

*Turns source material (repos, papers, docs, slides, PDFs) into short educational videos, metadata, skills, and a grounded consumption experience. All external arrows point inward; output is short educational videos and reusable skills.*

### Container View

![C4 Container — Executive View](https://github.com/YPCC/knowledge-to-experience-harness/raw/main/docs/images/c4-container.jpg)

*Key application containers and external dependencies supporting knowledge ingestion, generation, metadata, skills, and consumption.*

---

## Implementation Status

See [docs/STATUS.md](docs/STATUS.md) for the full matrix.

**Implemented (as of 2026-12-26)**
- Modular pipeline: ingestion → plan → script / voice / visuals → metadata / tags → platform
- **Hybrid semantic tagging**: `scripts/mesh_tagger.py` — MeSH concepts + MedBiquitous-style competencies + platform facets + SKOS hierarchical expansion. See [docs/mesh-tagging.md](docs/mesh-tagging.md).
- **Parallel skill generation**: working stage (`scripts/skill_generation.py`) that produces real `SKILL.md` packages (LLM-backed when credentials exist, structured fallback otherwise). Independent or handshake mode. Exposed via MCP `generate_skills`.
- **SkillNet integration**: `scripts/skillnet_client.py` + MCP tools for public catalog search, local analyze/route, and evaluation. Public search works without an API key.
- Cloud MCP plugin with skills discovery, memory, Phase 3 agent loop, skill generation, and SkillNet tools
- Configurable LLM providers: Google Gemini / Vertex, Grok/xAI, OpenAI, Anthropic Claude, **AWS Bedrock**
- **Dedicated TTS config**: Gemini 3.x Flash TTS via Enterprise/ADC + OpenAI fallback (`config/tts-config.example.yaml`, `scripts/tts_provider.py`)
- Live LLM client wired into the agent loop (`scripts/llm_client.py`)
- Progressive multi-slide visuals + optional sandbox for code analysis
- Phase 4 evaluation: clarity/accuracy, replay fixtures, regression, traces
- React mini-platform + generator console
- YouTube resumable upload with chunked progress and retries
- **Optional visual skills**: `video-shotcraft` (cinematic Remotion) and `open-capture` (interactive screen/click capture)

**Next**
- Similarity / merge logic for the skill catalog
- Optional Graphiti temporal knowledge graph adapter
- Further visual richness (Manim / generated frames)
- Full multi-speaker TTS casting and timing
- Phase 5 long-running / multi-agent mode
- Additional YouTube metadata, thumbnails, and playlist support

---

## Quick Start

```bash
git clone https://github.com/YPCC/knowledge-to-experience-harness.git
cd knowledge-to-experience-harness

# One-time setup (detects macOS / Windows and installs prerequisites)
python3 scripts/setup_environment.py

# Configure an LLM backend (required for full generation and chat)
cp .env.example .env
# edit .env and add at least one API key (see docs/llm-configuration.md)

# Optional: configure TTS / voice-over (Gemini Enterprise/ADC recommended)
cp config/tts-config.example.yaml config/tts-config.yaml
# see docs/tts-configuration.md

# Start the generator console
python3 scripts/generator_server.py
```

Open **http://localhost:8765**.

Follow the five steps in the browser:

1. **Setup** — confirm the backend, tools, and LLM provider are ready
2. **Ingest** — drag-and-drop a PDF/PPTX/Markdown or paste a GitHub URL
3. **Review Plan** — select the candidate videos
4. **Generate** — the backend writes real artifacts
5. **Videos & Feedback** — review outputs and submit refinement notes

Outputs appear in `generated/`.

### Generate a skill (CLI)

```bash
python3 scripts/skill_generation.py "https://github.com/YPCC/cms-policy-as-code" "CMS Policy Analyzer" "Analyzes CMS policies as code"
# Output: generated/skills/cms-policy-analyzer/SKILL.md + metadata.json
```

### Hybrid semantic tagging (CLI)

```bash
pip install rdflib   # optional: pip install scispacy && python -m spacy download en_core_sci_sm
python3 scripts/mesh_tagger.py --text "CMS Policy-as-Code converts NCD/LCD policies into executable rules..." --pretty
```

See [docs/mesh-tagging.md](docs/mesh-tagging.md).

### SkillNet (optional)

```bash
pip install skillnet-ai
# For analyze/route: pip install "skillnet-ai[graph]"
python3 scripts/skillnet_client.py          # status
python3 scripts/skillnet_client.py search "policy"
```

See [docs/skill-catalog.md](docs/skill-catalog.md) for the full hybrid workflow (local catalog + SkillNet + optional JFrog).

---

## Cloud Plugin (MCP)

A cloud-ready Model Context Protocol plugin is available in `cloud-plugin/`.

Give it any source (GitHub URL, paper, document text) and an optional instruction.  
By default it generates **Executive Overview** and **Technical Deep Dive** videos.  
Skill generation is available via the `generate_skills` tool.  
SkillNet tools (`skillnet_search`, `skillnet_analyze`, `skillnet_route`, etc.) are available when `skillnet-ai` is installed.

```bash
# Local MCP (stdio)
pip install -r cloud-plugin/requirements.txt
python cloud-plugin/server.py

# Or cloud / HTTP
docker build -f cloud-plugin/Dockerfile -t k2e-cloud-plugin .
docker run -p 8000:8000 -v $(pwd)/generated:/data/generated k2e-cloud-plugin
```

See [cloud-plugin/README.md](cloud-plugin/README.md) for full usage, MCP client config, and tools.  
Skill generation: [docs/skill-generation.md](docs/skill-generation.md).  
Catalog & registries: [docs/skill-catalog.md](docs/skill-catalog.md).

---

## Detailed Steps

### 1. Run the setup script

```bash
python3 scripts/setup_environment.py
```

The script detects your operating system and installs only what is missing:

| Component | macOS | Windows |
|-----------|-------|---------|
| Python packages (`pdfplumber`, `python-pptx`) | pip | pip |
| ffmpeg | Homebrew | winget or Chocolatey |
| Node.js (optional, for React platform) | Homebrew | winget |
| Working directories | created | created |

Safe to re-run. Existing tools are skipped.

### 2. Configure an LLM backend

Full generation and grounded chat require at least one LLM provider.

```bash
cp .env.example .env
# edit .env
```

Supported providers (see [docs/llm-configuration.md](docs/llm-configuration.md) for details):

- **Gemini API** (Google AI Studio) — Cloud API key (`GEMINI_API_KEY`)
- **Grok / xAI API** — API key (`XAI_API_KEY`)
- **Vertex AI** — Application Default Credentials (ADC)
- **OpenAI / ChatGPT API** — API key (`OPENAI_API_KEY`)
- **Anthropic Claude API** — API key (`ANTHROPIC_API_KEY`)
- **AWS Bedrock** — IAM / credential chain (`AWS_DEFAULT_REGION`, `BEDROCK_MODEL_ID`)

The generator console lets you test keys and shows clear error messages if a provider is not configured correctly.

### 3. (Optional) Configure TTS / voice-over

Voice generation is a separate modular stage. A dedicated config lets you use Gemini Enterprise/ADC TTS (recommended) or fall back to OpenAI.

```bash
cp config/tts-config.example.yaml config/tts-config.yaml
```

See [docs/tts-configuration.md](docs/tts-configuration.md) for Gemini Enterprise/ADC setup (`gcloud auth application-default login`, `GOOGLE_CLOUD_PROJECT`, `google-genai`).

### 4. Start the generator backend

```bash
python3 scripts/generator_server.py
```

The server:
- Serves the McKinsey-style web UI
- Accepts file uploads and GitHub URLs
- Performs real text extraction
- Writes plans, metadata, transcripts, short videos, and feedback into `generated/`
- Checks LLM provider configuration and reports status

Leave the terminal open. The UI is at **http://localhost:8765**.

### 5. (Optional) Open the consumption platform

```bash
cd platform
npm install
npm run dev
```

Professional React viewer with search, tag filtering, playback, transcript view, and grounded chat.

---

## Generated Artifacts

```
generated/
  {source}.plan.json          # Candidate video plan
  {video_id}.metadata.json    # Title, type, tags, provenance
  {video_id}.timestamps.json  # Transcript with timestamps
  {video_id}.mp4              # Short video
  {video_id}.feedback.json    # User feedback for refinement
  skills/                     # Generated agent skills
    {slug}/
      SKILL.md
      metadata.json
```

---

## Core Pipeline

1. **Source Ingestion** — GitHub repo / video URL / paper / docs / PPTX / PDF → structured summary + candidate video topics
2. **Video Generation** — Scripts (overview, deep-dive, dialogue, short explainer, how-it-works) → multi-speaker voice → visuals + ffmpeg assembly → MP4 + MP3 + timestamped transcript
3. **Skill Generation (parallel)** — Independent or handshake mode. Produces reusable `SKILL.md` packages with provenance. See [docs/skill-generation.md](docs/skill-generation.md)
4. **Skill Catalog & Registries** — Local catalog under `generated/skills/`. Optional SkillNet (search/analyze/route) and JFrog Artifactory Skills publish. See [docs/skill-catalog.md](docs/skill-catalog.md)
5. **Tagging & Metadata** — Manual + AI tags, short description, key timestamps, concept links, JSON metadata. Provenance tracked (source commit/URL, prompts, settings).  
   **Hybrid semantic tagging** (`scripts/mesh_tagger.py`): MeSH concepts + MedBiquitous-style competencies + platform facets + SKOS hierarchical expansion. See [docs/mesh-tagging.md](docs/mesh-tagging.md).
6. **Chat Interface** — Grounded Q&A over transcripts (jump to timestamps, cite source sections). Separate concept-exploration chat that can browse the web
7. **Consumption Platform** — Professional React (Vite + TypeScript) filterable video browser. Playback + transcript + grounded chat side-by-side

---

## Project Structure

| Path | Purpose |
|------|---------|
| `scripts/setup_environment.py` | Cross-platform prerequisite installer |
| `scripts/generator_server.py` | Local backend for the generator console |
| `scripts/agent_loop.py` | Phase 3 lightweight agent loop |
| `scripts/llm_client.py` | Live provider-agnostic LLM client |
| `scripts/tts_provider.py` | Optional live TTS swap (Gemini Enterprise/ADC + OpenAI) |
| `scripts/sandbox.py` | Optional sandbox for code analysis |
| `scripts/skills_manager.py` | Phase 2 on-demand skill discovery |
| `scripts/skill_generation.py` | Working parallel skill generation stage |
| `scripts/skillnet_client.py` | SkillNet integration (search, analyze, route) |
| `scripts/memory_layer.py` | Phase 2 persistent memory |
| `scripts/evaluation.py` | Clarity, accuracy, replay fixtures, traces |
| `scripts/mesh_tagger.py` | MeSH + SKOS + MedBiquitous hybrid tagging |
| `generator-ui/` | McKinsey-style web UI (served by the backend) |
| `platform/` | React consumption experience |
| `cloud-plugin/` | Cloud-ready MCP plugin (videos + skills + SkillNet) |
| `docs/` | Skills, status, evaluation framework, source plans |
| `docs/STATUS.md` | Implemented vs next matrix |
| `docs/skill-generation.md` | Skill generation workflow and invocation |
| `docs/skill-catalog.md` | Local catalog, SkillNet, and JFrog sync |
| `docs/mesh-tagging.md` | Hybrid MeSH + SKOS tagging stage |
| `docs/optional-visual-tools.md` | Installation guide for optional upstream visual tools |
| `docs/tts-configuration.md` | TTS / voice-over provider configuration |
| `docs/skills/` | Reusable skill documents (voice, visual-style, tagging) |
| `skills/open-code-review/` | Code-review skill for any Git repository |
| `skills/video-shotcraft/` | Optional cinematic Remotion product-video skill |
| `skills/open-capture/` | Optional interactive screen/click capture skill |
| `videos/` | Example generated videos |
| `generated/` | Output plans, metadata, transcripts, videos, skills, feedback |
| `uploads/` | Temporary storage for uploaded source files |
| `config/` | LLM and TTS provider configuration examples |

---

## Example Videos

### Harness Overview
What is the Knowledge-to-Experience Harness? (~63 s)

[![Harness Overview](docs/images/thumbs/k2e_harness_overview_v1_thumb.jpg)](https://github.com/YPCC/knowledge-to-experience-harness/raw/main/videos/k2e_harness_overview_v1.mp4)

[View video](https://github.com/YPCC/knowledge-to-experience-harness/raw/main/videos/k2e_harness_overview_v1.mp4)

#### Cinematic Experiment
Short cinematic product-style promo (~12 s) exploring a higher-production visual treatment of the same concept.

[View cinematic version](https://github.com/YPCC/knowledge-to-experience-harness/raw/main/videos/k2e_harness_overview_cinematic_v1.mp4)

### CMS Policy-as-Code Series
Generated from [cms-policy-as-code](https://github.com/YPCC/cms-policy-as-code):

**Overview** (~59 s)

[![CMS Overview](docs/images/thumbs/cms_policy_overview_v1_thumb.jpg)](https://github.com/YPCC/knowledge-to-experience-harness/raw/main/videos/cms_policy_overview_v1.mp4)

**Business** (~47 s)

[![CMS Business](docs/images/thumbs/cms_policy_business_v1_thumb.jpg)](https://github.com/YPCC/knowledge-to-experience-harness/raw/main/videos/cms_policy_business_v1.mp4)

**Architecture** (~53 s)

[![CMS Architecture](docs/images/thumbs/cms_policy_architecture_v1_thumb.jpg)](https://github.com/YPCC/knowledge-to-experience-harness/raw/main/videos/cms_policy_architecture_v1.mp4)

**How it works** (~42 s)

[![CMS How it works](docs/images/thumbs/cms_policy_howitworks_v1_thumb.jpg)](https://github.com/YPCC/knowledge-to-experience-harness/raw/main/videos/cms_policy_howitworks_v1.mp4)

Candidate plan: `docs/sources/cms-policy-as-code-plan.md`

### SemRep Multi-Source Example
Business overview (~53 s) and technical deep dive (~63 s) combining a web page, GitHub repository, knowledge-graph registry, research paper, and PowerPoint.  
Guide: [docs/semrep-multisource-guide.md](docs/semrep-multisource-guide.md)

---

## Why This Exists

- Turn raw technical and business knowledge into consumable, visual learning experiences and reusable agent skills
- Keep outputs grounded, traceable, and free of invented sensitive data
- Modular stages that can be run or re-run independently
- Searchable mini-YouTube-style browser with grounded chat
- Integrable with Grok, Gemini, Vertex AI, OpenAI/ChatGPT, Claude, or AWS Bedrock

---

## Code Review

The skill at `skills/open-code-review/` can review any Git repository using [alibaba/open-code-review](https://github.com/alibaba/open-code-review).

```bash
npm install -g @alibaba-group/open-code-review
ocr config provider
ocr review --audience agent --background "context" --format json
```

See `skills/open-code-review/SKILL.md` for the full workflow.

---

## Optional Visual Skills

Two optional, instruction-triggered visual backends are available as discoverable skills. They do not replace the default progressive multi-slide path; they extend it when the user instruction or source calls for higher production value or real interaction footage.

**Installation guide**: [docs/optional-visual-tools.md](docs/optional-visual-tools.md) — step-by-step install for the upstream tools (Node.js, skills CLI / clone, MCP setup, verification).

### video-shotcraft (cinematic product videos)

Located at `skills/video-shotcraft/`. Adapter for [Vincentwei1021/video-shotcraft](https://github.com/Vincentwei1021/video-shotcraft).

- Captures real pages (Puppeteer), selects from a large library of Remotion shot recipe cards, animates, beat-syncs audio, and delivers an editable Remotion project + MP4.
- Trigger phrases: "cinematic", "product promo", "launch film", "shotcraft", specific shot names, or "use Ink Press template".
- Strongest for sources with a live web UI or docs site.

### open-capture (interactive screen & click capture)

Located at `skills/open-capture/`. Adapter for the open-capture plugin in [Shubhamsaboo/awesome-llm-apps](https://github.com/Shubhamsaboo/awesome-llm-apps/tree/main/plugins/open-capture).

- Records browser (Playwright CDP) or desktop interactions with synchronized pointer/keyboard timing.
- Edits into polished demos with zooms, synthetic cursors, speedups, captions, and privacy redactions via declarative Screenplay JSON.
- Trigger phrases: "walkthrough", "record clicks", "interactive demo", "click-through", "show the UI flow".

Both skills are discovered automatically by `scripts/skills_manager.py`. The agent loop / MCP plugin can route based on the user's instruction. Outputs (MP4 + provenance) still land in `generated/` and feed the consumption platform.

See the individual `SKILL.md` files for prerequisites, integration steps, and usage patterns.

---

## Operating Principles

- Prefer synthetic or publicly available source material
- Produce reusable artifacts (scripts, transcripts, metadata JSON, `.mp4`, `SKILL.md`)
- Keep generation modular
- Record provenance with each output

---

## Next Steps

See [docs/STATUS.md](docs/STATUS.md) for the current implemented vs planned matrix.

Remaining items:

- Similarity / merge logic for the skill catalog
- Optional Graphiti temporal knowledge graph adapter
- Further visual richness (Manim or generated frames)
- Full multi-speaker TTS casting and precise timing
- Phase 5 long-running / multi-agent mode
- Additional YouTube metadata, thumbnails, and playlist support
- Experiment converting an existing educational video (e.g. harness overview or CMS how-it-works) into a cinematic treatment using the new optional skills
