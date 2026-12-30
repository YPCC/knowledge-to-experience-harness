# Foundry IQ Enterprise Adoption Guide
for the Knowledge-to-Experience Harness

**Status**: Research synthesis and cost model (December 2026) — refined with MVP volumes, constraints, index schema, and MCP outlines  
**Audience**: Enterprise architects, platform owners, and finance stakeholders for organizations of ~6,000+ employees (e.g., hospital systems, large universities, or multi-site enterprises).  
**Related repo components**: `cloud-plugin/` (MCP server), `scripts/mesh_tagger.py`, `generated/` artifacts, multi-source ingestion pipeline.

## 1. Executive Summary

Yes — Azure Foundry IQ (the agentic retrieval layer of Azure AI Search) can be adopted as the enterprise knowledge backbone for the knowledge-to-experience-harness. The repository already implements the two patterns Foundry IQ is designed around:

- **Remote MCP Knowledge Source**: The existing containerized `cloud-plugin/` MCP server can be deployed to Azure Container Apps and registered as a live `mcpServer` knowledge source. Agents can invoke video generation, skill generation, SkillNet routing, and other tools at query time.
- **Indexed Knowledge Source**: The structured outputs of the harness (`*.metadata.json`, `*.timestamps.json`, SKILL.md packages, MeSH/SKOS tags from `mesh_tagger.py`) are ready-made payloads for an Azure AI Search index (via Blob Storage or an Existing Search Index knowledge source). Taxonomy fields map directly to filterable/facetable fields and `queryHints`.

**Refined constraints (MVP)**:
- Total source data ~1 TB overall (SharePoint ~20 GB, GitHub 1–2 GB, LMS + internal systems 50–60 GB). Plan for 4–5× growth in regular operations.
- No Microsoft 365 Copilot licenses — use **Indexed SharePoint** only.
- Prefer Azure region in India for data residency and cost. **Central India (Pune)** is the recommended region (full feature support).
- Peak concurrent users ~10. Query load remains modest.
- LMS platforms: Paradiso Solutions and Degreed (both expose REST APIs).

Query volumes of 2,000 peak queries/hour and ~5,000 queries/day are easily handled. Storage sizing (driven by the 1 TB source and index expansion) is the primary capacity driver, not query throughput.

**Key cost takeaway**: For the MVP, a Dedicated S1 or S2 configuration in Central India is the practical starting point once index size is measured. Steady-state search-layer OpEx is expected in the low-to-mid hundreds of dollars per month for the MVP, rising with 4–5× growth. Initial CapEx is dominated by the one-time indexing of the existing corpus. See Section 5.4 for regional price comparison (Central India vs Central US).

## 2. Feasibility and Fit with the Repository

Foundry IQ supports two complementary knowledge-source kinds (as of late 2026):

| Kind | Behavior | Fit for this harness |
|------|----------|----------------------|
| **Indexed** | Content is crawled/ingested, chunked, embedded, and stored in a Foundry IQ index. Supports hybrid search, semantic ranking, filters, facets, and ACLs. | Excellent for transcripts, metadata, skills, and any static or slowly changing content produced by the harness. |
| **Remote** | No ingestion. Live tool or API calls at query time. | Excellent for the `cloud-plugin/` MCP server (video/skill generation on demand) and for external APIs that should not be copied. |

Supported sources relevant to the stated environment include:
- Indexed: Azure Blob, Azure SQL, OneLake, Indexed SharePoint, Existing Search Index, File upload.
- Remote (preview for several): MCP Server, Web (Bing Grounding), Fabric Data Agent / Ontology, Work IQ. (Remote SharePoint is not viable without Copilot licenses.)

The harness already produces the exact artifacts needed for the Indexed path and exposes a standards-compliant MCP endpoint for the Remote path. No fundamental rewrite is required; the primary work is deployment, index schema design, and Knowledge Base configuration.

## 3. Recommended Adoption Architecture

### 3.1 Region Recommendation

**Primary region: Central India (Pune)**  
- Full support for agentic retrieval, semantic ranker, AI enrichment, serverless, and availability zones.  
- Data residency within India.  
- Paired region: South India.  
- India South Central (Hyderabad) is newer (2026) and has more limited Foundry IQ feature coverage at present; use it only after confirming full agentic/semantic support.

