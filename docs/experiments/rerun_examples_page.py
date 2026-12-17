"""Build the prompt-and-examples page (index.html) from the files in docs/experiments/rerun_20261217_examples.

Run from the repo root:
  .venv/bin/python -I docs/experiments/rerun_examples_page.py docs/experiments/rerun_20261217_examples
"""
import json, html, pathlib, sys
D = pathlib.Path(sys.argv[1])
meta = json.loads((D / "meta.json").read_text())
esc = html.escape
system = (D / "system_prompt.md").read_text()
order = ["aiid-1014", "aiid-100", "avid-AVID-2026-R0062"]
names = {"aiid-1014": "Malta deepfake nudes", "aiid-100": "French welfare robo-debt", "avid-AVID-2026-R0062": "Prompt injection, “correction” tactic"}

def cls(e):
    return " + ".join([e["class"], *e.get("extra_classes", [])])

def answer_view(a):
    out = []
    out.append('<h4>Elements</h4><table class="stack"><thead><tr><th>id</th><th>Class</th><th>Label</th><th>Evidence</th><th>Rationale</th></tr></thead><tbody>')
    for e in a["elements"]:
        ev = esc(e["evidence"]) if e["evidence"] else '<span class="imp">implied (no evidence)</span>'
        fp = ' <span class="fp">failure point</span>' if e["id"] == a.get("failure_point") else ""
        out.append(f'<tr><td>{esc(e["id"])}</td><td><b>{esc(cls(e))}</b></td><td>{esc(e["label"])}{fp}</td><td>{ev}</td><td>{esc(e["rationale"])}</td></tr>')
    out.append("</tbody></table>")
    out.append('<h4>Flows</h4><table class="stack"><thead><tr><th>From</th><th>Relation</th><th>To</th><th>Rationale</th></tr></thead><tbody>')
    for f in a["flows"]:
        out.append(f'<tr><td>{esc(f["from"])}</td><td>{esc(f["relation"])}</td><td>{esc(f["to"])}</td><td>{esc(f.get("rationale",""))}</td></tr>')
    out.append("</tbody></table>")
    out.append('<h4>Application context</h4><table class="stack"><thead><tr><th>Dimension</th><th>Value</th><th>Rationale</th></tr></thead><tbody>')
    for c in a["contexts"]:
        v = c["existing"] if c["existing"] != "new" else f'new: {c["value"]} (under {c.get("broader","")})'
        out.append(f'<tr><td>{esc(c["class"])}</td><td>{esc(v)}</td><td>{esc(c["rationale"])}</td></tr>')
    out.append("</tbody></table>")
    st = a.get("affected_stakeholders") or []
    out.append('<h4>Affected stakeholders</h4>')
    if st:
        out.append('<table class="stack"><thead><tr><th>Stakeholder</th><th>Value</th><th>Evidence</th><th>Rationale</th></tr></thead><tbody>')
        for s in st:
            out.append(f'<tr><td>{esc(s["existing"])}</td><td>{esc(s["value"])}</td><td>{esc(s.get("evidence",""))}</td><td>{esc(s.get("rationale",""))}</td></tr>')
        out.append("</tbody></table>")
    else:
        out.append("<p>None named.</p>")
    out.append(f'<p><b>Failure point:</b> {esc(a.get("failure_point",""))} — {esc(a.get("failure_point_rationale",""))}</p>')
    out.append('<h4>Risks</h4><table class="stack"><thead><tr><th>Risk</th><th>Confidence</th><th>Rationale</th></tr></thead><tbody>')
    for r in a["risks"]:
        out.append(f'<tr><td><b>{esc(r["risk_id"])}</b></td><td><span class="c-{esc(r["confidence"])}">{esc(r["confidence"])}</span></td><td>{esc(r["rationale"])}</td></tr>')
    out.append("</tbody></table>")
    if a.get("risk_chain"):
        out.append("<p><b>Risk chain:</b> " + "; ".join(esc(f'{c["cause"]} → {c["effect"]}') for c in a["risk_chain"]) + "</p>")
    out.append(f'<p><b>Overall confidence:</b> {esc(a.get("confidence",""))}</p>')
    if a.get("issues"):
        out.append("<h4>Issues reported</h4><ul>" + "".join(f"<li>{esc(i)}</li>" for i in a["issues"]) + "</ul>")
    return "".join(out)

