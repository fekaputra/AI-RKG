"""Build AIRISP-KG from the profile_kg outputs: one graph with the ontology layer, the cases and the risk patterns.

This pipeline is separate from the repository's main build (scripts/, `make`); it reads only profile_kg's own
inputs and outputs. Run the earlier steps first (docs/kg_construction.md):

  .venv/bin/python -I profile_kg/flatten.py && .venv/bin/python -I profile_kg/map.py
  .venv/bin/python -I profile_kg/pattern_shapes.py --all
  .venv/bin/python -I profile_kg/build_kg.py [--validate]

Output in profile_kg/data/kg/:
  airisp-kg.nt     the KG: ontology layer + cases + risk patterns, sorted N-Triples (byte-identical between runs)
  instances.nt     the cases and patterns only, without the ontology layer
  stats.md         triples per part, instances per class, checks
  MANIFEST.json    SHA-256 of every input and output
--sample=N [--seed=S] validates the KG with N randomly chosen pattern shapes (data/pattern_shapes/shapes.ttl) and
checks each: the systems it flags must be the pattern's support (airisp:support) and include every system whose
finding the pattern derives from (prov:wasDerivedFrom). Result in sample_check.md.
--validate also runs the integrity shapes (AIRISP's, without PatternDetectionShape, + the extension's) on the KG.
"""
from __future__ import annotations

import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

from rdflib import OWL, RDF, Graph, URIRef

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "profile_kg"
O = P / "ontology"
OUT = P / "data/kg"
A = "https://w3id.org/airisp#"
DATA = "https://w3id.org/airisp/data/"

ONTOLOGY = [O / "airisp/airisp.ttl", O / "airisp/contexts.ttl", O / "airisp_patches.ttl", O / "airisp_extension.ttl",
            O / "airisp_beam_alignment.ttl"]
SHAPES = [O / "airisp/shapes.ttl", O / "airisp_extension_shapes.ttl"]
PATTERN_SHAPES = P / "data/pattern_shapes/shapes.ttl"
INSTANCES = {"cases": P / "data/rdf_all/cases.nt", "patterns": P / "data/pattern_shapes/patterns.ttl"}


def sha(f: Path) -> str:
    return hashlib.sha256(f.read_bytes()).hexdigest()


def nt(g: Graph) -> str:
    lines = {l for l in g.serialize(format="nt", encoding="utf-8").decode("utf-8").splitlines() if l.strip()}
    return "\n".join(sorted(lines)) + "\n"


def load(f: Path) -> Graph:
    return Graph().parse(f, format="nt" if f.suffix == ".nt" else "turtle")


