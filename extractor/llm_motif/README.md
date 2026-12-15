# llm-motif

Proposes risk patterns from AIID incidents and AVID reports. A risk pattern is a recurring combination of an architectural context and application contexts that indicates one catalogued risk.

The stages, in this order:

1. **Incident extraction** (LLM): one extracted AI system per incident record.
2. **Judge of the extracted AI systems** (second LLM): every element, flow, application context and risk is checked against the incident record.
3. **Grouping** (no LLM): systems with the same risk and architecture, or the same application context.
4. **Abstraction** (LLM): one candidate pattern per group.
5. **Pattern validation** (no LLM): how many systems each candidate matches.
6. **Pattern rules** (no LLM): fixed rules decide which candidates are accepted and which workflows are their evidence.
7. **Audit of the judge** (people): two reviewers rate a blind sample of the judged workflows.

Only accepted patterns enter the KG.

Inputs: `staging/incidents/incidents.csv`, `staging/risks/risks.csv`, the ontology files in `config/pipeline.yaml`. Settings: `config.yaml` (the run in the paper; J1 and J2 have their own model and provider under `model.judge_workflows`, `model.judge`, `judge.workflows_provider`, `judge.provider`). `config_fake.yaml` runs the mechanics without an API. `--out DIR` writes a trial run to `DIR/output` and `DIR/staging`.

## Rules

| Rule | Where |
| --- | --- |
| The model uses only listed classes and vocabulary values. It cannot propose new terms. | schema, prompts |
| An extracted AI system has at most one Task and at most one Domain. | `core.py` |
| A system is excluded when the judge finds an element, a flow or its main risk not supported. An application context, a further risk or a failure point that is not supported or unclear is removed from the system. An unclear element, flow or main risk stays, and the system is marked (`judge.unclear`). | `judge.workflow_decision` |
| A group goes to abstraction with at least `group.architectural_group_threshold` systems (architectural) or `group.application_group_threshold` (application). Test incidents are never grouped. | `stages.group_workflows` |
| A group larger than `group.sample_size` is shown as a seeded sample (`group.sample_seed`). | `stages.shown_workflows` |
| Abstraction retries only answers with a wrong form. It never rewrites a candidate because of its match numbers. | `stages.run_patterns` |
| Pattern validation fails when a candidate matches more than `pattern_rule.upper_bound` of the training systems, or fewer than `pattern_rule.lower_bound` of the systems it was shown. Failed candidates are kept and marked. | `check.validation` |
| A candidate is accepted when it passes pattern validation, its lift is above 1 and it has at least `pattern_rule.lower_bound` × `group.sample_size` evidence workflows. Candidates with the same structure and the same risk are merged. A narrower candidate stays only when its share of matched workflows that report the risk is higher than the share of every broader candidate with the same risk. Two risks are the same when they are identical or linked by `skos:exactMatch` or `skos:closeMatch`. | `pattern_rules.decide` |
| The evidence of a pattern is every workflow outside the test split in which the pattern is detected and which reports the indicated risk. | `pattern_rules.decide` |
| Of two candidates that describe the same condition, the stronger one is kept: a C5 fail counts only against an accepted pattern or a stronger candidate that is not rejected. Stronger means pattern validation passed, then more matching systems. | `judge.resolve_distinctness` |
| The run stops when the provider fails (budget, rate limit, server, connection). Answers so far are cached. | `stages.call` |

## Acceptance criteria for a candidate pattern

| Criterion | Question | Decided by |
| --- | --- | --- |
| C1 Evidence | Does the pattern agree with the evidence systems: are its elements and flows in them, and is none missing that they report? | judge |
| C2 Risk fit | Do the incident records of the evidence report the indicated risk as the catalogue describes it? | judge |
| C3 Necessity | Does the pattern have every element and application context the risk needs, and none it does not need? | judge |
| C4 Specificity | Does the pattern match at most `upper_bound` of the training systems? | pattern validation |
| C5 Distinctness | Is the condition different from every pattern with the same or a mapped risk? | judge |
| C6 Architecture-determined | Does the risk follow from the architecture and context, not only from the intent of an actor or the content of an output? | judge |

The judge is recorded in the review log as a reviewer with the role `judge`. A person who disagrees adds a vote of their own; the item is then contested and goes to adjudication.

## Outputs