def block(id_, text):
    return (f'<div class="code"><button class="copy" data-t="{id_}">Copy</button>'
            f'<pre id="{id_}">{esc(text)}</pre></div>')

cards, sections = [], []
for k in order:
    m = meta[k]
    a = json.loads((D / f"answer_{k}.json").read_text())
    user = (D / f"user_prompt_{k}.md").read_text()
    mit = "no MIT label (top 4 MIT candidates)" if not m["mit"][0] else f'MIT {m["mit"][0].rsplit("-",1)[-1]} · {m["mit"][1]} · {m["mit"][2]} · {m["mit"][3]}'
    risks = ", ".join(f'{r["risk_id"]} ({r["confidence"]})' for r in a["risks"])
    anchor = k.replace("aiid-", "aiid").replace("avid-AVID-2026-R0062", "avid0062")
    cards.append(f'<a class="card" href="#{anchor}"><span class="id">{esc(k)}</span><b>{esc(names[k])}</b>'
                 f'<span>{esc(mit)}</span><span class="rk">{esc(risks)}</span>'
                 f'<span class="tk">{int(m["tokens"][0]):,} in · {int(m["tokens"][1]):,} out tokens</span></a>')
    sections.append(f'<section id="{anchor}"><h2>{esc(k)}: {esc(m["title"])}</h2><p class="sub">{esc(mit)}</p>'
                    f'<h3>Answer</h3>{answer_view(a)}'
                    f'<details><summary>User prompt for this incident ({len(user):,} characters)</summary>{block("u-"+anchor, user)}</details>'
                    f'<details><summary>Raw answer JSON</summary>{block("j-"+anchor, json.dumps(a, indent=2, ensure_ascii=False))}</details></section>')

page = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Profile re-run: prompt and examples</title>
<meta name="claude:search" content="A reference page showing the full LLM prompt used to profile AI incidents into knowledge-graph architectures, and three example answers. Each answer lists elements, flows, application context, stakeholders and risks in tables, with the raw prompt and JSON in expandable sections. It reads like an engineering datasheet or a prompt inspection report.">
<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@600&family=Inter:wght@400;600&display=swap" rel="stylesheet">
<style>
:root{{color-scheme:light dark;--bg:light-dark(#ffffff,#0a0d18);--ink:light-dark(#111,#e8ebf5);--zone:light-dark(#eef2ff,#141a2e);--line:light-dark(#d5dbef,#28304a);--cob:#1240e0;--mute:light-dark(#4a5068,#a3aac2)}}
:root[data-theme=light]{{color-scheme:light}}:root[data-theme=dark]{{color-scheme:dark}}
*{{box-sizing:border-box;min-width:0}}
body{{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 Inter,system-ui,sans-serif;overflow-x:clip}}
pre,.scroll{{overflow-x:auto}}code{{overflow-wrap:anywhere}}html{{scroll-padding-top:72px}}
header{{background:var(--cob);color:#fff;padding:28px 16px}}
header div,main,nav div{{max-width:1240px;margin:0 auto}}
h1,h2,h3{{font-family:'Space Grotesk',sans-serif;line-height:1.1}}
h1{{font-size:clamp(32px,5vw,48px);margin:0 0 8px}}
header p{{margin:0;max-width:70ch;opacity:.92}}
nav{{background:var(--zone);border-bottom:1px solid var(--line);padding:10px 16px}}
nav div{{display:flex;gap:16px;flex-wrap:wrap}}nav a{{color:var(--ink);font-weight:600}}
main{{padding:0 16px 60px}}
.cards{{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:12px;margin:24px 0}}
.card{{display:flex;flex-direction:column;gap:4px;padding:16px;background:var(--zone);border:1px solid var(--line);color:var(--ink);text-decoration:none}}
.card .id{{font-size:13px;color:var(--mute)}}.card b{{font-family:'Space Grotesk',sans-serif;font-size:20px}}
.card .rk{{font-size:14px}}.card .tk{{font-size:13px;color:var(--mute)}}
.changes{{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:12px}}
.changes div{{border-top:4px solid var(--cob);padding:10px 0}}.changes b{{display:block;font-family:'Space Grotesk',sans-serif;font-size:18px}}
section{{border-top:1px solid var(--line);margin-top:36px;padding-top:8px}}
h2{{font-size:28px;margin:16px 0 4px}}.sub{{color:var(--mute);margin:0 0 8px}}
h4{{margin:20px 0 6px;font-size:16px}}
table{{border-collapse:collapse;width:100%;font-size:14px}}th,td{{text-align:left;vertical-align:top;padding:6px 8px;border-bottom:1px solid var(--line)}}
th{{background:var(--zone)}}
.imp{{color:#c1121f;font-weight:600}}.fp{{background:#c1121f;color:#fff;font-size:12px;padding:1px 6px;margin-left:4px}}
.c-high{{color:#0a7a3d;font-weight:600}}.c-medium{{color:#9a6a00;font-weight:600}}.c-low{{color:#c1121f;font-weight:600}}
details{{margin:12px 0;border:1px solid var(--line)}}summary{{cursor:pointer;padding:12px;font-weight:600;background:var(--zone);min-height:44px}}
summary:focus-visible,button:focus-visible,a:focus-visible{{outline:3px solid var(--cob);outline-offset:2px}}
.code{{position:relative}}pre{{margin:0;padding:16px;font-size:13px;line-height:1.45;white-space:pre-wrap;word-break:break-word;max-height:70vh;overflow:auto}}
.copy{{position:sticky;float:right;top:8px;margin:8px;min-height:44px;min-width:64px;font:600 14px Inter,sans-serif;background:var(--cob);color:#fff;border:0;cursor:pointer}}
@media(max-width:600px){{table{{font-size:13px}}.stack thead{{display:none}}.stack tr{{display:grid;padding-block:10px}}.stack td{{display:flow-root;border:0;padding:3px 0;padding-inline-start:8em;text-align:start}}.stack td::before{{content:attr(data-l);float:inline-start;width:7.5em;margin-inline-start:-8em;white-space:normal}}.stack td:empty{{display:none}}}}
</style><script>new MutationObserver(()=>{{for(const c of document.querySelectorAll('.stack td:not([data-l])')){{let i=0,p=c;while(p=p.previousElementSibling)i+=p.colSpan;c.dataset.l=c.closest('table').rows[0].cells[i]?.textContent||''}}}}).observe(document,{{childList:true,subtree:true}})</script></head><body>
<header><div><h1>Profile re-run: full prompt and three example answers</h1>
<p>The prompt the re-run of 500 incidents will send to Claude Haiku 5.5, and three live test answers produced with it (2026-12-17). Not yet run on the full sample.</p></div></header>
<nav><div><a href="#setup">Setup</a><a href="#aiid1014">aiid-1014</a><a href="#aiid100">aiid-100</a><a href="#avid0062">avid-R0062</a><a href="#system">System prompt</a></div></nav>
<main>
<div class="cards">{''.join(cards)}</div>
<section id="setup"><h2>What changed from the 7 Dec run</h2><div class="changes">
<div><b>Every Infer uses Data and a Model</b>Missing ones are added as implied elements with empty evidence; a step without a model is a Transform.</div>
<div><b>Depicted people are personal data</b>Generated content showing a real person is marked PersonalData (option C).</div>
<div><b>MIT classification shown</b>Domain, subdomain, entity, intent and timing for the 353 labelled incidents, with a note on what they imply.</div>
<div><b>Candidates</b>20 IBM/OWASP risks by TF-IDF, plus the incident's MIT subdomain, or the top 4 MIT subdomains when it has none.</div>
<div><b>Up to 5 risks</b>Raised from 3. The examples name 1, 2 and 4.</div>
<div><b>Not for MIT evaluation</b>Test incidents also see their MIT label in this run.</div>
</div></section>
{''.join(sections)}
<section id="system"><h2>System prompt (same for every incident)</h2><p class="sub">{len(system):,} characters, including the ontology schema.</p>
{block("sys", system)}</section>
</main>
<script>{{for(const b of document.querySelectorAll('.copy'))b.addEventListener('click',async()=>{{const t=document.getElementById(b.dataset.t).textContent;try{{await navigator.clipboard.writeText(t);b.textContent='Copied'}}catch(e){{b.textContent='Select text'}}setTimeout(()=>b.textContent='Copy',1500)}})}}</script>
</body></html>"""
(D / "index.html").write_text(page)
print(len(page))
