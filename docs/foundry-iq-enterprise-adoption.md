# Foundry IQ Enterprise Adoption Guide
for the Knowledge-to-Experience Harness

**Status**: Research synthesis and cost model (December 2026)  
**Audience**: Enterprise architects, platform owners, and finance stakeholders for organizations of ~6,000+ employees (e.g., hospital systems, large universities, or multi-site enterprises).  
**Related repo components**: `cloud-plugin/` (MCP server), `scripts/mesh_tagger.py`, `generated/` artifacts, multi-source ingestion pipeline.

## 1. Executive Summary

Yes — Azure Foundry IQ (the agentic retrieval layer of Azure AI Search) can be adopted as the enterprise knowledge backbone for the knowledge-to-experience-harness. The repository already implements the two patterns Foundry IQ is designed around:

- **Remote MCP Knowledge Source**: The existing containerized `cloud-plugin/` MCP server can be deployed to Azure Container Apps and registered as a live `mcpServer` knowledge source. Agents can invoke video generation, skill generation, SkillNet routing, and other tools at query time.
- **Indexed Knowledge Source**: The structured outputs of the harness (`*.metadata.json`, `*.timestamps.json`, SKILL.md packages, MeSH/SKOS tags from `mesh_tagger.py`) are ready-made payloads for an Azure AI Search index (via Blob Storage or an Existing Search Index knowledge source). Taxonomy fields map directly to filterable/facetable fields and `queryHints`.

The platform can unify SharePoint (remote or indexed), LMS/SQL data, GitHub repositories, and internal application APIs under a single Knowledge Base. Query volumes of 2,000 peak queries/hour and ~5,000 queries/day are modest for Foundry IQ and can be served cost-effectively on a Basic or S1 Dedicated tier (or Serverless for bursty patterns).

**Key cost takeaway**: For the stated volumes, ongoing OpEx for the search layer is dominated by fixed Search Unit (SU) charges on Dedicated tiers (~$150–$500/month for a production HA Basic/S1 configuration) plus modest semantic/agentic token costs. Initial CapEx is primarily the one-time indexing of existing corpora (compute + storage) and deployment of the MCP container. Incremental indexing after the initial load is low-volume and inexpensive.

## 2. Feasibility and Fit with the Repository

Foundry IQ supports two complementary knowledge-source kinds (as of late 2026):

| Kind | Behavior | Fit for this harness |
|------|----------|----------------------|
| **Indexed** | Content is crawled/ingested, chunked, embedded, and stored in a Foundry IQ index. Supports hybrid search, semantic ranking, filters, facets, and ACLs. | Excellent for transcripts, metadata, skills, and any static or slowly changing content produced by the harness. |
| **Remote** | No ingestion. Live tool or API calls at query time. | Excellent for the `cloud-plugin/` MCP server (video/skill generation on demand) and for external APIs that should not be copied. |

Supported sources relevant to the stated environment include:
- Indexed: Azure Blob, Azure SQL, OneLake, Indexed SharePoint, Existing Search Index, File upload.
- Remote (preview for several): Remote SharePoint (via Copilot Retrieval API), MCP Server, Web (Bing Grounding), Fabric Data Agent / Ontology, Work IQ.

The harness already produces the exact artifacts needed for the Indexed path and exposes a standards-compliant MCP endpoint for the Remote path. No fundamental rewrite is required; the primary work is deployment, index schema design, and Knowledge Base configuration.

## 3. Recommended Adoption Architecture

### 3.1 Remote MCP Knowledge Source (Live Generation & Skill Routing)

1. Build and deploy `cloud-plugin/Dockerfile` to Azure Container Apps (Consumption plan with a minimum of 1 replica to avoid cold starts for interactive agents).
2. Expose the `/mcp` (or SSE) endpoint over HTTPS.
3. In Foundry IQ, create an `mcpServer` knowledge source pointing at the Container App URL. Restrict the allowed tools (e.g., `generate_videos`, `generate_skills`, `skillnet_search`, `relevant_skills`).
4. Configure authentication (stored headers / API key, or Foundry CustomKeys / managed identity where supported).
5. Attach the knowledge source to one or more Knowledge Bases.