All resources (Foundry IQ, Container Apps, Blob Storage, Azure OpenAI if used) should be co-located in Central India to minimize latency and egress costs.

### 3.2 Remote MCP Knowledge Source (Live Generation & Skill Routing)

1. Build and deploy `cloud-plugin/Dockerfile` to Azure Container Apps (Consumption plan, min 1 replica) in Central India.
2. Expose the `/mcp` (or SSE) endpoint over HTTPS.
3. In Foundry IQ, create an `mcpServer` knowledge source pointing at the Container App URL. Restrict the allowed tools (e.g., `generate_videos`, `generate_skills`, `skillnet_search`, `relevant_skills`).
4. Configure authentication (stored headers / API key, or Foundry CustomKeys / managed identity where supported).
5. Attach the knowledge source to one or more Knowledge Bases.

This lets Foundry agents (or other MCP clients) trigger video or skill generation on the fly while still receiving grounded results from the rest of the Knowledge Base.

### 3.3 Indexed Knowledge Source (Searchable Transcripts, Skills & Taxonomy)

1. Sync the `generated/` folder (or a production equivalent) to Azure Blob Storage in Central India (or push directly into an Existing Search Index).
2. Define an index schema that promotes the structured fields produced by `scripts/mesh_tagger.py` (see Section 9 for a complete sample schema).
3. Ensure index projections copy parent-document taxonomy tags onto every chunk (critical for hybrid/vector retrieval).
4. Create an Indexed (Blob or Existing Index) knowledge source and attach it to the Knowledge Base.
5. Configure `queryHints` on the Knowledge Base so the query planner can boost or filter on the taxonomy fields when users mention departments, competencies, or topics.

### 3.4 Multi-Source Hybrid Knowledge Base

A single Knowledge Base can combine:

| Data Source | Recommended Knowledge Source Type | Notes |
|-------------|-----------------------------------|-------|
| SharePoint Online | **Indexed SharePoint** | No Copilot licenses available. Requires Entra App Registration with admin consent. Permissions sync on a schedule (not live). Supports custom field mappings for taxonomy columns. |
| LMS (Paradiso Solutions + Degreed) | Remote MCP wrapper (preferred) or selective Indexed | Both platforms expose REST APIs. See Section 10 for a minimal MCP wrapper outline. Selective indexing of high-value content catalogs is an alternative. Paradiso has strong Microsoft 365 / Entra ID integrations. |
| GitHub repositories (internal & external) | Indexed (via custom pipeline or Blob) or Remote MCP | Small volume (1–2 GB). The harness already ingests GitHub; output can be pushed to Blob/index. |
| Internal application APIs | Remote MCP Server | Wrap the API surface in an MCP-compatible endpoint (Container Apps or Functions) and register as `mcpServer`. |
| Harness-generated videos, skills, transcripts | Indexed (Blob or Existing Index) | Primary structured knowledge layer. |

Give each knowledge source a clear, specific description. The Knowledge Base query planner uses these descriptions to route sub-queries.

### 3.5 Optional: Azure OpenAI as LLM Provider

`scripts/llm_client.py` already supports multiple providers. Adding an Azure OpenAI branch (using `AZURE_OPENAI_ENDPOINT` + Entra ID or key) is a straightforward extension if enterprise policy requires Azure-hosted models for query planning or answer synthesis. Deploy the model in Central India (or use a data-zone deployment if required for residency).

## 4. Enterprise Scale Assumptions (Refined)

| Parameter | MVP | Regular Operations (later) |
|-----------|-----|----------------------------|
| Total source data | ~1 TB overall | 4–5× |
| SharePoint | ~20 GB | Scale with sites |
| GitHub | 1–2 GB | Modest growth |
| LMS + internal systems | 50–60 GB | Scale with content |
| Employees | ~6,000+ | Same |
| Potential active users | ~3,000 | Same |
| Peak queries/hour | ~2,000 (~0.55 QPS) | Higher if engagement grows |
| Daily queries | ~5,000 | Higher |
| Peak concurrent users | ~10 | Monitor |
| Copilot licenses | None | None |
| Region | Central India | Central India |

