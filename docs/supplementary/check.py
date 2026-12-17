import hashlib
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ANCHORS = ["shape", "uc2-query", "uc3-query", "prompts", "detection-example", "uc1-query", "content", "parameters",
           "test-split", "judge-audit"]
PROMPTS = ROOT / "extractor/llm_motif/prompts"
JOINT = {
    "hash-extraction": ["extract_workflow.md", "abstract_pattern.md"],
    "hash-judge": ["judge_workflow.md", "judge_pattern.md"],
}
OLD_NAMES = re.compile(r"\bak:|airism|airkg", re.I)


class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ids, self.links, self.external, self.placeholders = [], [], [], []
        self.code, self.texts, self.copy = None, {}, []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "id" in a:
            self.ids.append(a["id"])
        if tag == "a" and a.get("href", "").startswith("#"):
            self.links.append(a["href"][1:])
        if tag in ("script", "img", "link", "iframe") and re.match(r"(https?:)?//", a.get("src", a.get("href", ""))):
            self.external.append(a)
        if "data-placeholder" in a:
            self.placeholders.append(a["data-placeholder"])
        if "data-copy" in a:
            self.copy.append(a["data-copy"])
        if tag == "code" and a.get("id", "").startswith("code-"):
            self.code = a["id"]
            self.texts[self.code] = ""

    def handle_endtag(self, tag):
        if tag == "code":
            self.code = None

    def handle_data(self, data):
        if self.code:
            self.texts[self.code] += data


def source_text(item):
    lines = (ROOT / item["source"]).read_bytes().decode("utf-8").replace("\r\n", "\n").split("\n")
    return "\n".join(lines[item["first_line"] - 1:item["last_line"]]) + "\n"


def main():
    html_text = (HERE / "index.html").read_text(encoding="utf-8")
    manifest = json.loads((HERE / "listings.json").read_text(encoding="utf-8"))
    page = Page()
    page.feed(html_text)
    ok = True

    print("LISTINGS")
    for item in manifest["listings"]:
        on_page = page.texts.get("code-" + item["id"])
        source = source_text(item)
        file_hash = hashlib.sha256((ROOT / item["source"]).read_bytes()).hexdigest()
        equal = on_page == source and file_hash == item["file_sha256"]
        ok &= equal
        old = sorted(set(OLD_NAMES.findall(source)))
        print(f'  {item["id"]}: equal to source {equal}; {item["lines"]} lines; copy button {"code-" + item["id"] in page.copy}; '
              f'old names {old or "none"}; in git {item["tracked"]}')
        if not item["id"].startswith("prompt-"):
            ok &= not old
    ok &= len(page.texts) == len(manifest["listings"])

    print("ANCHORS")
    for anchor in ANCHORS:
        print(f"  #{anchor}: {page.ids.count(anchor) == 1}")
        ok &= page.ids.count(anchor) == 1
    broken = [link for link in page.links if link not in page.ids]
    duplicates = sorted({i for i in page.ids if page.ids.count(i) > 1})
    print(f"  links in the page {len(page.links)}, broken {broken}, duplicate ids {duplicates}")
    ok &= not broken and not duplicates

    print("PROMPT HASHES")
    for element, names in JOINT.items():
        h = hashlib.sha256()
        for name in names:
            h.update(name.encode() + b"\0" + (PROMPTS / name).read_bytes() + b"\0")
        on_page = re.search(f'id="{element}">([0-9a-f]+)<', html_text).group(1)
        print(f"  {element}: recomputed equals page {h.hexdigest() == on_page}")
        ok &= h.hexdigest() == on_page

    print("EXTERNAL RESOURCES", page.external or "none",
          "| @import or url():", bool(re.search(r"@import|url\(", html_text)))
    ok &= not page.external
    print("PLACEHOLDERS")
    for name in page.placeholders:
        print("  " + name)
    print("RESULT", "ok" if ok else "FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
