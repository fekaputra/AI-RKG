from __future__ import annotations
import math
import os
import threading
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from pyshacl import validate
from rdflib import OWL, RDF, RDFS, Graph, Literal, Namespace, URIRef
from rdflib.namespace import SH, SKOS
from llm_mitigation.config import Config, read_csv, write_csv
from llm_mitigation.ontology import REPO_ROOT
from . import accepted as accepted_mod
from .core import out_file, Vocab, check_structure, element_types, located_at
from .evaluate import test_ids
from .stages import read_jsonl, read_workflows

CHECK_COLS = ["pattern_id", "risk_id", "number_of_incidents", "matches_own_incidents", "own_incidents_not_matched",
              "matches_other_incidents", "all_matched_incidents", "broader_pattern_same_risk",
              "same_template_linked_risk", "matches_training_workflows", "match_share", "too_generic",
              "matches_shown_workflows", "fits_group", "pattern_validation"]


def validation(cfg: Config, m: dict, fired: set, train: set) -> dict:
    """Match numbers of one candidate against the two bounds"""
    mc = cfg.get("pattern_rule") or {}
    max_share, min_group = float(mc.get("upper_bound", 1)), float(mc.get("lower_bound", 0))
    hits = len(fired & train)
    share = hits / len(train) if train else 0.0
    shown = set(m.get("shown_incident_ids") or m["answer"]["support"])
    got = len(fired & shown)
    generic, fits = share > max_share, got >= math.ceil(len(shown) * min_group)
    return {"matches_training_workflows": f"{hits} of {len(train)}", "match_share": f"{share:.3f}",
            "too_generic": "yes" if generic else "no", "matches_shown_workflows": f"{got} of {len(shown)}",
            "fits_group": "yes" if fits else "no", "pattern_validation": "pass" if fits and not generic else "fail"}
EXTENSION_COLS = ["pattern_id", "incident_id", "incident_title", "incident_url"]
TEMPLATE = "pattern-template-"           
SCHEMA_TYPES = {OWL.Class, OWL.ObjectProperty, OWL.DatatypeProperty, OWL.AnnotationProperty, OWL.Ontology,
                OWL.Restriction, RDFS.Datatype}


def tbox(vocab: Vocab) -> Graph:
    g = vocab.onto.g
    inst = {s for s, o in g.subject_objects(RDF.type) if o not in SCHEMA_TYPES}
    out = Graph()
    for t in g:
        if t[0] not in inst or t[1] == SKOS.broader:
            out.add(t)
    return out


def add_context(g: Graph, vocab: Vocab, c: dict, ci: URIRef) -> None:
    g.add((ci, RDF.type, URIRef(vocab.ns + c["class"])))
    if c.get("existing") == "new" and c.get("broader"):
        g.add((ci, SKOS.broader, URIRef(vocab.ns + c["broader"])))


def add_structure(g: Graph, answer: dict, prefix: str, ns: str, arch: URIRef) -> None:
    for e in answer["elements"]:
        g.add((arch, URIRef(ns + "hasElement"), URIRef(prefix + e["id"])))
        for c in element_types(e):
            g.add((URIRef(prefix + e["id"]), RDF.type, URIRef(ns + c)))
    for f in answer["flows"]:
        g.add((URIRef(prefix + f["from"]), URIRef(ns + f["relation"]), URIRef(prefix + f["to"])))