def main(argv: list[str]) -> None:
    missing = [f for f in ONTOLOGY + list(INSTANCES.values()) if not f.exists()]
    if missing:
        sys.exit("build_kg: missing " + ", ".join(str(f.relative_to(ROOT)) for f in missing)
                 + " - run the earlier profile_kg steps first (docs/kg_construction.md)")
    onto = Graph()
    for f in ONTOLOGY:
        onto.parse(f, format="turtle")
    parts = {k: load(f) for k, f in INSTANCES.items()}
    inst = Graph()
    for g in parts.values():
        inst += g
    kg = onto + inst
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "airisp-kg.nt").write_text(nt(kg), encoding="utf-8")
    (OUT / "instances.nt").write_text(nt(inst), encoding="utf-8")

    # checks: every IRI in the AIRISP or data namespace that is used as an object is also described
    subjects = set(kg.subjects())
    dangling = sorted({str(o) for o in kg.objects() if isinstance(o, URIRef)
                       and str(o).startswith((A, DATA, "https://w3id.org/airisp/risk/")) and o not in subjects})
    classes = Counter(str(o).replace(A, "airisp:") for s, o in inst.subject_objects(RDF.type)
                      if o != OWL.NamedIndividual)
    lines = ["# AIRISP-KG (profile_kg)", "",
             "| Part | Triples |", "|---|---|",
             f"| ontology layer ({', '.join(f.name for f in ONTOLOGY)}) | {len(onto)} |"]
    lines += [f"| {k} (`{f.relative_to(ROOT)}`) | {len(parts[k])} |" for k, f in INSTANCES.items()]
    lines += [f"| **KG** (`airisp-kg.nt`) | **{len(kg)}** |", "",
              f"Dangling IRIs (used as object in the AIRISP, risk or data namespace, never described): {len(dangling)}", ""]
    lines += [f"- `{d}`" for d in dangling[:30]]
    lines += ["", "## Instances per class", "", "| Class | Instances |", "|---|---|"]
    lines += [f"| {c} | {n} |" for c, n in sorted(classes.items(), key=lambda x: (-x[1], x[0]))]

    if "--validate" in argv:
        import pyshacl
        shapes = Graph()
        for f in SHAPES:
            shapes.parse(f, format="turtle")
        # AIRISP's PatternDetectionShape matches every RiskPattern in the data against every workflow (12,064 x
        # 2,497): left out; the patterns are checked by their own shapes (pattern_shapes.py --check, select_shapes)
        detect = URIRef(A + "PatternDetectionShape")
        drop = [detect]
        while drop:
            n = drop.pop()
            for p_, o in list(shapes.predicate_objects(n)):
                shapes.remove((n, p_, o))
                if not isinstance(o, URIRef):
                    drop.append(o)
        conforms, rg, _ = pyshacl.validate(kg, shacl_graph=shapes, advanced=True, allow_warnings=True)
        sev = Counter(str(o).split("#")[-1] for o in rg.objects(None, URIRef("http://www.w3.org/ns/shacl#resultSeverity")))
        lines += ["", "## SHACL", "", f"Shapes: {', '.join(f.name for f in SHAPES)}. Conforms: {conforms}; results: "
                  + (", ".join(f"{k} {v}" for k, v in sorted(sev.items())) or "none")
                  + ". Integrity shapes only: AIRISP's PatternDetectionShape is left out (pattern detection is step 4)."]
    (OUT / "stats.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    opts = dict(a.split("=", 1) for a in argv if "=" in a)
    if "--sample" in opts:
        res = sample_check(kg, int(opts["--sample"]), int(opts.get("--seed", 1)))
        (OUT / "sample_check.md").write_text("\n".join(res) + "\n", encoding="utf-8")
    manifest = {"inputs": {str(f.relative_to(ROOT)): sha(f) for f in ONTOLOGY + list(INSTANCES.values())},
                "outputs": {f: sha(OUT / f) for f in ("airisp-kg.nt", "instances.nt")},
                "triples": {"ontology": len(onto), **{k: len(g) for k, g in parts.items()}, "kg": len(kg)}}
    (OUT / "MANIFEST.json").write_text(json.dumps(manifest, indent=1) + "\n", encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)}/airisp-kg.nt: {len(kg)} triples (ontology {len(onto)}, "
          + ", ".join(f"{k} {len(g)}" for k, g in parts.items()) + f"); dangling IRIs: {len(dangling)}")


def closure(src: Graph, node, out: Graph) -> None:
    from rdflib import BNode
    for p_, o in src.predicate_objects(node):
        out.add((node, p_, o))
        if isinstance(o, BNode) or (str(p_).endswith("#prefixes") and (o, None, None) not in out):
            closure(src, o, out)


def sample_check(kg: Graph, n: int, seed: int) -> list[str]:
    """Validate the KG with n random pattern shapes; compare flagged systems with support and evidence."""
    import random
    import time
    import pyshacl
    from rdflib import Literal, Namespace
    SH = Namespace("http://www.w3.org/ns/shacl#")
    DCT = Namespace("http://purl.org/dc/terms/")
    PROV = Namespace("http://www.w3.org/ns/prov#")
    all_shapes = Graph().parse(PATTERN_SHAPES, format="turtle")
    names = sorted(all_shapes.subjects(RDF.type, SH.NodeShape))
    chosen = random.Random(seed).sample(names, n)
    lines = [f"# Sample check of pattern shapes", "", f"{n} of {len(names)} shapes, chosen with seed {seed}; "
             "each validated on the whole KG (`airisp-kg.nt`).", "",
             "| Shape | Severity | Flagged | Support | Evidence systems flagged | Time | Result |", "|---|---|---|---|---|---|---|"]
    ok_all = True
    for sh_ in chosen:
        g = Graph()
        closure(all_shapes, sh_, g)
        pattern = all_shapes.value(sh_, DCT.source)
        support = int(kg.value(pattern, URIRef(A + "support")))
        evidence = {str(f).split("/case/")[1].split("/")[0] for f in kg.objects(pattern, PROV.wasDerivedFrom)}
        t = time.time()
        _, rg, _ = pyshacl.validate(kg, shacl_graph=g, advanced=True, allow_warnings=True)
        flagged = {str(f).split("/system/")[1] for f in rg.objects(None, SH.focusNode)}
        ok = len(flagged) == support and evidence <= flagged
        ok_all &= ok
        sev = str(all_shapes.value(sh_, SH.severity)).split("#")[-1]
        lines.append(f"| `{str(sh_).split('/')[-1]}` | {sev} | {len(flagged)} | {support} | "
                     f"{len(evidence & flagged)} of {len(evidence)} | {time.time() - t:.0f} s | {'PASS' if ok else 'FAIL'} |")
        print(lines[-1], flush=True)
    lines += ["", f"**{'PASS' if ok_all else 'FAIL'}**"]
    return lines


if __name__ == "__main__":
    main(sys.argv[1:])
