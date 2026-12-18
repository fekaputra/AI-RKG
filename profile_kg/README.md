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

1. Incident node: decided (draft) — `AIIncident` ⊑ `AISystemCase`, see the AIRISP section below.
2. Incident-risk link: decided (draft) — a `RiskFinding` per case and risk, with status and confidence.
3. Failure point and stakeholders: decided (draft) — `manifestsAt` and `affects` on the finding.
4. AIAgent: decided (draft) — `AIAgent` ⊑ `Agent` in the extension.
5. New context values: none in the re-typed profiles (existing values only); gaps listed for upstream.
6. Provenance (models, prompt, tier, judge) and licences (AIID CC BY-SA 4.0, AVID MIT).

## Ontology crosswalk (draft)

`crosswalk/airkg_to_airisp_draft.csv`: every class, property and context value that differs between the AIRKG
ontology the profiles were made with (`ontology/new_design/airkg.ttl` + `contexts.ttl` on this branch) and the
upstream AIRISP ontology (`origin/main`, `airisp.ttl` + `contexts.ttl`, 17 Dec 2026). Columns: `kind`, `change`
(removed, type_changed, parent_changed, added), `old_id`, `old_type`, `new_type`, `uses` (in the integrated
profiles), `proposed_new_id`, `mapping` (SKOS-style: exactMatch, closeMatch, broadMatch = the proposal is broader,
noMatch, unknown), `confidence`, `note`, `old_definition`, and the empty `decision` and `decided_by` to fill in.
The proposals are guesses from the definitions; upstream has no explicit mapping.

## AIRISP: patches, extension, examples (draft, 2026-12-18)

- `ontology/airisp/`: read-only snapshot of upstream AIRISP (see its MANIFEST.json).
- `ontology/airisp_patches.ttl`: corrections to existing AIRISP terms, applied on load by `vocab_airisp.py`:
  Capability and Stakeholder are ApplicationContexts, `hasCapability` and a new `hasStakeholder` are
  `hasContext` properties (otherwise AIRISP's PatternDetectionShape ignores required capabilities and
  stakeholders), and the inference kinds ContentGeneration, Prediction, Planning, Ranking, Guardrail ⊑ Infer.
- `ontology/airisp_extension.ttl` (+ `airisp_extension_shapes.ttl`): new terms, proposed upstream.
  Cases: `AISystemCase` with `AIIncident` (AIID), `AISystemAssessment` (AVID) and `AISystemDesign`, each
  `concerns` one `AISystem` (the system as that case describes it). `RiskFinding` per case and risk, with a
  `FindingStatus` (materialised for incidents, demonstrated or estimated for assessments, anticipated for
  designs), `manifestsAt`, `affects`, `confidence`, `addressedBy` (a Mitigation). RiskPattern statistics
  (`support`, `explicitSupport`, `share`, `lift`). The classes behind the grouping markers (GenerativeModel,
  PretrainedModel, ConfidentialData, ToolInvocation, Retrieval, AIAgent). Patterns are learned only from
  materialised and demonstrated findings; provenance with PROV-O.
- `ontology/examples/cases_example.ttl`: aiid-1014 (incident), AVID-2026-R0622 (assessment), the pattern
  CO-271 and a design it is applied to. `validate_example.py` validates it with both shape sets and prints the
  patterns AIRISP's PatternDetectionShape finds (CO-271 matches the incident and the design).
- `ontology/beam/`: read-only snapshot of the published BEAM core 0.1.0 (https://w3id.org/beam/core#).
  `ontology/airisp_beam_alignment.ttl` states that AIRISP's element model is BEAM's: Element, Data, Model,
  SemanticModel, StatisticalModel, Process, Generate, Train, Engineer, Transform, Infer, Agent are equivalent
  classes; uses, usedBy, produces, producedBy, participatedIn are equivalent properties; AISystem ⊑ beam:System.
  Also NeuralNetwork ⊑ beam:StatisticalModel (Boxology) and Task ⊑ beam:Task, so a single process can
  state its own task with `beam:perform` (the example's aiid-1014 generation step does).
  Checked with OWL RL: the example's elements are typed as BEAM Data, Model, Infer and Agent, with no
  unsatisfiable classes.

## Profiles to RDF (deterministic: flatten + RML)

```
.venv/bin/python -I profile_kg/flatten.py [--subset]   # profiles -> CSV tables (no model calls)
.venv/bin/python -I profile_kg/map.py [--subset]       # tables -> RDF with RML (Morph-KGC), then SHACL
```

- Input: `staging/profiles/integrated_20261217_airisp/` (profiles, agent kinds), `staging/incidents/incidents.csv`
  (date, licence), `staging/risks/risks.csv` (risk IRIs of the existing KG).
- `flatten.py` makes every IRI and applies every rule; `mappings/profiles.rml.ttl` only says which column
  becomes which triple, in the style of the repo's `mappings/`. Element types reuse `airisp_grouping.prepare`,
  so the RDF classes are the grouping's markers.
- Output in `data/rdf_{subset,all}/`: `tables/*.csv`, `cases.nt` (sorted, byte-identical between runs),
  `cases.ttl`, `validation.txt`; `tables/skipped.csv` lists profiles that describe no AI system.
- All 2,501 profiles: 2,497 cases (4 skipped), 185,961 triples, SHACL conforms (AIRISP + patches + extension).
- Choices for now: IRI base `https://w3id.org/airisp/data/` (placeholder); risks use the existing KG's risk
  IRIs; stakeholders are stated per incident and copied to each finding; element labels and evidence quotes
  are included, rationales are not; a Task is given to a step (beam:perform) only when the workflow has one
  inference step; AVID's url (the test tool) is not used as the case's source.

## Risk patterns as SHACL shapes

`pattern_shapes.py --all` writes the RiskPattern layer and one shape per pattern and risk, and `select_shapes.py` chooses shapes by the patterns' statistics (see docs/system_to_shacl.md, section 6). `pattern_shapes.py --pattern=CO-265 --risk=atlas-nonconsensual-use --check` compiles one pattern and risk into a
SHACL-SPARQL shape (sh:Warning on AISystem) that warns any system containing the pattern, and names where the
risk would manifest. [docs/system_to_shacl.md](docs/system_to_shacl.md) gives the rules from each component of
a system description to the general pattern and to SHACL, a worked example (aiid-1014), and the checks.