This lets Foundry agents (or other MCP clients) trigger video or skill generation on the fly while still receiving grounded results from the rest of the Knowledge Base.

### 3.2 Indexed Knowledge Source (Searchable Transcripts, Skills & Taxonomy)

1. Sync the `generated/` folder (or a production equivalent) to Azure Blob Storage (or push directly into an Existing Search Index).
2. Define an index schema that promotes the structured fields produced by `scripts/mesh_tagger.py`:
   - MeSH concepts, competencies, platform facets → `Collection(Edm.String)` fields with `filterable: true`, `facetable: true`, `retrievable: true`.
   - Hierarchical SKOS expansions can be stored as multi-value fields or as a separate hierarchical facet.
   - Timestamp arrays and video metadata become filterable or used for deep-link citations.
3. Ensure index projections copy parent-document taxonomy tags onto every chunk (critical for hybrid/vector retrieval).
4. Create an Indexed (Blob or Existing Index) knowledge source and attach it to the Knowledge Base.
5. Configure `queryHints` on the Knowledge Base so the query planner can boost or filter on the taxonomy fields when users mention departments, competencies, or topics.

### 3.3 Multi-Source Hybrid Knowledge Base

A single Knowledge Base can combine:

| Data Source | Recommended Knowledge Source Type | Notes |
|-------------|-----------------------------------|-------|
| SharePoint Online | Remote SharePoint (if M365 Copilot licenses exist) or Indexed SharePoint | Remote preserves live permissions and sensitivity labels; Indexed supports custom OCR/image captioning and does not require Copilot licenses. |
| LMS / internal SQL or API | Indexed Azure SQL (via a flattened view) or Remote MCP wrapper | Prefer a dedicated SQL view for clean columns. For true live queries, wrap the LMS API in a lightweight MCP server. |
| GitHub repositories (internal & external) | Indexed (via custom pipeline or Blob) or Remote MCP | The harness already ingests GitHub; output can be pushed to Blob/index. Live repo tools can be exposed via MCP. |
| Internal application APIs | Remote MCP Server | Wrap the API surface in an MCP-compatible endpoint (Container Apps or Functions) and register as `mcpServer`. |
| Harness-generated videos, skills, transcripts | Indexed (Blob or Existing Index) | Primary structured knowledge layer. |

Give each knowledge source a clear, specific description. The Knowledge Base query planner uses these descriptions to route sub-queries.

### 3.4 Optional: Azure OpenAI as LLM Provider

`scripts/llm_client.py` already supports multiple providers. Adding an Azure OpenAI branch (using `AZURE_OPENAI_ENDPOINT` + Entra ID or key) is a straightforward extension if enterprise policy requires Azure-hosted models for query planning or answer synthesis.

## 4. Enterprise Scale Assumptions

Stated parameters:
- ~6,000+ employees; assume ≥50% (~3,000) potentially active on the university/platform.
- Peak: ~2,000 queries per hour (~0.55 QPS).
- Daily total: ~5,000 queries.
- Data sources: SharePoint, LMS via API, other M365/Azure sources, GitHub (external + internal), internal application APIs.
- Indexing is continuous but volume drops sharply after the initial load.

**Assessment of the query volumes**:
- 2,000 queries/hour peak is low for Azure AI Search. A Basic tier with 2 replicas (query SLA) or an S1 with 2–3 replicas can handle this with substantial headroom.
- 5,000 queries/day across 3,000 potential users implies ~1.7 queries per active user per day — realistic for a focused learning/knowledge platform but lower than many general enterprise search deployments. Recommend instrumenting actual usage early to validate.
- For comparison, many internal knowledge bases see 5–20 queries per active user per day during business hours. If engagement is higher than projected, scaling replicas on Dedicated or relying on Serverless auto-scaling remains straightforward.