**Assessment**:
- Query load and concurrency (10 users) are very low. Throughput is not the constraint.
- Storage is the primary sizing driver. Source documents expand in the index (chunking + vectors + metadata typically 2–5×). Selective indexing of text-rich content (rather than every binary file) is recommended. Measure actual index size on a pilot before finalizing tier.
- Continuous indexing after the initial load remains low-volume (deltas only).

## 5. CapEx and OpEx Analysis

### 5.1 Pricing Models (Foundry IQ / Azure AI Search)

Two models exist (list prices approximate; always verify with the Azure pricing calculator):

**Dedicated** (fixed hourly rate per Search Unit = replicas × partitions):
- Basic: ~$0.101/hour (~$74/month) per SU, ~15 GB/partition.
- S1: ~$0.336/hour (~$245/month) per SU, ~160 GB/partition.
- S2: ~$1.344/hour (~$981/month) per SU, ~512 GB/partition.
- S3 / L1 / L2 for larger storage needs.

SLA requires ≥2 replicas for query HA (and ≥3 for query+indexing HA).

**Serverless** (consumption):
- Compute: ~$0.24–$0.27 per Compute Unit-hour.
- Storage: ~$0.20–$0.25 per GB-month of indexed data.
- Scales to zero when idle; limited SLA in early tiers.

**Premium features** (billed separately):
- Semantic Ranker: first 1,000 requests free/month, then ~$1 per 1,000 requests.
- Agentic Retrieval: ~$0.022 per 1M tokens; first 50M tokens free/month (minimum/low/medium). Additional Azure OpenAI token charges apply when used for planning or answer synthesis.

### 5.2 Recommended Infrastructure for the MVP

Because of the ~1 TB source volume (and index expansion), start with capacity planning focused on storage rather than the earlier Basic-tier assumption.

| Component | Recommendation | Approximate Monthly OpEx | Notes |
|-----------|----------------|--------------------------|-------|
| Foundry IQ / Azure AI Search | Dedicated S1 (2 replicas × 1–2 partitions) or S2 (2 replicas × 1 partition) | $500–$2,000 | Measure pilot index size. S1 covers up to ~160–320 GB indexed; S2 for larger. 2 replicas for query SLA. |
| Azure Container Apps (MCP server) | Consumption, min 1 replica, Central India | $20–$80 | Scale-to-zero possible but min-1 recommended. |
| Blob Storage (source + generated artifacts) | Hot tier, Central India | $20–$100 | Depends on retained source volume. |
| Azure OpenAI (optional, for planning/synthesis) | gpt-4o-mini or equivalent, Central India | $50–$300 | Free agentic token allowance reduces this. |
| Networking, monitoring, Key Vault | Standard | $20–$50 | |
| **Total search + hosting OpEx (MVP steady state)** | | **~$600–$2,500/month** | Dominated by Search Units once index size is known. |

**For 4–5× regular operations**: Plan to add partitions or move to S2/S3/L1 as indexed storage grows. Query-side scaling remains inexpensive given low concurrency.

**Initial CapEx / one-time costs**:
- Indexing of the existing corpus: primarily compute during the initial load + resulting storage. For selective indexing of the key 70–80 GB of text content (SharePoint + LMS + GitHub + harness outputs), expect a few hundred to low thousands of dollars one-time. Full 1 TB binary indexing would be significantly more expensive and is usually unnecessary.
- Engineering effort for index schema, SharePoint indexer field mappings, LMS MCP wrappers, Knowledge Base configuration, and MCP deployment.

**Cost units**:
- **Storage**: GB of indexed data (the dominant long-term driver).
- **Queries**: Semantic Ranker requests + Agentic Retrieval tokens (plus LLM tokens). Free allowances cover a large fraction of 5,000 queries/day.
- **Indexing**: Compute during initial load and continuous deltas.
- **MCP hosting**: Container Apps vCPU-seconds + requests.

### 5.3 Indexing Economics

