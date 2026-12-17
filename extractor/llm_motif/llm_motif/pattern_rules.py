"""Acceptance of candidate patterns by rule: bounds, lift, minimum evidence, merge, narrower patterns, effect of each part"""
from __future__ import annotations
import copy
import math
from collections import Counter, defaultdict
from llm_mitigation.config import Config, read_csv, write_csv
from . import accepted as accepted_mod
from . import check as check_mod
from .core import Vocab, element_types, level_of, located_at, out_file
from .evaluate import test_ids
from .stages import read_jsonl, read_workflows

REVIEWER = "pattern rules"
SAME_RISK = ("exactMatch", "closeMatch")
RULE_COLS = ["pattern_id", "pattern_level", "risk_id", "matched_workflows", "evidence_workflows", "share", "base_share",
             "lift", "bounds", "outcome", "merged_into", "narrower_than", "shares_structure_with"]
PART_EFFECT_COLS = ["pattern_id", "part_kind", "part", "part_name", "effect_of_removing", "matched_workflows",
                    "matched_without_part", "share", "share_without_part"]
NO_EFFECT, NOT_LOWER, LOWER = "same matches", "not less precise", "less precise"


def same_risk_links(cfg: Config) -> dict[str, set[str]]:
    links = defaultdict(set)
    path = cfg.path("crosswalks") if "crosswalks" in cfg["paths"] else None
    for r in read_csv(path) if path and path.is_file() else []:
        if r["predicate"] in SAME_RISK:
            links[r["subject_nexus_id"]].add(r["object_nexus_id"])
            links[r["object_nexus_id"]].add(r["subject_nexus_id"])
    return links


class Matcher:
    def __init__(self, vocab: Vocab):
        self.vocab, self.sig = vocab, check_mod._Signatures(vocab)

    def _types(self, a: dict) -> dict:
        return {e["id"]: set().union(*(self.sig.supers(c) for c in element_types(e))) for e in a["elements"]}

    def _flows(self, a: dict, ids) -> set:
        return {(f["from"], f["relation"], f["to"]) for f in a["flows"] if f["from"] in ids and f["to"] in ids}

    def workflow(self, a: dict) -> tuple:
        types = self._types(a)
        return types, self._flows(a, types), self.sig.workflow(a)[2]

    def template(self, a: dict) -> tuple:
        types, ctx = self._types(a), set()
        for c in a["contexts"]:
            if "ApplicationContext" not in self.sig.supers(c["class"]):
                continue
            ctx.add(c.get("iri") or self.vocab.context_iri(c))
            known = c["existing"] if c.get("existing") and c["existing"] != "new" else ""
            ctx |= {self.vocab.ns + v for v in self.vocab.with_ancestors(known, c.get("broader", ""))}
        return types, self._flows(a, types), ctx

    def need(self, a: dict) -> tuple:
        types = {e["id"]: set(element_types(e)) for e in a["elements"]}
        return types, sorted(self._flows(a, types)), self.sig.pattern(a)[2]

    @staticmethod
    def fits(need: tuple, have: tuple) -> bool:
        mt, mf, mc = need
        wt, wf, wc = have
        return mc <= wc and all(any(t <= x for x in wt.values()) for t in mt.values()) and \
            all(any(q == p and mt[a] <= wt[x] and mt[b] <= wt[y] for x, q, y in wf) for a, p, b in mf)

    @staticmethod
    def assigned(need: tuple, have: tuple) -> bool:
        mt, mf, mc = need
        wt, wf, wc = have
        if not mc <= wc:
            return False
        ids = list(mt)
        options = {a: [x for x in wt if mt[a] <= wt[x]] for a in ids}

        def go(i: int, chosen: dict) -> bool:
            if i == len(ids):
                return True
            for x in options[ids[i]]:
                chosen[ids[i]] = x
                if all((chosen[a], p, chosen[b]) in wf for a, p, b in mf if a in chosen and b in chosen) and go(i + 1, chosen):
                    return True
                del chosen[ids[i]]
            return False
        return go(0, {})

    def structure_key(self, a: dict) -> tuple:
        ids = {e["id"]: tuple(sorted(element_types(e))) for e in a["elements"]}
        flows = Counter((ids[f["from"]], f["relation"], ids[f["to"]]) for f in a["flows"] if f["from"] in ids and f["to"] in ids)
        return tuple(sorted(Counter(ids.values()).items())), tuple(sorted(flows.items())), tuple(sorted(self.sig.pattern(a)[2]))


def min_evidence(cfg: Config) -> int:
    return math.ceil(float((cfg.get("pattern_rule") or {}).get("lower_bound", 0)) * int(cfg["group"].get("sample_size", 8)))


