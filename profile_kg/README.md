# profile_kg: incident profiles to ontology instances

A pipeline separate from the main build (`scripts/`, `make`): it turns the integrated incident profiles
(`staging/profiles/integrated_20261217/`) into RDF instances of the AIRKG ontology. Status: design.

## Stages (planned)

1. **select**: `select_subset.py` writes a deterministic design subset to `data/subset_v1/` (done).
2. **map**: profiles -> RDF (one `ak:AISystem` per incident, workflow, elements, flows, contexts, risks,
   failure point, stakeholders, provenance). Needs the design decisions below.
3. **validate**: SHACL (`ontology/new_design/shapes.ttl`, plus shapes for the new parts).
4. **report**: counts and checks; then the full 2,501 profiles.

## Design subset `data/subset_v1/`

31 incidents (18 AIID without GMF, 3 AIID with GMF, 10 AVID; tiers A 18, B 7, C 5, single 1), covering all 52
features (sources, tiers, anchors, markers, AI agents, new context values, risk chains, missing failure points…)
and three whole architecture patterns (AR-218, AR-197, AR-134) with all their explicit incidents.
Files: `profiles.jsonl`, `agent_kinds.csv`, `selection.csv` (why each incident is in), `systems.csv` and
`groups.csv` (the 77 patterns these incidents define explicitly), `risks.csv` (46 risks), `MANIFEST.json`.

## Open design decisions

1. Incident node (`ak:Incident`?) or the system only.
2. Incident-risk link: direct property or an occurrence node with confidence and votes.
3. Failure point and stakeholders per incident (`ak:manifestsAt`, `ak:affects` have motif/risk domains).
4. `ak:AIAgent` class.
5. The proposed new context values.
6. Provenance (models, prompt, tier, judge) and licences (AIID CC BY-SA 4.0, AVID MIT).