- **Initial load**: One-time. Prefer selective indexing (text documents, transcripts, metadata, high-value LMS content) over full binary corpora. Use incremental indexing and enrichment caching.
- **Continuous**: Only new or changed documents. After the first 3–6 months, monthly indexing volume is typically a small fraction of the initial corpus. Foundry IQ indexers support change tracking on SharePoint, SQL, and Blob.
- Recommendation: Run a pilot on a subset (one SharePoint site + sample LMS content + existing harness outputs) to measure actual index size, indexing duration, and cost before full rollout.

### 5.4 Regional Pricing Comparison (Central India vs Central US)

Dedicated tier list prices are typically similar across regions, with Central India often within a few percent of US East/Central rates. Serverless rates show more variation. Always confirm in the Azure pricing calculator for the exact region and date.

**Approximate Dedicated tier monthly cost per Search Unit (730 hours, list price):**

| Tier | Central US (approx) | Central India (approx) | Notes |
|------|---------------------|------------------------|-------|
| Basic | ~$74 | ~$74–$80 | Often comparable; verify. |
| S1 | ~$245 | ~$245–$260 | Primary recommendation for MVP. |
| S2 | ~$981 | ~$981–$1,050 | For larger index sizes. |
| S3 | ~$1,962 | ~$1,962–$2,100 | High storage / density. |

**Serverless (consumption):**

| Meter | Central US | East US | Central India (typical) |
|-------|------------|---------|-------------------------|
| Compute (CU/hour) | ~$0.271 | ~$0.24 | Often closer to Central US or slightly higher |
| Storage (GB/month) | ~$0.246 | ~$0.20 | Similar pattern |

**Premium features** (semantic ranker, agentic retrieval tokens) are generally consistent globally; free monthly allowances apply in all regions.

**Practical guidance**:
- For data residency, stay in Central India even if list prices are 5–10% higher than the cheapest US region.
- Use the pricing calculator with Central India selected and your measured index size + expected query volume for a precise quote.
- Serverless can be cheaper for highly variable or low-utilization pilots, but Dedicated is preferred for production with an SLA.

## 6. Security, Permissions, and Governance

- Indexed SharePoint synchronizes ACLs on a schedule and can respect Microsoft Purview sensitivity labels (where configured).
- Because Copilot licenses are not available, live per-user permission enforcement via the Copilot Retrieval API is not an option. Indexed SharePoint permissions are snapshot-based.
- MCP servers (cloud-plugin and any LMS wrappers) should be carefully scoped (allowed tools only, authentication, and review of data retention on external endpoints).
- Use managed identities and RBAC throughout. Enable role-based access control on the Foundry IQ service.
- All resources in Central India for data residency.

## 7. Recommended Next Steps

Most clarifying questions from the initial version are now answered. Immediate actions:

1. Provision a non-production Foundry IQ service in **Central India** and deploy the `cloud-plugin` to Azure Container Apps. Register it as a test MCP Server knowledge source.
2. Index a small set of existing harness outputs (`generated/*.metadata.json` + transcripts) plus a sample of SharePoint and LMS content to measure actual index size. Use the sample schema in Section 9.
3. Design the SharePoint indexer (Entra App Registration + field mappings) and implement a lightweight MCP wrapper for Paradiso / Degreed key APIs (see Section 10).
4. Run the Azure pricing calculator for Central India with the measured index size and expected query mix.
5. Pilot with one domain (a single learning path or policy set) before broader indexing.

## 8. References

