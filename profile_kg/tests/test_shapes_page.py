"""The shapes page (shapes_page/render.js) gives the same patterns.ttl and shapes.ttl as pattern_render.render,
and the same selections as select_shapes.py. Needs Node and the generated data (pattern_shapes.py --all)."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
D = ROOT / "profile_kg/data/pattern_shapes"
JS = ROOT / "profile_kg/shapes_page/render.js"

pytestmark = pytest.mark.skipif(not shutil.which("node") or not (D / "patterns_data.json").exists(),
                                reason="needs node and profile_kg/data/pattern_shapes (run pattern_shapes.py --all)")

SCRIPT = """
const R = require(process.argv[1]), fs = require("fs"), D = process.argv[2];
const data = JSON.parse(fs.readFileSync(D + "/patterns_data.json", "utf8"));
const [p, s] = R.render(data);
const f = {specific: true, kinds: ["architecture"], minLift: 2, catalogues: ["owasp"]};
console.log(JSON.stringify({patterns: p === fs.readFileSync(D + "/patterns.ttl", "utf8"),
  shapes: s === fs.readFileSync(D + "/shapes.ttl", "utf8"),
  counts: [R.select(data, {specific: true}).length, R.select(data, {specific: true, kinds: ["combination"]}).length,
           R.select(data, {kinds: ["architecture"], minSupport: 10}).length, R.select(data, {catalogues: ["owasp"], minLift: 2}).length],
  query: R.selectionQuery(f)}));
"""


def test_page_matches_python():
    out = json.loads(subprocess.run(["node", "-e", SCRIPT, str(JS), str(D)], capture_output=True, text=True,
                                    check=True).stdout)
    assert out["patterns"] and out["shapes"]
    import sys
    sys.path.insert(0, str(ROOT / "profile_kg"))
    import select_shapes as ss
    assert out["query"] == ss.selection_query({"--specific": "1", "--kind": "architecture", "--min-lift": "2",
                                               "--catalogue": "owasp"})
    data = json.loads((D / "patterns_data.json").read_text(encoding="utf-8"))
    spec = [g for g in data["groups"] if g["spec"]]
    assert out["counts"][0] == len(spec)
    assert out["counts"][1] == sum(data["patterns"][g["p"]]["kind"] == "combination" for g in spec)
