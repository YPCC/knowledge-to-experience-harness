# MeSH + SKOS Hybrid Tagging

Drop-in stage for multi-layer semantic tagging of generated videos, skills, and source documents.

## What it does

`scripts/mesh_tagger.py` produces four layers of tags:

1. **MeSH concepts** — real NLM MeSH URIs (e.g. `http://id.nlm.nih.gov/mesh/D003142` for Health Policy)
2. **Educational competencies** — MedBiquitous-style URIs with hierarchical relationships
3. **Platform facets** — audience (Technical / Business), level (Overview / Deep-dive), content type/source
4. **Expanded** — broader parents automatically added for search and related-content recommendation

Hierarchical expansion uses SKOS-style broader/narrower relations so a document tagged only with “Policy as Code” also surfaces under the parent “Interoperability Competency”.

## Usage

```bash
# From repository root
python3 scripts/mesh_tagger.py --text "CMS Policy-as-Code converts NCD/LCD policies into executable rules..." --pretty

# Or from a file (transcript, README excerpt, etc.)
python3 scripts/mesh_tagger.py --file generated/cms_policy_overview_v1.timestamps.json --pretty
```

Import and call directly from other stages:

```python
from scripts.mesh_tagger import tag_text
tags = tag_text(extracted_text)
# merge tags into metadata.json
```

## Dependencies

```bash
pip install rdflib
# Optional (better biomedical NER):
pip install scispacy
python -m spacy download en_core_sci_sm
```

The script works without scispacy (falls back to keyword matching).

## Integration point

Call `tag_text()` from the existing metadata stage (after text extraction from transcript, README, or PDF) and merge the returned dictionary into `{video_id}.metadata.json` or skill `metadata.json`. The expanded URIs are ready to use as Azure AI Search facets or platform related-content signals.

## Current curated subset

The included MeSH and competency graphs are small but relevant to health IT / policy / interoperability. Extend `load_mesh_subset()` and `load_edu_graph()` as needed for your domain.