- [What is a Knowledge Source? (Foundry IQ)](https://learn.microsoft.com/en-us/azure/search/agentic-knowledge-source-overview)
- [Supported regions for Foundry IQ](https://learn.microsoft.com/en-us/azure/search/search-region-support)
- [Create an MCP Server Knowledge Source](https://learn.microsoft.com/en-us/azure/search/agentic-knowledge-source-how-to-mcp-server)
- [Plan and manage costs](https://learn.microsoft.com/en-us/azure/search/search-sku-manage-costs)
- [Foundry IQ pricing](https://azure.microsoft.com/pricing/details/search/)
- [Connect Agents to Foundry IQ Knowledge Bases](https://learn.microsoft.com/en-us/azure/ai-foundry/agents/how-to/foundry-iq-connect)
- Paradiso LMS: https://www.paradisosolutions.com/
- Degreed: https://degreed.com/
- Repository: https://github.com/YPCC/knowledge-to-experience-harness (cloud-plugin/, scripts/mesh_tagger.py, docs/mesh-tagging.md)

## 9. Sample Azure AI Search Index Schema for mesh_tagger Outputs

`scripts/mesh_tagger.py` produces a nested JSON structure. For Azure AI Search, flatten the high-value fields into filterable / facetable string collections so they can be used in `queryHints`, OData filters, and facets. Parent-document tags must be projected onto every chunk.

### Recommended fields (add to your index definition)

```json
{
  "name": "k2e-content-index",
  "fields": [
    { "name": "id", "type": "Edm.String", "key": true, "filterable": false },
    { "name": "content", "type": "Edm.String", "searchable": true, "analyzer": "en.microsoft" },
    { "name": "title", "type": "Edm.String", "searchable": true, "filterable": true, "sortable": true },
    { "name": "source_url", "type": "Edm.String", "filterable": true, "retrievable": true },
    { "name": "video_id", "type": "Edm.String", "filterable": true, "facetable": true },
    { "name": "chunk_id", "type": "Edm.String", "filterable": true },

    { "name": "mesh_uris", "type": "Collection(Edm.String)", "filterable": true, "facetable": true, "retrievable": true },
    { "name": "mesh_labels", "type": "Collection(Edm.String)", "searchable": true, "filterable": true, "facetable": true, "retrievable": true },
    { "name": "mesh_expanded_uris", "type": "Collection(Edm.String)", "filterable": true, "facetable": true, "retrievable": true },
    { "name": "mesh_expanded_labels", "type": "Collection(Edm.String)", "searchable": true, "filterable": true, "facetable": true, "retrievable": true },

    { "name": "edu_uris", "type": "Collection(Edm.String)", "filterable": true, "facetable": true, "retrievable": true },
    { "name": "edu_labels", "type": "Collection(Edm.String)", "searchable": true, "filterable": true, "facetable": true, "retrievable": true },
    { "name": "edu_expanded_uris", "type": "Collection(Edm.String)", "filterable": true, "facetable": true, "retrievable": true },
    { "name": "edu_expanded_labels", "type": "Collection(Edm.String)", "searchable": true, "filterable": true, "facetable": true, "retrievable": true },

    { "name": "audience", "type": "Collection(Edm.String)", "filterable": true, "facetable": true, "retrievable": true },
    { "name": "level", "type": "Collection(Edm.String)", "filterable": true, "facetable": true, "retrievable": true },
    { "name": "content_type", "type": "Edm.String", "filterable": true, "facetable": true, "retrievable": true },
    { "name": "content_source", "type": "Edm.String", "filterable": true, "facetable": true, "retrievable": true },

    { "name": "entities", "type": "Collection(Edm.String)", "searchable": true, "filterable": true, "retrievable": true },
    { "name": "tagged_at", "type": "Edm.DateTimeOffset", "filterable": true, "sortable": true },

    { "name": "content_vector", "type": "Collection(Edm.Single)", "searchable": true, "dimensions": 1536, "vectorSearchProfile": "default" }
  ],
  "vectorSearch": {
    "algorithms": [{ "name": "hnsw", "kind": "hnsw" }],
    "profiles": [{ "name": "default", "algorithm": "hnsw" }]
  },
  "semantic": {
    "configurations": [
      {
        "name": "default",
        "prioritizedFields": {
          "titleField": { "fieldName": "title" },
          "prioritizedContentFields": [{ "fieldName": "content" }],
          "prioritizedKeywordsFields": [
            { "fieldName": "mesh_labels" },
            { "fieldName": "edu_labels" },
            { "fieldName": "mesh_expanded_labels" },
            { "fieldName": "edu_expanded_labels" }
          ]
        }
      }
    ]
  }
}
```

### Mapping from mesh_tagger JSON to index fields

| mesh_tagger path | Index field | Notes |
|------------------|-------------|-------|
| `mesh_concepts[].uri` | `mesh_uris` | Exact URI filter |
| `mesh_concepts[].pref_label` | `mesh_labels` | Searchable + facetable |
| `expanded.mesh[].uri` | `mesh_expanded_uris` | Broader parents for hierarchical recall |
| `expanded.mesh[].pref_label` | `mesh_expanded_labels` | |
| `educational[].uri` | `edu_uris` | |
| `educational[].pref_label` | `edu_labels` | |
| `expanded.educational[].uri` | `edu_expanded_uris` | |
| `expanded.educational[].pref_label` | `edu_expanded_labels` | |
| `platform_facets.audience` | `audience` | Technical / Business |
| `platform_facets.level` | `level` | Overview / Deep-dive |
| `platform_facets.content_type` | `content_type` | |
| `platform_facets.content_source` | `content_source` | |
| `entities_detected` | `entities` | |
| `timestamp` | `tagged_at` | |

**Index projection note**: When using a skillset + index projections, map these fields from the parent document onto every child chunk so hybrid and vector queries can filter on taxonomy.

## 10. Minimal MCP Wrapper Outline for Paradiso and Degreed

Both platforms expose REST APIs. A lightweight MCP server (deployed to Azure Container Apps) can expose a small set of read-only tools that Foundry IQ can call at query time.

### Suggested tools

| Tool | Purpose | Typical backend |
|------|---------|-----------------|
| `search_content` | Search courses, pathways, articles by keyword | Paradiso / Degreed content search endpoints |
| `get_pathway` | Retrieve a learning pathway and its steps | Pathway detail endpoints |
| `get_user_skills` | Return skills associated with a user or content item | Skills / competency endpoints |
| `list_completions` | Recent completions for a user or group | Completion / transcript endpoints |

### Minimal Python (FastMCP-style) sketch

```python
# lms_mcp_server.py — deploy to Container Apps, register as mcpServer knowledge source
from fastmcp import FastMCP
import httpx
import os

mcp = FastMCP("LMS Knowledge")

PARADISO_BASE = os.environ.get("PARADISO_BASE_URL")
PARADISO_KEY = os.environ.get("PARADISO_API_KEY")
DEGREED_BASE = os.environ.get("DEGREED_BASE_URL")
DEGREED_TOKEN = os.environ.get("DEGREED_TOKEN")  # OAuth client-credentials

@mcp.tool()
async def search_content(query: str, source: str = "both", limit: int = 10) -> list:
    """Search learning content across Paradiso and/or Degreed."""
    results = []
    async with httpx.AsyncClient() as client:
        if source in ("paradiso", "both") and PARADISO_BASE:
            r = await client.get(
                f"{PARADISO_BASE}/api/content/search",
                params={"q": query, "limit": limit},
                headers={"Authorization": f"Bearer {PARADISO_KEY}"}
            )
            results.extend(r.json().get("items", []))
        if source in ("degreed", "both") and DEGREED_BASE:
            r = await client.get(
                f"{DEGREED_BASE}/api/v2/content",
                params={"filter[search]": query, "limit": limit},
                headers={"Authorization": f"Bearer {DEGREED_TOKEN}"}
            )
            results.extend(r.json().get("data", []))
    return results[:limit]

@mcp.tool()
async def get_pathway(pathway_id: str, source: str = "paradiso") -> dict:
    """Get pathway details and steps."""
    # Similar pattern — call the respective pathway endpoint
    ...

if __name__ == "__main__":
    mcp.run(transport="sse", port=8000)
```

### Deployment notes

- Store API keys / OAuth credentials in Azure Key Vault; inject as environment variables or use managed identity where the LMS supports it.
- Restrict the MCP knowledge source to the four tools above.
- Set a reasonable `maxRuntimeInSeconds` on the Knowledge Base retrieve calls because live API calls add latency.
- Prefer read-only tools. Do not expose write or user-administration endpoints.
- For Paradiso, leverage existing Entra ID / SAML SSO patterns if available; for Degreed, use the OAuth 2.0 client-credentials flow documented at https://developer.degreed.com.

This wrapper can be registered alongside the existing `cloud-plugin` MCP server as a second `mcpServer` knowledge source.

---

*This document is a research synthesis based on public Microsoft documentation and pricing information as of December 2026. Always validate current rates, limits, and preview status in the Azure portal and official docs before production planning. Prices for Central India and Central US should be confirmed in the pricing calculator.*