**Indexing volumes** (illustrative — actual numbers depend on corpus size):
- Initial load: Assume 10–100 GB of source documents (SharePoint + LMS + GitHub + internal) that expand to 2–5× in the index after chunking, embeddings, and metadata.
- Continuous: Only new or changed documents. For a mature enterprise this is typically a small fraction of the initial corpus per month.

## 5. CapEx and OpEx Analysis

### 5.1 Pricing Models (Foundry IQ / Azure AI Search)

Two models exist (list prices approximate for East US / Central US as of late 2026; always verify with the Azure pricing calculator):

**Dedicated** (fixed hourly rate per Search Unit = replicas × partitions):
- Basic: ~$0.101/hour (~$74/month) per SU, 15 GB/partition.
- S1: ~$0.336/hour (~$245/month) per SU, 160 GB/partition.
- S2: ~$1.344/hour (~$981/month) per SU, 512 GB/partition.
- Higher tiers (S3, L1, L2) for very large storage or high-density needs.

SLA requires ≥2 replicas for query HA (and ≥3 for query+indexing HA).

**Serverless** (consumption):
- Compute: ~$0.24–$0.27 per Compute Unit-hour (CU ≈ 1 vCPU + 8 GB RAM).
- Storage: ~$0.20–$0.25 per GB-month of indexed data.
- Scales to zero when idle; no SLA in the initial Developer tier.

**Premium features** (billed separately):
- Semantic Ranker: first 1,000 requests free/month, then ~$1 per 1,000 requests.
- Agentic Retrieval: ~$0.022 per 1M tokens; first 50M tokens free/month (for minimum/low/medium reasoning effort). Additional Azure OpenAI (or other LLM) token charges apply when the Knowledge Base uses a model for query planning or answer synthesis.
- Image extraction, custom skills, etc., have their own meters if used.

### 5.2 Recommended Infrastructure for the Stated Scale

| Component | Recommendation | Approximate Monthly OpEx | Notes |
|-----------|----------------|--------------------------|-------|
| Foundry IQ / Azure AI Search | Dedicated Basic (2–3 replicas, 1 partition) or S1 (2 replicas) | $150–$500 | Basic is sufficient for 0.55 QPS peak and modest index size. Use S1 if index exceeds ~15–30 GB or higher concurrency is expected. |
| Azure Container Apps (MCP server) | Consumption, min 1 replica | $20–$80 | Scale-to-zero possible but min-1 recommended for agent responsiveness. |
| Blob Storage (source + generated artifacts) | Hot tier | $5–$50 | Depends on total volume. |
| Azure OpenAI (optional, for planning/synthesis) | gpt-4o-mini or equivalent | Highly variable | Free tier allowances on agentic retrieval reduce this. Estimate $50–$300 for moderate usage. |
| Networking, monitoring, Key Vault | Standard | $20–$50 | |
| **Total search + hosting OpEx (steady state)** | | **~$200–$800/month** | Excludes LLM tokens and any heavy enrichment. |

**Initial CapEx / one-time costs**:
- Indexing of the existing corpus: primarily compute (Serverless CUs or Dedicated indexing throughput) + storage. For a 50 GB source corpus this is typically a few hundred dollars one-time, not thousands.
- Development and configuration of index schema, skillsets (if custom taxonomy enrichment is needed), Knowledge Base definitions, and MCP deployment: engineering effort (not Azure spend).
- Optional: Microsoft 365 Copilot licenses if choosing Remote SharePoint (per-user licensing, not Azure consumption).

**Cost units to use for estimation**:
- **Queries**: Semantic Ranker requests + Agentic Retrieval tokens (plus any LLM tokens for planning/synthesis). At 5,000 queries/day the free allowances (1k semantic + 50M agentic tokens) cover a large fraction of typical usage; paid overage is modest.
- **Storage**: GB of indexed data (content + vectors + metadata). Grows with new documents.
- **Indexing**: Compute Units or Dedicated indexing capacity during the initial load and for continuous incremental updates. After the initial load, continuous indexing cost is low because only deltas are processed.
- **MCP hosting**: Container Apps vCPU-seconds + requests.