def build_graph(vocab: Vocab, profiles: list[dict], patterns: list[dict], risks: dict) -> Graph:
    ns, base = vocab.ns, vocab.base + "check/"
    AK = Namespace(ns)
    g = tbox(vocab)
    for p in profiles:
        iid = p["incident_id"]
        wf, arch, system = URIRef(f"{base}workflow/{iid}"), URIRef(f"{base}workflow/{iid}/architecture"), URIRef(f"{base}system/{iid}")
        g.add((wf, RDF.type, AK.AIWorkflow))
        g.add((wf, AK.isWorkflowOf, system))
        g.add((system, RDF.type, AK.AISystem))
        g.add((wf, AK.hasArchitecturalContext, arch))
        g.add((arch, RDF.type, AK.ArchitecturalContext))
        add_structure(g, p["answer"], f"{base}workflow/{iid}/", ns, arch)
        for c in p["answer"]["contexts"]:
            prop, level = vocab.context_property(c["class"])     
            ci = URIRef(vocab.context_iri(c))
            g.add((system if level == "system" else wf, AK[prop], ci))
            add_context(g, vocab, c, ci)
    for m in patterns:
        a, key = m["answer"], m["pattern_key"]
        pattern, arch = URIRef(f"{base}pattern/{key}"), URIRef(f"{base}pattern/{key}/architecture")
        g.add((pattern, RDF.type, AK.RiskPattern))
        g.add((pattern, AK.identifier, Literal(key)))
        g.add((pattern, AK.indicatesRisk, URIRef(a.get("risk_iri") or (risks[a["risk_id"]]["iri"] if a["risk_id"] in risks
                                                                     else vocab.base + "risk/" + a["risk_id"]))))
        g.add((pattern, AK.requiresContext, arch))
        g.add((arch, RDF.type, AK.ArchitecturalContext))
        for m in located_at(a):
            g.add((pattern, AK.manifestsAt, URIRef(f"{base}pattern/{key}/{m}")))
        add_structure(g, a, f"{base}pattern/{key}/", ns, arch)
        for c in a["contexts"]:
            ci = URIRef(c.get("iri") or vocab.context_iri(c))
            g.add((pattern, AK.requiresContext, ci))
            add_context(g, vocab, c, ci)
    return g


class _Signatures:
    def __init__(self, vocab: Vocab):
        self.vocab, self._sup = vocab, {}

    def supers(self, cls: str) -> set[str]:
        if cls not in self._sup:
            o = self.vocab.onto
            self._sup[cls] = {cls} | {o.local(x) for x in o.g.transitive_objects(o.iri(cls), RDFS.subClassOf)
                                      if isinstance(x, URIRef)}
        return self._sup[cls]

    def workflow(self, answer: dict) -> tuple[set, set, set]:
        cls = {e["id"]: set().union(*(self.supers(c) for c in element_types(e))) for e in answer["elements"]}
        classes = set().union(*cls.values()) if cls else set()
        flows = {(a, f["relation"], b) for f in answer["flows"] if f["from"] in cls and f["to"] in cls
                 for a in cls[f["from"]] for b in cls[f["to"]]}
        have = set()
        for c in answer["contexts"]:
            have.add(self.vocab.context_iri(c))
            known = c["existing"] if c["existing"] != "new" else ""
            have |= {self.vocab.ns + v for v in self.vocab.with_ancestors(known, c.get("broader", ""))}
        return classes, flows, have

    def pattern(self, answer: dict) -> tuple[set, set, set]:
        cls = {e["id"]: element_types(e) for e in answer["elements"]}
        flows = {(a, f["relation"], b) for f in answer["flows"] if f["from"] in cls and f["to"] in cls
                 for a in cls[f["from"]] for b in cls[f["to"]]}
        ctx = {c.get("iri") or self.vocab.context_iri(c) for c in answer["contexts"]
               if "ApplicationContext" in self.supers(c["class"])}
        return set().union(*cls.values()) if cls else set(), flows, ctx


def candidates(vocab: Vocab, workflows: list[dict], patterns: list[dict]) -> dict[str, list[dict]]:
    sig = _Signatures(vocab)
    ws = [(w, sig.workflow(w["answer"])) for w in workflows]
    out = {}
    for m in patterns:
        need_cls, need_flows, need_ctx = sig.pattern(m["answer"])
        out[m["pattern_key"]] = [w for w, (c, f, x) in ws if need_cls <= c and need_flows <= f and need_ctx <= x]
    return out


def _structure_key(vocab: Vocab, answer: dict) -> str:
    els = sorted((e["id"], tuple(sorted(element_types(e)))) for e in answer["elements"])
    flows = sorted((f["from"], f["relation"], f["to"]) for f in answer["flows"])
    ctx = sorted((c["class"], vocab.context_iri(c), c.get("broader", "") if c.get("existing") == "new" else "")
                 for c in answer["contexts"])
    return repr((els, flows, ctx))


_SHAPES: dict[str, Graph] = {}
_POOL = None
_POOL_LOCK = threading.Lock()
CHUNK = 50


def _pool():
    global _POOL
    with _POOL_LOCK:
        if _POOL is None:
            _POOL = ProcessPoolExecutor(max_workers=max(1, (os.cpu_count() or 2) - 1))
        return _POOL


