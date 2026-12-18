"""Validate example instances against AIRISP (snapshot + local patches + draft extension) and its shapes.

  .venv/bin/python -I profile_kg/validate_example.py [data.ttl ...]   (default: ontology/examples/cases_example.ttl)
Prints violations, and the risk patterns AIRISP's PatternDetectionShape finds per workflow (sh:Info).
"""
import sys
from pathlib import Path

import pyshacl
from rdflib import Graph

HERE = Path(__file__).resolve().parent
O = HERE / "ontology"


def graphs(data_files):
    g = Graph()
    for f in (O / "airisp/airisp.ttl", O / "airisp/contexts.ttl", O / "airisp_patches.ttl", O / "airisp_extension.ttl", O / "beam/core.ttl", O / "airisp_beam_alignment.ttl",
              *data_files):
        g.parse(f)
    sh = Graph().parse(O / "airisp/shapes.ttl").parse(O / "airisp_extension_shapes.ttl")
    return g, sh


def main(argv):
    files = [Path(a) for a in argv] or [O / "examples/cases_example.ttl"]
    g, sh = graphs(files)
    conforms, rg, _ = pyshacl.validate(g, shacl_graph=sh, advanced=True, allow_infos=True)
    q = """PREFIX sh: <http://www.w3.org/ns/shacl#>
           SELECT ?sev ?focus ?msg WHERE { ?r a sh:ValidationResult ; sh:resultSeverity ?sev ; sh:focusNode ?focus ;
                                           sh:resultMessage ?msg } ORDER BY ?sev ?focus"""
    rows = list(rg.query(q))
    bad = [r for r in rows if not str(r.sev).endswith("Info")]
    print(f"{len(g)} triples; conforms: {conforms}; violations or warnings: {len(bad)}")
    for r in bad:
        print(f"  {str(r.sev).split('#')[-1]}: {r.focus}  {r.msg}")
    print("pattern matches (AIRISP PatternDetectionShape):")
    for r in rows:
        if str(r.sev).endswith("Info"):
            print(f"  {str(r.focus).split('/')[-1]}: {r.msg}")
    return 0 if conforms else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
