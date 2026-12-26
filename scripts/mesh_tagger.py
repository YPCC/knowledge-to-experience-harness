#!/usr/bin/env python3
"""
mesh_tagger.py — Drop-in MeSH + SKOS + MedBiquitous hybrid tagger
for the knowledge-to-experience-harness.

Usage (from harness root or anywhere):
    python scripts/mesh_tagger.py --text "your content here"
    python scripts/mesh_tagger.py --file path/to/transcript.txt
    # or import and call tag_text(text)

Outputs multi-layer tags:
  - mesh_concepts (real MeSH URIs + labels)
  - educational (MedBiquitous-style competencies)
  - platform_facets (audience, level, content_type, content_source)
  - expanded (hierarchical broader parents for search/recommendation)
"""

import argparse
import json
import sys
from datetime import datetime
from typing import Dict, List, Set, Optional
from rdflib import Graph, Namespace, Literal

# Optional scispacy
try:
    import spacy
    nlp = spacy.load("en_core_sci_sm")
    SCIPACY_AVAILABLE = True
except Exception:
    SCIPACY_AVAILABLE = False
    nlp = None

MESH = Namespace("http://id.nlm.nih.gov/mesh/")
MESH_VOCAB = Namespace("http://id.nlm.nih.gov/mesh/vocab#")

class SKOSGraph:
    def __init__(self):
        self.concepts: Dict[str, dict] = {}

    def add(self, uri: str, pref_label: str, alt_labels: Optional[List[str]] = None):
        self.concepts[uri] = {
            "pref_label": pref_label,
            "alt_labels": alt_labels or [],
            "broader": set(),
            "narrower": set(),
        }

    def link_broader(self, child: str, parent: str):
        if child in self.concepts and parent in self.concepts:
            self.concepts[child]["broader"].add(parent)
            self.concepts[parent]["narrower"].add(child)

    def expand(self, uri: str, direction: str = "broader", max_depth: int = 2) -> Set[str]:
        visited, result = set(), set()
        def walk(curr, depth, up, down):
            if depth > max_depth or curr in visited:
                return
            visited.add(curr)
            result.add(curr)
            c = self.concepts.get(curr, {})
            if up:
                for p in c.get("broader", []):
                    walk(p, depth + 1, True, False)
            if down:
                for n in c.get("narrower", []):
                    walk(n, depth + 1, False, True)
        walk(uri, 0, direction in ("broader", "both"), direction in ("narrower", "both"))
        return result


def load_mesh_subset() -> SKOSGraph:
    """Curated MeSH RDF subset (interoperability / health IT / policy)."""
    g = Graph()
    rdf_data = """
    @prefix mesh: <http://id.nlm.nih.gov/mesh/> .
    @prefix meshv: <http://id.nlm.nih.gov/mesh/vocab#> .
    @prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
    @prefix skos: <http://www.w3.org/2004/02/skos/core#> .

    mesh:D000069548 a meshv:Descriptor ;
        rdfs:label "Fast Healthcare Interoperability Resources" ;
        skos:altLabel "FHIR" ;
        meshv:broaderDescriptor mesh:D006801 .

    mesh:D006801 a meshv:Descriptor ;
        rdfs:label "Health Level Seven" ;
        skos:altLabel "HL7" ;
        meshv:broaderDescriptor mesh:D011320 .

    mesh:D011320 a meshv:Descriptor ;
        rdfs:label "Interoperability" ;
        meshv:broaderDescriptor mesh:D003194 .

    mesh:D003194 a meshv:Descriptor ;
        rdfs:label "Computers" .

    mesh:D012189 a meshv:Descriptor ;
        rdfs:label "Health Information Systems" ;
        meshv:broaderDescriptor mesh:D003194 .

    mesh:D003142 a meshv:Descriptor ;
        rdfs:label "Health Policy" ;
        meshv:broaderDescriptor mesh:D006280 .

    mesh:D006280 a meshv:Descriptor ;
        rdfs:label "Health Care" .

    mesh:D000081029 a meshv:Descriptor ;
        rdfs:label "Machine Learning" ;
        meshv:broaderDescriptor mesh:D000069550 .

    mesh:D000069550 a meshv:Descriptor ;
        rdfs:label "Artificial Intelligence" .
    """
    g.parse(data=rdf_data, format="turtle")

    skos = SKOSGraph()
    for s, p, o in g:
        uri = str(s)
        if uri not in skos.concepts:
            skos.add(uri, "")
        if "label" in str(p) and isinstance(o, Literal) and not skos.concepts[uri]["pref_label"]:
            skos.concepts[uri]["pref_label"] = str(o)
        if "altLabel" in str(p) and isinstance(o, Literal):
            skos.concepts[uri]["alt_labels"].append(str(o))
        if "broader" in str(p).lower():
            skos.link_broader(uri, str(o))
    skos.concepts = {k: v for k, v in skos.concepts.items() if v["pref_label"]}
    return skos