def _shacl_job(data_nt: str, shapes_path: str, detect_shape: str, wf_prefix: str, pattern_prefix: str) -> list[tuple]:
    shapes = _SHAPES.get(shapes_path)
    if shapes is None:
        shapes = _SHAPES[shapes_path] = Graph().parse(shapes_path)
    g = Graph().parse(data=data_nt, format="nt")
    _, results, _ = validate(g, shacl_graph=shapes, inference="none", advanced=True, allow_warnings=True)
    if not isinstance(results, Graph):
        raise SystemExit(f"check: SHACL engine failed: {results}")
    out = []
    for r in results.subjects(RDF.type, SH.ValidationResult):
        if str(results.value(r, SH.sourceShape)) != detect_shape:
            continue
        wf, mo = str(results.value(r, SH.focusNode)), str(results.value(r, SH.value))
        if wf.startswith(wf_prefix) and mo.startswith(pattern_prefix):
            out.append((mo[len(pattern_prefix):], wf[len(wf_prefix):]))
    return out


def detect(vocab: Vocab, workflows: list[dict], patterns: list[dict], risks: dict,
           stop_after: int | None = None) -> dict[str, set[str]]:
    shapes_path = str(REPO_ROOT / vocab.pcfg["ontology"]["shapes"])
    args = (shapes_path, vocab.ns + "PatternDetectionShape", vocab.base + "check/workflow/", vocab.base + "check/pattern/")
    groups: dict[str, list[str]] = {}
    reps = []
    for w in workflows:
        key = _structure_key(vocab, w["answer"])
        if key not in groups:
            groups[key] = []
            reps.append(w)
        groups[key].append(w["incident_id"])
    members = {ids[0]: ids for ids in groups.values()}
    sig = _Signatures(vocab)
    ws = [(w, sig.workflow(w["answer"])) for w in reps]
    jobs = []
    for m in patterns:
        need_cls, need_flows, need_ctx = sig.pattern(m["answer"])
        cand = [w for w, (c, f, x) in ws if need_cls <= c and need_flows <= f and need_ctx <= x]
        for i in range(0, len(cand), CHUNK):
            jobs.append(build_graph(vocab, cand[i:i + CHUNK], [m], risks).serialize(format="nt"))
    fired: dict[str, set[str]] = {}

    def add(pairs) -> bool:
        for pattern_key, rep in pairs:
            fired.setdefault(pattern_key, set()).update(members.get(rep, [rep]))
        return stop_after is not None and any(len(v) > stop_after for v in fired.values())

    if len(jobs) >= 4:
        futures = [_pool().submit(_shacl_job, j, *args) for j in jobs]
        for f in as_completed(futures):
            if add(f.result()):
                for rest in futures:
                    rest.cancel()
                break
    else:
        for j in jobs:
            if add(_shacl_job(j, *args)):
                break
    return fired


def workflows_graph(vocab: Vocab, profiles: list[dict]) -> Graph:
    from rdflib.namespace import XSD
    ns, base = vocab.ns, vocab.base
    AK = Namespace(ns)
    g = Graph()
    g.bind("airisp", AK)
    for p in profiles:
        a, iid = p["answer"], p["incident_id"]
        wf, sys_iri = URIRef(f"{base}workflow/{iid}"), URIRef(f"{base}system/{iid}")
        arch = URIRef(f"{wf}/architecture")
        title = p.get("title") or f"incident {iid}"
        g.add((wf, RDF.type, AK.AIWorkflow))
        g.add((wf, AK.name, Literal(title)))
        g.add((wf, AK.description, Literal(f"AI workflow described in incident {iid}. {accepted_mod.WORKFLOW_NOTE} Not reviewed.")))
        if p.get("url"):
            g.add((wf, AK.source, Literal(p["url"], datatype=XSD.anyURI)))
        g.add((wf, AK.isWorkflowOf, sys_iri))
        g.add((wf, AK.hasArchitecturalContext, arch))
        g.add((sys_iri, RDF.type, AK.AISystem))
        g.add((sys_iri, AK.name, Literal(f"AI system of the workflow: {title}")))
        g.add((sys_iri, AK.hasWorkflow, wf))
        g.add((arch, RDF.type, AK.ArchitecturalContext))
        add_structure(g, a, f"{wf}/", ns, arch)
        for e in a["elements"]:
            if e.get("label"):
                g.add((URIRef(f"{wf}/{e['id']}"), RDFS.label, Literal(e["label"], lang="en")))
        for c in a["contexts"]:
            prop, level = vocab.context_property(c["class"])
            ci = URIRef(vocab.context_iri(c))
            g.add((sys_iri if level == "system" else wf, AK[prop], ci))
            add_context(g, vocab, c, ci)
        for r in a.get("risks") or []:
            g.add((wf, RDFS.comment, Literal(f"reported risk: {r['risk_id']} ({r['confidence']})")))
    return g


