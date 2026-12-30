# Foundry IQ Enterprise Adoption Guide
for the Knowledge-to-Experience Harness

**Status**: Research synthesis and cost model (December 2026) — refined with MVP volumes and constraints  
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

**Key cost takeaway**: For the MVP, a Dedicated S1 or S2 configuration in Central India is the practical starting point once index size is measured. Steady-state search-layer OpEx is expected in the low-to-mid hundreds of dollars per month for the MVP, rising with 4–5× growth. Initial CapEx is dominated by the one-time indexing of the existing corpus.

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
2. Define an index schema that promotes the structured fields produced by `scripts/mesh_tagger.py`:
   - MeSH concepts, competencies, platform facets → `Collection(Edm.String)` fields with `filterable: true`, `facetable: true`, `retrievable: true`.
   - Hierarchical SKOS expansions can be stored as multi-value fields or as a separate hierarchical facet.
   - Timestamp arrays and video metadata become filterable or used for deep-link citations.
3. Ensure index projections copy parent-document taxonomy tags onto every chunk (critical for hybrid/vector retrieval).
4. Create an Indexed (Blob or Existing Index) knowledge source and attach it to the Knowledge Base.
5. Configure `queryHints` on the Knowledge Base so the query planner can boost or filter on the taxonomy fields when users mention departments, competencies, or topics.

### 3.4 Multi-Source Hybrid Knowledge Base

A single Knowledge Base can combine:

| Data Source | Recommended Knowledge Source Type | Notes |
|-------------|-----------------------------------|-------|
| SharePoint Online | **Indexed SharePoint** | No Copilot licenses available. Requires Entra App Registration with admin consent. Permissions sync on a schedule (not live). Supports custom field mappings for taxonomy columns. |
| LMS (Paradiso Solutions + Degreed) | Remote MCP wrapper (preferred) or selective Indexed | Both platforms expose REST APIs. Wrap key endpoints (content catalog, pathways, completions, skills) in a lightweight MCP server for live retrieval. Selective indexing of high-value content catalogs is an alternative. Paradiso has strong Microsoft 365 / Entra ID integrations. |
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

Two models exist (list prices approximate; always verify with the Azure pricing calculator for **Central India**):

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

## 6. Security, Permissions, and Governance

- Indexed SharePoint synchronizes ACLs on a schedule and can respect Microsoft Purview sensitivity labels (where configured).
- Because Copilot licenses are not available, live per-user permission enforcement via the Copilot Retrieval API is not an option. Indexed SharePoint permissions are snapshot-based.
- MCP servers (cloud-plugin and any LMS wrappers) should be carefully scoped (allowed tools only, authentication, and review of data retention on external endpoints).
- Use managed identities and RBAC throughout. Enable role-based access control on the Foundry IQ service.
- All resources in Central India for data residency.

## 7. Recommended Next Steps

Most clarifying questions from the initial version are now answered. Immediate actions:

1. Provision a non-production Foundry IQ service in **Central India** and deploy the `cloud-plugin` to Azure Container Apps. Register it as a test MCP Server knowledge source.
2. Index a small set of existing harness outputs (`generated/*.metadata.json` + transcripts) plus a sample of SharePoint and LMS content to measure actual index size.
3. Design the SharePoint indexer (Entra App Registration + field mappings) and a lightweight MCP wrapper for Paradiso / Degreed key APIs.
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

---

*This document is a research synthesis based on public Microsoft documentation and pricing information as of December 2026. Always validate current rates, limits, and preview status in the Azure portal and official docs before production planning. Prices for Central India should be confirmed in the pricing calculator.*
