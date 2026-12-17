import datetime
import hashlib
import html
import json
import re
import shutil
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]

USECASES = "doc_local/paper_analysis/queries/usecases"
PROMPTS = "extractor/llm_motif/prompts"

LISTINGS = [
    {"id": "shape", "title": "airisp:PatternDetectionShape", "lang": "turtle", "open": True,
     "source": "ontology/new_design/shapes.ttl",
     "first": "airisp:PatternDetectionShape a sh:NodeShape ;", "last": "    ] ."},
    {"id": "uc3", "title": "UC3: risk patterns missing one required application context", "lang": "sparql",
     "open": True, "source": f"{USECASES}/uc3_patterns_missing_context.rq"},
    {"id": "prompt-extraction", "title": "Incident extraction prompt", "lang": "markdown", "open": False,
     "source": f"{PROMPTS}/extract_workflow.md"},
    {"id": "prompt-judge", "title": "Judge prompt", "lang": "markdown", "open": False,
     "source": f"{PROMPTS}/judge_workflow.md"},
    {"id": "prompt-abstraction", "title": "Abstraction prompt", "lang": "markdown", "open": False,
     "source": f"{PROMPTS}/abstract_pattern.md"},
    {"id": "uc1", "title": "UC1: detected risk patterns and their risk locations", "lang": "sparql", "open": True,
     "source": f"{USECASES}/uc1_detected_patterns.rq"},
    {"id": "uc2-knowledge", "title": "UC2: knowledge about a risk entry across the catalogues", "lang": "sparql",
     "open": True, "source": f"{USECASES}/uc2_risk_knowledge.rq"},
    {"id": "uc2-evidence", "title": "UC2: closest evidence workflows", "lang": "sparql", "open": True,
     "source": f"{USECASES}/uc2_closest_evidence.rq"},
]

FIGURES = [
    {"id": "kg-summary", "source": "doc_local/paper_analysis/output/kg_summary_layout_B.png",
     "target": "kg_summary.png"},
    {"id": "detection-example", "source": "doc_local/Appendix/detection_example.png",
     "target": "detection_example.png"},
]

SPARQL_KEYWORDS = (
    "PREFIX SELECT DISTINCT WHERE FILTER NOT EXISTS OPTIONAL UNION BIND AS GROUP ORDER BY DESC ASC IN "
    "COUNT GROUP_CONCAT COALESCE CONCAT STRENDS STR LIMIT HAVING VALUES"
).split()

SPARQL = re.compile(
    r"(?P<s>\"(?:[^\"\\\n]|\\.)*\")"
    r"|(?P<i><[^<>\s]*>)"
    r"|(?P<c>#[^\n]*)"
    r"|(?P<v>[?$][A-Za-z_][A-Za-z0-9_]*)"
    r"|(?P<k>\b(?:" + "|".join(sorted(SPARQL_KEYWORDS, key=len, reverse=True)) + r")\b)"
    r"|(?P<p>[A-Za-z][\w-]*:[\w-]*)"
    r"|(?P<n>\b\d+(?:\.\d+)?\b)"
)

TURTLE = re.compile(
    r"(?P<q>\"\"\"[\s\S]*?\"\"\")"
    r"|(?P<s>\"(?:[^\"\\\n]|\\.)*\")"
    r"|(?P<i><[^<>\s]*>)"
    r"|(?P<c>#[^\n]*)"
    r"|(?P<k>@prefix\b|(?<=\s)a(?=\s))"
    r"|(?P<p>[A-Za-z][\w-]*:[\w-]*)"
    r"|(?P<n>\b\d+(?:\.\d+)?\b)"
)

MARKDOWN = re.compile(
    r"(?P<h>^#{1,6} [^\n]*$)"
    r"|(?P<k>^[ \t]*(?:[-*]|\d+\.)(?= ))"
    r"|(?P<s>`[^`\n]+`)"
    r"|(?P<b>\*\*[^*\n]+\*\*)"
    r"|(?P<v>\{[A-Za-z_]+\})",
    re.M,
)


def span(kind, text):
    return f'<span class="t-{kind}">{html.escape(text, quote=False)}</span>'