| Path | Content |
| --- | --- |
| `output/profiles/` | `workflows.jsonl` (extracted AI systems), `extraction_log.csv`, `invalid_workflows.jsonl`, `shortlists.csv` |
| `output/judge/` | `workflow_judgements.csv` (one row per judged part), `judged_workflows.jsonl` (systems used from here on), `pattern_judgements.csv` (one row per candidate) |
| `output/groups/groups.csv` | Groups, number of systems, sent to the LLM or not |
| `output/patterns/` | `patterns.jsonl` (candidate patterns), `pattern_log.csv`, `invalid_patterns.jsonl` |
| `output/check/` | `check.csv` (pattern validation numbers), `extensions.csv`, `accepted_pattern_flags.csv` |
| `output/review/` | `review_sheet_<name>.csv` (one for the judge, one per person), `adjudication.csv`, `review_status.csv` |
| `output/audit/` | `audit_sheet_<what>_<name>.csv`, `audit_<what>_summary.json`, `audit_<what>_disagreements.csv` |
| `output/evaluation/` | `evaluation_summary.json`, per-pattern and per-detection CSVs |
| `staging/patterns/` | `review_votes.csv`, `pattern_versions.jsonl` (append-only), `accepted_patterns.ttl` (written by `apply`) |

File and option names still use `profile` for an extracted AI system.

## Commands

Install from the repository root: `.venv/Scripts/python -m pip install -e extractor/llm_mitigation -e extractor/llm_motif`. Set the API keys in the environment or `.env`.

| Step | Command (from `extractor/llm_motif`) | LLM calls |
| --- | --- | --- |
| 1 | `llm-motif run --stage profile` | one per incident record |
| 2 | `llm-motif judge-workflows` | one per extracted AI system |
| 3 | `llm-motif group` | none |
| 4 | `llm-motif run --stage abstract` | one per group |
| 5 | `llm-motif check` | none |
| 6 | `llm-motif rules` (writes `output/rules/pattern_rules.csv`, `part_effects.csv` (what happens to each pattern when one part is removed) and the accepted patterns) | none |
| 7 | `llm-motif audit-sample --what workflows --reviewer R1 --reviewer R2` | none |
| 8 | `llm-motif audit-compare --what workflows --sheet R1.csv --sheet R2.csv` | none |
| 9 | `llm-motif evaluate --accepted` | none |
| 10 | `python -m scripts.run map merge validate site` (repository root) | none |

Options:

- `model.extract`, `model.abstract`, `model.judge`: model per stage; `--model` sets all. Use a judge from another model family. `judge.provider` sets another provider for the judge.
- `judge.systems: false` skips step 2; grouping then uses every extracted AI system.
- `provider`: `anthropic` or `openai` (OpenAI or any OpenAI-compatible server). Settings in the `openai:` block; SDK: `pip install -e "extractor/llm_mitigation[openai]"`.
- `--per-source SOURCE=N`: `aiid`, `avid`, `aiid-gmf`, `aiid-nogmf`; seeded random sample with `scope.sample: random`.
- `shortlist.mode`: `hybrid` (all risk names, descriptions for the TF-IDF top `k_risks`), `top_k` or `all`; `shortlist.scorer`: `tfidf` or `bm25`.
- `--replay`: cache only, stops at the first miss (no key, no cost).
- `estimate --stage S`, `run --dry-run`, `review-status`, `export-workflows`.

Answers are cached; reruns cost nothing. Each answer records provider, model, model version, settings and prompt hash. Keep `server_side_fallback: false` for paper runs.

## Audit of the judge

- Sample: `judge.workflow_audit_count` judged workflows, half left out and half kept by the judge, ordered by a seeded hash (`judge.audit_seed`). The first `judge.workflow_audit_pilot` workflows are also written as a pilot sheet (`audit_pilot_workflows_<name>.csv`) to measure the time per workflow. With `judge.workflow_audit_pilot_calibrates: true` the pilot is a calibration round: its workflows are left out of the main sheets and of the reported agreement.
- Sheet: one row per rated part (element, flow, application context, risk reported, risk follows from the workflow, failure point). Each row shows the incident record, the question, the part, and the rationale and quote of the extraction. Verdict `supported`, `not_supported` or `unclear`. The sheets do not show the verdict, rationale or quote of the judge, nor whether the judge kept the workflow (`audit_workflows_sample.csv` holds that; do not hand it out).
- `audit-compare` reports, per kind of part, per stratum and overall: the share of `supported` per rater, the observed agreement and Cohen's kappa for each pair of raters (reviewers and judge), the list of disagreements, and the agreement on the decision per workflow (kept or left out, computed from the verdicts of each rater with the exclusion rules).

## Small test run

Before a fresh run, empty `staging/patterns/` so pattern IDs start at `P-0001`.

```bash
llm-motif --per-source aiid-gmf=40 --per-source aiid-nogmf=40 --per-source avid=20 run --stage profile
llm-motif judge-workflows
llm-motif group
llm-motif run --stage abstract
llm-motif check
llm-motif judge-patterns
```

## Evaluation

`evaluation.test_fraction` holds out a seeded share of AIID incidents with MIT labels. They are extracted without their MIT labels as candidates and never grouped. `evaluate` detects patterns on them: **strict** when the pattern risk is one of the incident's MIT subdomains (directly or via `exactMatch`/`closeMatch`), **lenient** when it is in the same MIT domain (also `broadMatch`/`relatedMatch`). Results are reported per subset.