def export_workflows(cfg: Config, vocab: Vocab | None = None) -> Path:
    vocab = vocab or Vocab()
    out = out_file(cfg, "incident_workflows.ttl")
    g = workflows_graph(vocab, read_workflows(cfg))
    out.write_text(g.serialize(format="turtle"), encoding="utf-8")
    return out


def run_check(cfg: Config, vocab: Vocab | None = None) -> dict:
    vocab = vocab or Vocab()
    out_dir = Path(cfg.path("output_dir"))
    profiles, patterns = read_workflows(cfg), read_jsonl(out_file(cfg, "patterns.jsonl"))
    by_url = {p["url"]: p["incident_id"] for p in profiles if p.get("url")}
    loaded = accepted_mod.load(cfg, vocab, by_url)
    acc = [m for m in loaded if not m["deprecated"]]
    acc_keys = {m["pattern_key"] for m in acc}
    proposals = [m for m in patterns if m["pattern_key"] not in acc_keys]
    if not profiles or not (patterns or acc):
        raise SystemExit("check: needs output/profiles/workflows.jsonl and output/patterns/patterns.jsonl (run the profile and abstract stages)")
    risk_rows = read_csv(cfg.path("risks"))
    risks = {r["nexus_id"]: r for r in risk_rows}
    templates = [{"incident_id": TEMPLATE + m["pattern_key"], "answer": m["answer"]} for m in proposals + acc]
    fired = detect(vocab, profiles + templates, proposals + acc, risks)
    on_templates = {k: {w[len(TEMPLATE):] for w in v if w.startswith(TEMPLATE)} for k, v in fired.items()}
    fired = {k: {w for w in v if not w.startswith(TEMPLATE)} for k, v in fired.items()}
    covered = covered_by(proposals + acc, on_templates)
    twins = same_template_linked(proposals + acc, on_templates, crosswalk_links(cfg))
    mark = lambda k: f"{k}(accepted)" if k in acc_keys else k
    workflow_ids = {p["incident_id"] for p in profiles}
    train = workflow_ids - test_ids(cfg)
    rows = []
    for m in proposals:
        sup = set(m["answer"]["support"]) & workflow_ids
        f = fired.get(m["pattern_key"], set())
        rows.append({**validation(cfg, m, f, train),
                     "pattern_id": m["pattern_key"], "risk_id": m["answer"]["risk_id"], "number_of_incidents": len(sup),
                     "matches_own_incidents": f"{len(f & sup)} of {len(sup)}",
                     "own_incidents_not_matched": " ".join(sorted(sup - f)),
                     "matches_other_incidents": len(f - sup), "all_matched_incidents": " ".join(sorted(f)),
                     "broader_pattern_same_risk": " ".join(mark(k) for k in covered.get(m["pattern_key"], [])),
                     "same_template_linked_risk": " ".join(f"{mark(k)}({how})" for k, how in twins.get(m["pattern_key"], []))})
    write_csv(out_file(cfg, "check.csv"), CHECK_COLS, rows)
    pmap = {p["incident_id"]: p for p in profiles}
    ledger = accepted_mod.read_ledger(cfg)
    before = lambda m, i: bool(m.get("accepted_at")) and i in ledger and ledger[i] <= m["accepted_at"]
    ext, baseline_skipped = [], 0
    for m in acc:
        for i in sorted(fired.get(m["pattern_key"], set()) - set(m["answer"]["support"])):
            if i in m["excluded"]:
                continue
            if before(m, i):
                baseline_skipped += 1
                continue
            ext.append({"pattern_id": m["pattern_key"], "incident_id": i, "incident_title": pmap[i]["title"],
                        "incident_url": pmap[i].get("url", "")})
    write_csv(out_file(cfg, "extensions.csv"), EXTENSION_COLS, ext)
    flags = accepted_flags(vocab, acc, fired, covered, workflow_ids, {r["iri"] for r in risk_rows})
    write_csv(out_file(cfg, "accepted_pattern_flags.csv"), FLAG_COLS, flags)
    full = sum(1 for r in rows if not r["own_incidents_not_matched"])
    return {"patterns": len(rows), "fire_on_all_their_support": full, "profiles": len(profiles),
            "pattern_validation_pass": sum(1 for r in rows if r["pattern_validation"] == "pass"),
            "too_generic": sum(1 for r in rows if r["too_generic"] == "yes"),
            "not_fitting_group": sum(1 for r in rows if r["fits_group"] == "no"),
            "detections": sum(len(v) for v in fired.values()), "covered_by_another": len(covered),
            "accepted_patterns": len(acc), "deprecated_patterns": len(loaded) - len(acc),
            "proposals_already_accepted": len(patterns) - len(proposals),
            "extension_candidates": len(ext), "extension_skipped_extracted_before_acceptance": baseline_skipped,
            "accepted_patterns_flagged_for_review": len({f["pattern_id"] for f in flags})}