def highlight(text, lang):
    pattern = {"sparql": SPARQL, "turtle": TURTLE, "markdown": MARKDOWN}[lang]
    out, pos = [], 0
    for m in pattern.finditer(text):
        out.append(html.escape(text[pos:m.start()], quote=False))
        kind, token = m.lastgroup, m.group()
        if kind == "q":
            out.append(span("s", '"""') + highlight(token[3:-3], "sparql") + span("s", '"""'))
        else:
            out.append(span(kind, token))
        pos = m.end()
    out.append(html.escape(text[pos:], quote=False))
    return "".join(out)


def git(*args):
    return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True)


def tracked(source):
    return git("ls-files", "--error-unmatch", source).returncode == 0


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def read_listing(spec):
    raw = (ROOT / spec["source"]).read_bytes()
    lines = raw.decode("utf-8").replace("\r\n", "\n").split("\n")
    if lines[-1] == "":
        lines.pop()
    first, last = 1, len(lines)
    if "first" in spec:
        first = lines.index(spec["first"]) + 1
        last = lines.index(spec["last"], first) + 1
    text = "\n".join(lines[first - 1:last]) + "\n"
    return {
        "id": spec["id"],
        "source": spec["source"],
        "file_sha256": sha256(raw),
        "file_lines": len(lines),
        "first_line": first,
        "last_line": last,
        "lines": last - first + 1,
        "text_sha256": sha256(text.encode("utf-8")),
        "crlf_in_file": b"\r\n" in raw,
        "tracked": tracked(spec["source"]),
    }, text


def render_listing(spec, info, text):
    whole = info["lines"] == info["file_lines"]
    extent = f'{info["lines"]} lines' if whole else f'lines {info["first_line"]}–{info["last_line"]} of {info["file_lines"]}'
    untracked = "" if info["tracked"] else ' <span class="note">(not in the repository at this commit)</span>'
    return (
        f'<figure class="listing" id="listing-{spec["id"]}">\n'
        f'<details{" open" if spec["open"] else ""}>\n'
        f'<summary><span class="listing-title">{html.escape(spec["title"])}</span> '
        f'<span class="listing-extent">{info["lines"]} lines</span></summary>\n'
        f'<div class="code"><button class="copy" type="button" data-copy="code-{spec["id"]}">Copy</button>'
        f'<pre><code id="code-{spec["id"]}" class="lang-{spec["lang"]}" data-sha256="{info["text_sha256"]}">'
        f'{highlight(text, spec["lang"])}</code></pre></div>\n'
        f'<figcaption>Source: <code>{html.escape(spec["source"])}</code>, {extent}{untracked}.<br>'
        f'sha256 of the file: <code class="hash">{info["file_sha256"]}</code></figcaption>\n'
        f'</details>\n</figure>'
    )


def main():
    in_git = [spec["source"] for spec in LISTINGS if tracked(spec["source"])]
    commit = git("log", "-1", "--format=%H", "--", *in_git).stdout.strip()
    built = datetime.date.today().isoformat()
    page = (HERE / "template.html").read_text(encoding="utf-8")
    page = page.replace("{{commit}}", commit).replace("{{commit_short}}", commit[:7]).replace("{{built}}", built)
    assert "{{" not in page
    manifest = {"commit": commit, "built": built, "listings": [], "figures": []}
    for spec in LISTINGS:
        info, text = read_listing(spec)
        manifest["listings"].append(info)
        marker = f'<!--listing:{spec["id"]}-->'
        assert page.count(marker) == 1, marker
        page = page.replace(marker, render_listing(spec, info, text))
    for fig in FIGURES:
        source = ROOT / fig["source"]
        shutil.copyfile(source, HERE / fig["target"])
        manifest["figures"].append({
            "id": fig["id"], "source": fig["source"], "target": fig["target"],
            "sha256": sha256(source.read_bytes()), "tracked": tracked(fig["source"]),
        })
    assert "<!--listing:" not in page
    (HERE / "index.html").write_text(page, encoding="utf-8", newline="\n")
    (HERE / "listings.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8", newline="\n")
    for item in manifest["listings"]:
        print(item["id"], item["source"], item["lines"], item["file_sha256"])


if __name__ == "__main__":
    main()