def without_parts(a: dict) -> list[tuple[str, str, str, dict]]:
    out = []
    for e in a["elements"]:
        b = copy.deepcopy(a)
        b["elements"] = [x for x in b["elements"] if x["id"] != e["id"]]
        b["flows"] = [f for f in b["flows"] if e["id"] not in (f["from"], f["to"])]
        out.append(("element", e["id"], f"{' + '.join(element_types(e))}, called \"{e.get('label', '')}\"", b))
    for j, c in enumerate(a["contexts"]):
        b = copy.deepcopy(a)
        del b["contexts"][j]
        name = f"{c['class']}={c.get('existing') if c.get('existing') != 'new' else c.get('value')}"
        out.append(("context", name, name, b))
    return out


def decide(cfg: Config, vocab: Vocab, workflows: list[dict], patterns: list[dict], checks: dict[str, dict]) -> dict:
    mt, links = Matcher(vocab), same_risk_links(cfg)
    held = test_ids(cfg)
    train = [w for w in workflows if w["incident_id"] not in held]
    risks_of = {w["incident_id"]: {r["risk_id"] for r in w["answer"]["risks"]} for w in train}
    have = {w["incident_id"]: mt.workflow(w["answer"]) for w in train}
    same = lambda a, b: a == b or b in links[a]
    reports = lambda i, risk: any(same(risk, r) for r in risks_of[i])
    matched = lambda a: {i for i, w in have.items() if mt.fits(mt.need(a), w)}
    share = lambda ids, risk: sum(reports(i, risk) for i in ids) / len(ids) if ids else 0.0
    floor = min_evidence(cfg)
    P = {}
    for m in patterns:
        a, k = m["answer"], m["pattern_key"]
        hit = matched(a)
        P[k] = {"record": m, "risk": a["risk_id"], "matched": hit, "share": share(hit, a["risk_id"]),
                "base": share(set(have), a["risk_id"]), "evidence": {i for i in hit if reports(i, a["risk_id"])},
                "bounds": "pass" if checks[k]["pattern_validation"] == "pass" else
                "too generic" if checks[k]["too_generic"] == "yes" else "below the lower bound",
                "outcome": "", "merged_into": "", "narrower_than": [], "twins": []}
    alive = []
    for k, p in P.items():
        if p["bounds"] != "pass":
            p["outcome"] = f"rejected: {p['bounds']}"
        elif not p["share"] > p["base"]:
            p["outcome"] = "rejected: lift not above 1"
        elif len(p["evidence"]) < floor:
            p["outcome"] = f"rejected: fewer than {floor} evidence workflows"
        else:
            alive.append(k)
    by_structure = defaultdict(list)
    for k in alive:
        by_structure[mt.structure_key(P[k]["record"]["answer"])].append(k)
    kept = []
    for ks in by_structure.values():
        parts = []
        for k in ks:
            hit = [c for c in parts if any(same(P[k]["risk"], P[x]["risk"]) for x in c)]
            parts = [c for c in parts if c not in hit] + [[k] + [x for c in hit for x in c]]
        for c in parts:
            size = lambda x: (len(P[x]["record"].get("group_incident_ids") or P[x]["record"]["answer"]["support"]), x)
            best = max(c, key=size)
            for x in c:
                if x != best:
                    P[x]["outcome"], P[x]["merged_into"] = "merged: same structure and same risk", best
                    P[best]["evidence"] |= P[x]["evidence"]
            kept.append(best)
        for c in parts:
            for x in c:
                P[x]["twins"] = sorted(y for d in parts if d is not c for y in d)
    T = {k: (mt.need(P[k]["record"]["answer"]), mt.template(P[k]["record"]["answer"])) for k in kept}
    broader = {a: [b for b in kept if a != b and same(P[a]["risk"], P[b]["risk"])
                   and mt.fits(T[b][0], T[a][1]) and not mt.fits(T[a][0], T[b][1])] for a in kept}
    drop = {k for k in kept if broader[k] and not all(P[k]["share"] > P[b]["share"] for b in broader[k])}

    def target(k: str) -> str:
        while k in drop:
            k = max(broader[k], key=lambda b: (b not in drop, P[b]["share"], b))
        return k
    for k in kept:
        if k in drop:
            into = target(k)
            P[k]["outcome"], P[k]["merged_into"] = "merged: narrower pattern without a higher share", into
            P[into]["evidence"] |= {i for i in P[k]["evidence"] if i in P[into]["matched"]}
        else:
            P[k]["outcome"] = "accepted"
            P[k]["narrower_than"] = sorted(b for b in broader[k] if b not in drop)
    final = [k for k in kept if k not in drop]
    for p in P.values():
        p["twins"] = [x for x in p["twins"] if x in final]
    effects = []
    for k in final:
        p = P[k]
        for kind, part, name, b in without_parts(p["record"]["answer"]):
            wider = matched(b)
            s = share(wider, p["risk"])
            mark = NO_EFFECT if wider == p["matched"] else NOT_LOWER if s >= p["share"] else LOWER
            effects.append({"pattern_id": k, "part_kind": kind, "part": part, "part_name": name, "effect_of_removing": mark,
                              "matched_workflows": len(p["matched"]), "matched_without_part": len(wider),
                              "share": f"{p['share']:.4f}", "share_without_part": f"{s:.4f}"})
    return {"patterns": P, "final": final, "part_effects": effects, "outside_test": len(train), "matcher": mt, "have": have}