FLAG_COLS = ["pattern_id", "reason", "detail", "suggested_replaced_by"]


def accepted_flags(vocab: Vocab, acc: list[dict], fired: dict, covered: dict, workflow_ids: set, risk_iris: set) -> list[dict]:
    when = {m["pattern_key"]: m.get("accepted_at", "") for m in acc}
    out = []
    for m in acc:
        key, a = m["pattern_key"], m["answer"]
        if a.get("risk_iri") and a["risk_iri"] not in risk_iris:
            out.append({"pattern_id": key, "reason": "risk_missing", "suggested_replaced_by": "",
                        "detail": f"its risk {a['risk_iri']} is no longer in the risk catalogues (staging/risks/risks.csv)"})
        unknown = sorted({c for e in a["elements"] for c in element_types(e)} - set(vocab.element_classes))
        errs = ([f"unknown element classes {unknown}"] if unknown else []) + check_structure(a, vocab, "manifests_at")
        if errs:
            out.append({"pattern_id": key, "reason": "invalid_structure", "suggested_replaced_by": "",
                        "detail": "no longer valid against the ontology: " + "; ".join(errs)})
        sup = set(a["support"]) & workflow_ids
        missed = sup - fired.get(key, set())
        if sup and missed:
            out.append({"pattern_id": key, "reason": "sources_not_matched", "suggested_replaced_by": "",
                        "detail": f"matches {len(sup) - len(missed)} of {len(sup)} of its own source incidents profiled "
                                  f"in this run (not matched: {' '.join(sorted(missed))})"})
        newer = [b for b in covered.get(key, []) if b in when and when[b] > when[key]]
        if newer:
            out.append({"pattern_id": key, "reason": "covered_by_newer", "suggested_replaced_by": newer[0],
                        "detail": f"accepted later, same risk and broader: {' '.join(newer)}"})
    return out


def covered_by(patterns: list[dict], on_templates: dict[str, set[str]]) -> dict[str, list[str]]:
    risk = {m["pattern_key"]: m["answer"]["risk_id"] for m in patterns}
    fires_on = {a: {b for b, temps in on_templates.items() if a in temps and b != a} for a in risk}
    out = {}
    for a in sorted(risk):
        cov = sorted(b for b in fires_on[a] if risk.get(b) == risk[a]
                     and not (a in fires_on.get(b, set()) and a < b))      
        if cov:
            out[a] = cov
    return out


def crosswalk_links(cfg: Config) -> dict[frozenset, str]:
    path = cfg.path("crosswalks") if "crosswalks" in cfg["paths"] else None
    if not path or not Path(path).is_file():
        return {}
    out = {}
    for r in read_csv(path):
        out.setdefault(frozenset((r["subject_nexus_id"], r["object_nexus_id"])),
                       f"{r['subject_nexus_id']} {r['predicate']} {r['object_nexus_id']}")
    return out


def same_template_linked(patterns: list[dict], on_templates: dict[str, set[str]], links: dict) -> dict[str, list[tuple]]:
    """Equal templates with linked risks"""
    risk = {m["pattern_key"]: m["answer"]["risk_id"] for m in patterns}
    out = {}
    for a in sorted(risk):
        hits = [(b, links[frozenset((risk[a], risk[b]))]) for b in sorted(on_templates.get(a, set()))
                if b != a and b in risk and a in on_templates.get(b, set()) and risk[a] != risk[b]
                and frozenset((risk[a], risk[b])) in links]
        if hits:
            out[a] = hits
    return out
