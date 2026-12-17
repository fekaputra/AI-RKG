# AIRISP-KG documentation

AIRISP-KG is a knowledge graph about how risks arise in AI systems. It links the risks listed in three public catalogues to **risk patterns**: recurring arrangements of system components and usage contexts in which a risk has actually been reported.

A catalogue tells you that "hallucination" or "jailbreaking" is a risk. AIRISP-KG adds where in a system the risk appears, in which context, and which reported incidents show it.

## What is in the graph

| Content | Amount | Where it comes from |
| --- | --- | --- |
| Catalogue risks | 133 | IBM AI Risk Atlas (99), MIT AI Risk Repository (24), OWASP Top 10 for LLM Applications 2025 (10) |
| Links between catalogue risks | 108 | Mapping sets of IBM AI Atlas Nexus |
| Risk patterns | 99 | Derived from incident reports, accepted by fixed rules |
| AI workflows behind the patterns | 1,082 | Extracted from reports of the AI Incident Database and the AI Vulnerability Database |
| Mitigation controls | 831 | MIT AI Risk Mitigation Taxonomy |
| Triples | 70,211 | |

The AI systems are descriptions that a language model extracted from incident reports. They are evidence for a pattern, not verified architectures.

## Where to start

| You want to | Read |
| --- | --- |
| Understand the terms (risk, pattern, context, element) | [The data model](data-model.md) |
| Query the graph or check your own system for risks | [Using the graph](using-the-graph.md) |
| Rebuild the graph from its sources | [The pipeline](pipeline.md) |
| See how the risk patterns were derived and checked | [How risk patterns are made](risk-patterns.md) |
| Put the website online | [Website and identifiers](website-and-identifiers.md) |

## Files you will most likely need

| File | Content |
| --- | --- |
| `ontology/new_design/airisp.ttl` | The ontology: classes and properties |
| `ontology/new_design/contexts.ttl` | Context values (tasks, domains, and so on) and terms reused from other vocabularies |
| `ontology/new_design/shapes.ttl` | SHACL shapes: validation rules and the rule that detects patterns in a system |
| `build/airisp-core-kg.ttl` | The knowledge graph (also as `.nt`) |
| `build/dataset.ttl` | Description of the parts of the graph, with their licences |
| `queries/` | Ten example questions as SPARQL |

Licences of the parts are listed in [LICENSES.md](../LICENSES.md).