**Example steady-state monthly estimate (illustrative, Basic Dedicated + light agentic usage)**:
- Search service (Basic, 2 SU for HA): ~$150
- Container Apps MCP: ~$40
- Storage (50 GB indexed): ~$12
- Semantic Ranker + Agentic tokens (within or slightly above free tiers): $0–$100
- Azure OpenAI (planning/synthesis): $50–$150
- **Total: ~$250–$450/month**

Higher engagement (e.g., 20k–50k queries/day) or larger indexes would move the recommendation to S1 and increase token costs, but still remains in the low thousands per month range for this class of workload.

### 5.3 Indexing Economics

- **Initial load**: One-time. Use incremental indexing where possible. Cache enrichment results if using custom skillsets. Cost is dominated by compute for chunking/embedding and the resulting storage.
- **Continuous**: Only new/changed documents. For a typical enterprise after the first 3–6 months, monthly indexing volume is a small percentage of the initial corpus. Foundry IQ indexers support change tracking on supported sources (SQL, Blob, SharePoint).
- Recommendation: Start with a pilot corpus (one SharePoint site + one LMS view + harness outputs) to measure actual index size and indexing duration before full rollout.

## 6. Security, Permissions, and Governance

- Indexed SharePoint and Blob/OneLake sources can synchronize ACLs and respect Microsoft Purview sensitivity labels.
- Remote SharePoint (Copilot Retrieval API) enforces per-user permissions at query time.
- MCP servers should be carefully scoped (allowed tools only, authentication, and review of data retention on the external endpoint).
- Use managed identities and RBAC throughout. Enable role-based access control on the Foundry IQ service.

## 7. Open Questions and Recommended Next Steps

To refine the cost model and architecture, the following clarifications would help:

1. Approximate total volume of source data to be indexed in the first 90 days (GB of documents across SharePoint, LMS, GitHub, internal systems)?
2. Do a meaningful fraction of users already hold Microsoft 365 Copilot licenses (affects Remote vs Indexed SharePoint decision)?
3. Preferred Azure region and any compliance constraints (e.g., data residency, confidential computing)?
4. Expected concurrent users during peak (not just queries/hour) and any latency targets?
5. Are there existing Azure AI Search or Foundry resources that should be reused?
6. Specific LMS or internal API surfaces that need live query access (helps decide Indexed view vs MCP wrapper)?

**Immediate recommended actions**:
1. Deploy the `cloud-plugin` to a non-production Azure Container App and register it as a test MCP Server knowledge source.
2. Index a small set of existing harness outputs (`generated/*.metadata.json` + transcripts) into a Foundry IQ index and create a Knowledge Base.
3. Run a pricing-calculator scenario with the actual expected index size and query mix.
4. Pilot with one domain (e.g., a single learning path or policy set) before enterprise-wide indexing.

## 8. References

- [What is a Knowledge Source? (Foundry IQ)](https://learn.microsoft.com/en-us/azure/search/agentic-knowledge-source-overview)
- [Create an MCP Server Knowledge Source](https://learn.microsoft.com/en-us/azure/search/agentic-knowledge-source-how-to-mcp-server)
- [Plan and manage costs](https://learn.microsoft.com/en-us/azure/search/search-sku-manage-costs)
- [Foundry IQ pricing](https://azure.microsoft.com/pricing/details/search/)
- [Connect Agents to Foundry IQ Knowledge Bases](https://learn.microsoft.com/en-us/azure/ai-foundry/agents/how-to/foundry-iq-connect)
- Repository: https://github.com/YPCC/knowledge-to-experience-harness (cloud-plugin/, scripts/mesh_tagger.py, docs/mesh-tagging.md)

---

*This document is a research synthesis based on public Microsoft documentation and pricing information as of December 2026. Always validate current rates, limits, and preview status in the Azure portal and official docs before production planning.*