def load_edu_graph() -> SKOSGraph:
    edu = SKOSGraph()
    pairs = [
        ("medbiq:comp/interop", "Interoperability Competency"),
        ("medbiq:comp/fhir-resources", "FHIR Resource Modeling"),
        ("medbiq:comp/hl7-messaging", "HL7 Messaging Standards"),
        ("medbiq:comp/policy-as-code", "Policy as Code"),
        ("medbiq:comp/claims-evaluation", "Claims Evaluation and Decision Trace"),
        ("medbiq:comp/neuro-symbolic", "Neuro-Symbolic AI"),
        ("medbiq:comp/context-graph", "Context Graph Modeling"),
        ("medbiq:comp/cms-coverage", "CMS Coverage Policy and NCD/LCD"),
        ("medbiq:comp/grounding", "Code System Grounding"),
        ("medbiq:comp/decision-trace", "Decision Trace and Auditability"),
        ("medbiq:level/overview", "Overview Level"),
        ("medbiq:level/deep-dive", "Deep-dive Level"),
        ("medbiq:audience/technical", "Technical Audience"),
        ("medbiq:audience/business", "Business Audience"),
    ]
    for uri, label in pairs:
        edu.add(uri, label)
    edu.link_broader("medbiq:comp/fhir-resources", "medbiq:comp/interop")
    edu.link_broader("medbiq:comp/hl7-messaging", "medbiq:comp/interop")
    edu.link_broader("medbiq:comp/policy-as-code", "medbiq:comp/interop")
    edu.link_broader("medbiq:comp/claims-evaluation", "medbiq:comp/policy-as-code")
    edu.link_broader("medbiq:comp/context-graph", "medbiq:comp/policy-as-code")
    edu.link_broader("medbiq:comp/cms-coverage", "medbiq:comp/policy-as-code")
    edu.link_broader("medbiq:comp/grounding", "medbiq:comp/policy-as-code")
    edu.link_broader("medbiq:comp/decision-trace", "medbiq:comp/claims-evaluation")
    edu.link_broader("medbiq:level/deep-dive", "medbiq:level/overview")
    return edu


def extract_entities(text: str) -> List[str]:
    if SCIPACY_AVAILABLE and nlp:
        doc = nlp(text)
        return [ent.text for ent in doc.ents]
    return [w for w in text.split() if len(w) > 4]


def tag_text(text: str, domain: Optional[SKOSGraph] = None, edu: Optional[SKOSGraph] = None) -> dict:
    if domain is None:
        domain = load_mesh_subset()
    if edu is None:
        edu = load_edu_graph()

    entities = extract_entities(text)
    text_l = text.lower()
    tags = {
        "mesh_concepts": [],
        "educational": [],
        "platform_facets": {
            "audience": [],
            "level": [],
            "content_type": "Document",
            "content_source": "Internal",
        },
        "expanded": {"mesh": [], "educational": []},
        "entities_detected": entities,
        "scispacy_used": SCIPACY_AVAILABLE,
        "timestamp": datetime.utcnow().isoformat() + "Z",
    }

    for uri, c in domain.concepts.items():
        labels = [c["pref_label"].lower()] + [a.lower() for a in c["alt_labels"]]
        words = set()
        for lab in labels:
            words.update(w for w in lab.split() if len(w) > 4)
        if any(lab in text_l for lab in labels) or any(w in text_l for w in words):
            tags["mesh_concepts"].append({
                "uri": uri,
                "pref_label": c["pref_label"],
                "alt_labels": c["alt_labels"],
            })

    for uri, c in edu.concepts.items():
        lab = c["pref_label"].lower()
        words = set(w for w in lab.split() if len(w) > 4)
        if lab in text_l or any(w in text_l for w in words):
            tags["educational"].append({"uri": uri, "pref_label": c["pref_label"]})

    if any(w in text_l for w in ["architect", "technical", "developer", "implementation", "engineer"]):
        tags["platform_facets"]["audience"].append("Technical")
    if any(w in text_l for w in ["business", "executive", "overview", "introduction", "manager"]):
        tags["platform_facets"]["audience"].append("Business")
    if any(w in text_l for w in ["overview", "introduction", "what we are"]):
        tags["platform_facets"]["level"].append("Overview")
    if any(w in text_l for w in ["deep", "implementation", "detailed", "architecture", "schema"]):
        tags["platform_facets"]["level"].append("Deep-dive")

    for item in tags["mesh_concepts"]:
        expanded = domain.expand(item["uri"], "broader", 2)
        tags["expanded"]["mesh"].extend(
            {"uri": u, "pref_label": domain.concepts[u]["pref_label"]}
            for u in expanded if u != item["uri"] and u in domain.concepts
        )
    for item in tags["educational"]:
        expanded = edu.expand(item["uri"], "broader", 1)
        tags["expanded"]["educational"].extend(
            {"uri": u, "pref_label": edu.concepts[u]["pref_label"]}
            for u in expanded if u != item["uri"]
        )

    tags["expanded"]["mesh"] = list({e["uri"]: e for e in tags["expanded"]["mesh"]}.values())
    tags["expanded"]["educational"] = list({e["uri"]: e for e in tags["expanded"]["educational"]}.values())
    return tags


def main():
    parser = argparse.ArgumentParser(description="MeSH + SKOS hybrid tagger")
    parser.add_argument("--text", type=str, help="Text to tag")
    parser.add_argument("--file", type=str, help="Path to text file")
    parser.add_argument("--pretty", action="store_true", help="Pretty-print JSON")
    args = parser.parse_args()

    if args.file:
        with open(args.file) as f:
            text = f.read()
    elif args.text:
        text = args.text
    else:
        text = sys.stdin.read()

    result = tag_text(text)
    indent = 2 if args.pretty else None
    print(json.dumps(result, indent=indent))


if __name__ == "__main__":
    main()