def run_rules(cfg: Config, vocab: Vocab | None = None) -> dict:
    vocab = vocab or Vocab()
    workflows, patterns = read_workflows(cfg), read_jsonl(out_file(cfg, "patterns.jsonl"))
    check_file = out_file(cfg, "check.csv")
    if not patterns or not check_file.exists():
        raise SystemExit("rules: needs output/patterns/patterns.jsonl and output/check/check.csv (run abstract and check)")
    checks = {r["pattern_id"]: r for r in read_csv(check_file)}
    res = decide(cfg, vocab, workflows, patterns, checks)
    P, final = res["patterns"], res["final"]
    write_csv(out_file(cfg, "pattern_rules.csv"), RULE_COLS, [
        {"pattern_id": k, "pattern_level": level_of(p["record"].get("level")), "risk_id": p["risk"],
         "matched_workflows": len(p["matched"]), "evidence_workflows": len(p["evidence"]), "share": f"{p['share']:.4f}",
         "base_share": f"{p['base']:.4f}", "lift": f"{p['share'] / p['base']:.2f}" if p["base"] else "",
         "bounds": p["bounds"], "outcome": p["outcome"], "merged_into": p["merged_into"],
         "narrower_than": " ".join(p["narrower_than"]), "shares_structure_with": " ".join(p["twins"])}
        for k, p in sorted(P.items())])
    write_csv(out_file(cfg, "part_effects.csv"), PART_EFFECT_COLS, res["part_effects"])
    by_id = {w["incident_id"]: w for w in workflows}
    risks = {r["nexus_id"]: r for r in read_csv(cfg.path("risks"))}
    stamp = accepted_mod.now()
    from .review import _workflow_snapshot
    versions, votes = [], []
    for k in final:
        m, ev = P[k]["record"], sorted(P[k]["evidence"])
        a = m["answer"]
        ver = accepted_mod.pattern_version(a)
        versions.append({"pattern_id": k, "version": ver, "first_seen": stamp, "answer": a, "evidence": ev,
                         "support_urls": {i: by_id[i]["url"] for i in ev if by_id[i].get("url")},
                         "risk_iri": risks[a["risk_id"]]["iri"], "level": level_of(m.get("level")),
                         "parent_key": m.get("parent_key", ""), "context": m.get("context", ""), "model": m.get("model", ""),
                         "model_version": m.get("model_version", ""), "prompt_sha256": m.get("prompt_sha256", ""),
                         "run_date": m.get("run_date", ""), "workflows": {i: _workflow_snapshot(by_id[i]) for i in ev}})
        votes.append({"kind": accepted_mod.PATTERN, "item": k, "version": ver, "reviewer": REVIEWER, "role": "judge",
                      "decision": "accept", "voted_at": stamp, "evidence": " ".join(ev),
                      "risk_located_at_ids": " ".join(located_at(a)), "replaced_by": "", "reasons": "", "url": "",
                      "note": "bounds, lift above 1, minimum evidence, merge and narrower-pattern rules", "broader": ""})
    accepted_mod.store_versions(cfg, versions)
    added = accepted_mod.append_votes(cfg, votes)
    derived = accepted_mod.derive(cfg, vocab)
    outcomes = Counter(p["outcome"] for p in P.values())
    marks = Counter(r["effect_of_removing"] for r in res["part_effects"])
    return {"candidates": len(P), "accepted": len(final), "outcomes": dict(sorted(outcomes.items())),
            "accepted_by_level": dict(Counter(level_of(P[k]["record"].get("level")) for k in final)),
            "evidence_links": sum(len(P[k]["evidence"]) for k in final),
            "evidence_workflows": len(set().union(*(P[k]["evidence"] for k in final))) if final else 0,
            "effect_of_removing_a_part": dict(marks), "votes_added": added, **derived}
