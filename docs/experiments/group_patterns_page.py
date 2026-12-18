"""Build the searchable patterns page (index.html, with a workflow diagram per pattern) from patterns.json.

Run from the repo root, after group_patterns_data.py:
  .venv/bin/python -I docs/experiments/group_patterns_page.py docs/experiments/group_whole_system_rerun_min2
"""
import json, sys, re, html
from datetime import datetime
D = sys.argv[1]
rows = json.load(open(f"{D}/patterns.json"))
try:  # written by group_whole_system_example.py: which profile data, generated when
    PROV = json.load(open(f"{D}/provenance.json"))
except FileNotFoundError:
    PROV = {}
NPROF = PROV.get("profiles", 500)
def short(d):
    multi = "|" in d
    d = (d.replace("SpecialCategoryPersonalData", "SpCat").replace("SensitivePersonalData", "Sens")
          .replace("PersonalData", "Pers").replace("GenerativeModel", "Gen").replace("ToolInvocation", "Tool")
          .replace("PretrainedModel", "Pre").replace("ConfidentialData", "Conf").replace("Retrieval", "Retr").replace("AIAgent", "AIAgt"))
    if not multi: d = re.sub(r"\bp\d+ ", "", d)
    d = d.replace(": uses ", " uses ").replace("; produces ", " → ").replace("; by ", " ⟨by ")
    d = re.sub(r"⟨by ([^|]*?)(?=( \||$))", r"⟨by \1⟩", d)
    return d.replace(" | ", " ▸ ")
NODE = re.compile(r"(p\d+) ([A-Za-z]+)(?:\[([^]]*)\])?")
def parse(desc):
    arch, ctx = (desc.split("  ||  ") + [""])[:2] if "  ||  " in desc else ((desc, "") if "=" not in desc else ("", desc))
    nodes, edges = {}, []
    for seg in filter(None, arch.split(" | ")):
        head, _, rest = seg.partition(": ")
        pid, kind, mk = NODE.match(head).groups()
        nodes[pid] = [kind, mk or "", 1]
        for part in rest.split("; "):
            rel, _, items = part.partition(" ")
            for nid, k, m in NODE.findall(items):
                nodes.setdefault(nid, [k, m or "", 0])
                edges.append([nid, pid, rel])
    c = [kv.split("=", 1) for kv in filter(None, ctx.split("; "))]
    return {"n": nodes, "e": edges}, c
for r in rows:
    r["g"], r["c"] = parse(r["desc"])
    r["pat"] = short(r["desc"]); del r["desc"]
import csv
need = {i for r in rows for i in r["allids"]}
URL = {r["incident_id"]: r["url"] for r in csv.DictReader(open("staging/incidents/incidents.csv", encoding="utf-8-sig"))
       if r["incident_id"] in need and r["url"].startswith("https://")}
data = json.dumps(rows, ensure_ascii=False).replace("</", "<\\/")
urls = json.dumps(URL, ensure_ascii=False).replace("</", "<\\/")
page = """<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>__TITLE__</title>
<meta name="claude:search" content="A searchable table of recurring AI incident workflow patterns, each listed with the risks its incidents share, with a second view listing each risk with the patterns it occurs in. Filter by branch, search patterns or risks, and sort by size or specificity. It reads like an engineering datasheet of grouped results.">
<link href="https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@600&family=Inter:wght@400;600&display=swap" rel="stylesheet">
<style>
:root{color-scheme:light dark;--bg:light-dark(#fff,#0a0d18);--ink:light-dark(#111,#e8ebf5);--zone:light-dark(#eef2ff,#141a2e);--line:light-dark(#d5dbef,#28304a);--cob:#1240e0;--mute:light-dark(#4a5068,#a3aac2);--hi:light-dark(#0a7a3d,#5fd19a)}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.5 Inter,system-ui,sans-serif;overflow-x:clip}
header{background:var(--cob);color:#fff;padding:24px 16px}header div,main{max-width:1240px;margin:0 auto}
h1{font:600 clamp(30px,4.5vw,44px)/1.08 'Space Grotesk',sans-serif;margin:0 0 8px}header p{margin:0;max-width:75ch}
main{padding:16px 16px 60px}
.figs{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px;margin:8px 0 20px}
.figs div{background:var(--zone);padding:12px}.figs b{display:block;font:600 30px 'Space Grotesk',sans-serif}.figs span{font-size:14px;color:var(--mute)}
form{display:flex;flex-wrap:wrap;gap:10px;align-items:end;margin-bottom:12px}
label{display:flex;flex-direction:column;font-size:14px;font-weight:600;gap:4px}
input,select{font:16px Inter,sans-serif;min-height:44px;padding:6px 10px;border:1px solid var(--line);background:var(--bg);color:var(--ink)}
input:focus-visible,select:focus-visible,th button:focus-visible{outline:3px solid var(--cob);outline-offset:1px}
.count{font-size:14px;margin:4px 0 10px}.count b{font-variant-numeric:tabular-nums}
.chk{flex-direction:row;align-items:center;min-height:44px}.chk input{min-height:auto;width:20px;height:20px}
.note{font-size:14px;color:var(--mute);margin:0 0 12px}
[hidden]{display:none!important}
.tabs{display:flex;gap:4px;margin:0 0 12px;border-bottom:2px solid var(--line)}.tabs button{font:600 16px Inter,sans-serif;min-height:44px;padding:8px 16px;border:0;background:none;color:var(--mute);cursor:pointer;margin-bottom:-2px;border-bottom:3px solid transparent}.tabs button[aria-selected=true]{color:var(--ink);border-bottom-color:var(--cob)}.tabs button:focus-visible{outline:3px solid var(--cob)}
.pi{border-top:1px solid var(--line);padding:8px 0}.pi:first-child{border-top:0}
.scroll{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:14px}
th,td{text-align:left;vertical-align:top;padding:6px 8px;border-bottom:1px solid var(--line)}
th{background:var(--zone);position:sticky;top:0}th button{all:unset;cursor:pointer;font-weight:600}
td.n{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
tr.first td{border-top:2px solid var(--line)}td.pat{font-size:13px}
.spec{color:var(--hi);font-weight:600}.tier{font-size:9px;color:var(--mute);margin-inline-start:1px}.inc{font-size:12px;color:var(--mute)}.inc a{color:var(--cob);display:inline-block;padding:3px 2px}.cf{font-size:11px;font-weight:600;padding:0 4px;margin-left:1px}.cf.high{color:#fff;background:#0a7a3d}.cf.medium{color:#111;background:#f2c14e}.cf.low{color:#fff;background:#c1121f}
details summary{cursor:pointer;color:var(--cob)}
svg.wf{display:block;max-width:100%;height:auto;margin:6px 0 2px}
svg.wf text{font:600 11px Inter,sans-serif;fill:var(--ink)}svg.wf .pr text{fill:#fff}
svg.wf .pr rect{fill:var(--cob)}svg.wf .da rect,svg.wf .mo polygon{fill:var(--zone);stroke:var(--mute)}
svg.wf .ag rect{fill:none;stroke:var(--mute);stroke-dasharray:4 3}
svg.wf .pers rect{stroke:#c1121f;stroke-width:2}svg.wf .gen polygon{stroke:#c1121f;stroke-width:2}
svg.wf line{stroke:var(--mute);stroke-width:1.4}svg.wf line.by{stroke-dasharray:3 3}
.chips{display:flex;flex-wrap:wrap;gap:4px;margin:6px 0}.chips span{font-size:12px;background:var(--zone);border:1px solid var(--line);padding:2px 6px}.chips i{font-style:normal;color:var(--mute)}
.legend{display:flex;flex-wrap:wrap;gap:14px;align-items:center;font-size:13px;color:var(--mute);margin:0 0 12px}
@media(max-width:600px){table{font-size:13px}.stack thead{display:none}.stack tr{display:grid;padding-block:10px}.stack td{display:flow-root;border:0;padding:3px 0;padding-inline-start:8em;text-align:start}.stack td::before{content:attr(data-l);float:inline-start;width:7.5em;margin-inline-start:-8em;white-space:normal;font-weight:600}.stack td:empty{display:none}}
</style><script>new MutationObserver(()=>{for(const c of document.querySelectorAll('.stack td:not([data-l])')){let i=0,p=c;while(p=p.previousElementSibling)i+=p.colSpan;c.dataset.l=c.closest('table').rows[0].cells[i]?.textContent||''}}).observe(document,{childList:true,subtree:true})</script></head><body>
<header><div><h1>__H1__</h1>
<p>__INTRO__</p>
<p class="inc">__PROV__<br>Page generated __GEN__</p></div></header>
<main>
<div class="figs" id="figs"></div>
<div class="tabs" role="tablist"><button type="button" role="tab" id="vp" aria-selected="true">By pattern</button><button type="button" role="tab" id="vr" aria-selected="false">By risk</button></div>
<form id="f" onsubmit="return false">
<label>Branch<select id="br"><option value="AR">Architecture</option><option value="AP">Application</option><option value="CO">Combination</option><option value="">All</option></select></label>
<label>Search pattern or risk<input id="q" type="search" placeholder="e.g. Tool, nonconsensual, 7.3"></label>
<label id="psl">Sort<select id="so"><option value="mem">Pattern size</option><option value="lift">Specificity (lift)</option><option value="n">Group size</option><option value="exn">Explicit incidents</option></select></label>
<label id="rsl" hidden>Sort risks<select id="rso"><option value="inc">Incidents naming it</option><option value="lift">Best lift</option><option value="np">Patterns</option></select></label>
<label>Minimum incidents<select id="mn"><option>1</option><option>2</option><option>3</option><option selected>5</option><option>10</option><option>25</option></select></label>
<label class="chk"><input id="sp" type="checkbox" checked> Only specific risks (lift ≥ 3, at least 3 incidents)</label>
</form>
<p class="count" id="ct" aria-live="polite"></p>
<p class="note">__LIFT__ a lift of 3 or more is shown in green. Confidence is what each profile gave the risk: H high, M medium, L low. Labels: Pers = PersonalData, __PDX__ Gen = GenerativeModel, Tool = ToolInvocation, Retr = Retrieval, Conf = ConfidentialData; ▸ separates steps, pN ids show how steps connect.</p>
<div class="legend" id="lg"></div>\n<div id="pv"><div class="scroll"><table class="stack"><thead><tr><th>Pattern</th><th><button data-s="mem">__MEMH__</button></th><th>Risk</th><th><button data-s="exn">Explicit</button></th><th><button data-s="con">Contained</button></th><th><button data-s="lift">Lift</button></th></tr></thead><tbody id="tb"></tbody></table></div></div>
<div id="rv" hidden><div class="scroll"><table class="stack"><thead><tr><th>Risk and its patterns</th><th>Incidents naming it</th><th>Patterns</th><th>Best lift</th></tr></thead><tbody id="rb"></tbody></table></div></div>
</main>
<script>{
const R=__DATA__,U=__URLS__,ROWS_TIER=R.some(r=>r.tr&&Object.keys(r.tr).length);
const CL={high:'H',medium:'M',low:'L'};
const cfs=r=>{const c={high:0,medium:0,low:0};for(const i of r.exids)if(r.cf[i] in c)c[r.cf[i]]++;return Object.entries(c).filter(x=>x[1]).map(([k,v])=>`<span class="cf ${k}">${v} ${k}</span>`).join(' ')};
const tag=r=>i=>link(i)+(r.cf[i]?`<span class="cf ${r.cf[i]}" title="${r.cf[i]} confidence">${CL[r.cf[i]]}</span>`:'')+(r.tr&&r.tr[i]?`<sup class="tier" title="tier ${r.tr[i]}: the three runs disagreed${r.tr[i]==='B'?' on agents or markers':''}; a Sonnet judge chose the answer">${r.tr[i]}</sup>`:'');
const link=i=>U[i]?`<a href="${esc(U[i])}" target="_blank" rel="noopener">${esc(i)}</a>`:esc(i);
const $=i=>document.getElementById(i);
const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const AB={ContentGeneration:'generation',Prediction:'prediction',Planning:'planning',Ranking:'ranking',Guardrail:'guardrail',SpecialCategoryPersonalData:'special cat.',SensitivePersonalData:'sensitive',PersonalData:'personal',GenerativeModel:'generative',ToolInvocation:'tool call',ConfidentialData:'confidential',Retrieval:'retrieval',PretrainedModel:'pretrained'};
const W=108,H=34,CW=136,RH=48,PAD=8;
function wf(g){
 const N=g.n,ids=Object.keys(N);if(!ids.length)return'';
 const P=ids.filter(i=>N[i][2]),out={},ins={},col={};
 for(const[a,p,rel]of g.e){if(rel==='produces')out[a]=p;else(ins[p]=ins[p]||[]).push([a,rel])}
 const kind=i=>N[i][0];
 const main=i=>!N[i][2]&&kind(i)!=='Agent'&&!(kind(i)==='Model'&&!out[i]);
 for(let k=0;k<20;k++)for(const p of P){let c=1;for(const[a,rel]of ins[p]||[])if(rel==='uses'&&main(a))c=Math.max(c,(out[a]?col[out[a]]+1:0)+1);col[p]=c}
 for(const i of ids)if(!N[i][2]){if(out[i])col[i]=col[out[i]]+1;else if(main(i)){const u=g.e.find(e=>e[0]===i);col[i]=u?col[u[1]]-1:0}}
 for(const i of ids)if(col[i]===undefined){const u=g.e.find(e=>e[0]===i);col[i]=u?col[u[1]]:0}
 const band=i=>main(i)||N[i][2]?1:kind(i)==='Agent'?2:0,cnt={};
 for(const i of ids){const k=col[i]+'|'+band(i);(cnt[k]=cnt[k]||[]).push(i)}
 let top=0,mid=0,bot=0;for(const k in cnt){const n=cnt[k].length,b=+k.split('|')[1];if(b===0)top=Math.max(top,n);else if(b===1)mid=Math.max(mid,n);else bot=Math.max(bot,n)}
 const cy=PAD+top*RH+mid*RH/2,pos={};
 for(const k in cnt){const[c,b]=k.split('|').map(Number),L=cnt[k];L.forEach((i,j)=>{const x=PAD+c*CW+W/2;
  pos[i]=[x,b===1?cy+(j-(L.length-1)/2)*RH:b===0?cy-mid*RH/2-RH/2-j*RH:cy+mid*RH/2+RH/2+j*RH]})}
 const minc=Math.min(...ids.map(i=>col[i]));for(const i of ids)pos[i][0]-=minc*CW;
 const cols=Math.max(...ids.map(i=>col[i]))-minc+1,w=PAD*2+(cols-1)*CW+W,h=PAD*2+(top+mid+bot)*RH;
 const edge=(a,b,rel)=>{const[x1,y1]=pos[a],[x2,y2]=pos[b];let p,q;
  if(Math.abs(x1-x2)<1){p=[x1,y1+(y2>y1?H/2:-H/2)];q=[x2,y2+(y2>y1?-H/2:H/2)]}else{const d=x2>x1?1:-1;p=[x1+d*W/2,y1];q=[x2-d*W/2,y2]}
  return`<line class="${rel==='by'?'by':''}" x1="${p[0]}" y1="${p[1]}" x2="${q[0]}" y2="${q[1]}" ${rel==='by'?'':'marker-end="url(#ah)"'}/>`};
 let s='';for(const[a,p,rel]of g.e)s+=rel==='produces'?edge(p,a,rel):edge(a,p,rel);
 for(const i of ids){const[k,m,isP]=N[i],[x,y]=pos[i],t=esc(k)+(m?' · '+esc(m.split(',').map(z=>AB[z]||z).join(', ')):'');
  const c=isP?'pr':k==='Agent'?'ag':k==='Model'?'mo':'da',x0=x-W/2,y0=y-H/2;
  const shape=c==='mo'?`<polygon points="${x0+10},${y0} ${x0+W-10},${y0} ${x0+W},${y} ${x0+W-10},${y0+H} ${x0+10},${y0+H} ${x0},${y}"/>`:`<rect x="${x0}" y="${y0}" width="${W}" height="${H}" rx="${c==='pr'||c==='ag'?H/2:2}"/>`;
  s+=`<g class="${c} ${/Personal/.test(m)?'pers':''} ${/Generative/.test(m)?'gen':''}">${shape}<text x="${x}" y="${y+4}" text-anchor="middle">${t.length>19?`<tspan font-size="10">${t}</tspan>`:t}</text></g>`}
 return`<svg class="wf" viewBox="0 0 ${w} ${h}" width="${w}" height="${h}" role="img" aria-label="workflow diagram"><defs><marker id="ah" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L8 4L0 8z" fill="currentColor" style="fill:var(--mute)"/></marker></defs>${s}</svg>`}
const chips=c=>c.length?`<div class="chips">${c.map(([d,v])=>`<span><i>${esc(d)}</i> ${esc(v)}</span>`).join('')}</div>`:'';
$('lg').innerHTML=wf({n:{a:['Data','',0],b:['Model','GenerativeModel',0],p:['Infer','',1],o:['Data','PersonalData',0],h:['Agent','',0]},e:[['a','p','uses'],['b','p','uses'],['o','p','produces'],['h','p','by']]})+'<span>Blue: process. Box: data. Hexagon: model. Dashed: agent (a person or organisation; “· AIAgt” marks an AI agent). Red outline: personal data or generative model.'+(ROWS_TIER?' A small B or C after an incident: the three profile runs disagreed on it (B: only on agents or markers), and a Sonnet judge chose its profile.':'')+'</span>';
const spec=r=>r.lift>=3&&r.n>=3;
const figs=()=>{const a=R.filter(r=>r.b==='AR');const risks=new Set(R.map(r=>r.risk));const sr=new Set(R.filter(spec).map(r=>r.risk));
$('figs').innerHTML=[[R.length,'groups, all branches'],[new Set(a.map(r=>r.sys)).size,'architecture patterns with a group'],[risks.size,'of 133 risks in a group'],[sr.size,'risks with a specific group']].map(([v,l])=>`<div><b>${v}</b><span>${l}</span></div>`).join('')};
function draw(){
 const br=$('br').value,q=$('q').value.toLowerCase().trim(),so=$('so').value,mn=+$('mn').value,sp=$('sp').checked;
 let rs=R.filter(r=>(!br||r.b===br)&&r.n>=mn&&(!sp||spec(r))&&(!q||(r.pat+' '+r.risk+' '+r.name+' '+r.sys).toLowerCase().includes(q)));
 const by=new Map();for(const r of rs){if(!by.has(r.sys+r.b))by.set(r.sys+r.b,[]);by.get(r.sys+r.b).push(r)}
 const all=R.filter(r=>!br||r.b===br),np=new Set(all.map(r=>r.b+r.sys)).size,fmt=x=>x.toLocaleString('en');
 $('ct').innerHTML=`Showing <b>${fmt(by.size)}</b> / ${fmt(np)} patterns and <b>${fmt(rs.length)}</b> / ${fmt(all.length)} groups (pattern and risk) in ${br?$('br').selectedOptions[0].text.toLowerCase():'all branches'}`+(rs.length<all.length?`; ${fmt(np-by.size)} patterns and ${fmt(all.length-rs.length)} groups filtered out`:'');
 if(view==='r'){drawRisks(rs,all,br,fmt);return}
 let gs=[...by.values()];gs.forEach(g=>g.sort((a,b)=>b[so]-a[so]||b.n-a.n));
 gs.sort((a,b)=>so==='mem'?b[0].mem-a[0].mem:b[0][so]-a[0][so]);
 $('tb').innerHTML=gs.map(g=>g.map((r,i)=>`<tr class="${i?'':'first'}">`+(i?'<td></td><td></td>':`<td class="pat"><b>${esc(r.sys)}</b>${wf(r.g)}${chips(r.c)}<details><summary>As text</summary>${esc(r.pat)}</details></td><td class="n">${r.ex?`${r.defn}<br><span class="inc">of ${r.mem}</span>`:r.mem}</td>`)+
  `<td><b>${r.url?`<a href="${esc(r.url)}" target="_blank" rel="noopener"${r.unote?' title="The catalogue has no page for this risk; the link opens the catalogue."':''}>${esc(r.name)}</a>`:esc(r.name)}</b><br><span class="inc">${esc(r.risk)} · ${esc(r.cat)}</span><br><span class="inc">Explicit confidence: ${cfs(r)}</span><details><summary>${r.exn+r.con} incidents</summary><span class="inc"><b>Explicit:</b> ${r.exids.map(tag(r)).join(' ')}${r.con?`<br><b>Contained:</b> ${r.allids.filter(i=>!r.exids.includes(i)).map(tag(r)).join(' ')}`:''}</span></details></td><td class="n"><b>${r.exn}</b></td><td class="n">${r.con}</td><td class="n ${spec(r)?'spec':''}">${r.lift.toFixed(1)}</td></tr>`).join('')).join('')||'<tr><td colspan="6">No groups match.</td></tr>';
}
const BN={AR:'Architecture',AP:'Application',CO:'Combination'};
const rlink=r=>`<b>${r.url?`<a href="${esc(r.url)}" target="_blank" rel="noopener"${r.unote?' title="The catalogue has no page for this risk; the link opens the catalogue."':''}>${esc(r.name)}</a>`:esc(r.name)}</b><br><span class="inc">${esc(r.risk)} · ${esc(r.cat)}</span>`;
const RINC={};for(const r of R){const s=RINC[r.risk]||(RINC[r.risk]=new Set());for(const i of r.exids)s.add(i)}
let view='p',RG=new Map();
function drawRisks(rs,all,br,fmt){
 RG=new Map();for(const r of rs){if(!RG.has(r.risk))RG.set(r.risk,[]);RG.get(r.risk).push(r)}
 const nall=new Set(all.map(r=>r.risk)).size,so=$('rso').value;
 const L=[...RG.entries()].map(([k,g])=>{g.sort((a,b)=>b.lift-a.lift||b.n-a.n);return{k,g,inc:RINC[k].size,lift:g[0].lift,np:g.length}});
 L.sort((a,b)=>b[so]-a[so]||b.inc-a.inc);
 $('ct').innerHTML=`Showing <b>${fmt(L.length)}</b> / ${fmt(nall)} risks and <b>${fmt(rs.length)}</b> / ${fmt(all.length)} groups (pattern and risk) in ${br?$('br').selectedOptions[0].text.toLowerCase():'all branches'}`+(rs.length<all.length?`; ${fmt(nall-L.length)} risks and ${fmt(all.length-rs.length)} groups filtered out`:'');
 $('rb').innerHTML=L.map(x=>`<tr class="first"><td>${rlink(x.g[0])}<details data-k="${esc(x.k)}"><summary>${x.np} pattern${x.np>1?'s':''}, most specific first</summary><div></div></details></td><td class="n"><b>${x.inc}</b></td><td class="n">${x.np}</td><td class="n ${spec(x.g[0])?'spec':''}">${x.lift.toFixed(1)}</td></tr>`).join('')||'<tr><td colspan="4">No risks match.</td></tr>'}
const CAP=40;
function patList(g,all){return g.slice(0,all?g.length:CAP).map(r=>`<div class="pi"><b>${esc(r.sys)}</b> <span class="inc">${BN[r.b]} · ${r.n} incident${r.n>1?'s':''} (${r.exn} explicit, ${r.con} contained) · lift <span class="${spec(r)?'spec':''}">${r.lift.toFixed(1)}</span> · ${cfs(r)}</span>${wf(r.g)}${chips(r.c)}<details><summary>Incidents</summary><span class="inc"><b>Explicit:</b> ${r.exids.map(tag(r)).join(' ')}${r.con?`<br><b>Contained:</b> ${r.allids.filter(i=>!r.exids.includes(i)).map(tag(r)).join(' ')}`:''}</span></details></div>`).join('')+(!all&&g.length>CAP?`<button type="button" class="more">Show all ${g.length} patterns</button>`:'')}
$('rb').addEventListener('toggle',e=>{const d=e.target;if(d.dataset?.k===undefined||!d.open||d.dataset.done)return;d.dataset.done=1;d.lastElementChild.innerHTML=patList(RG.get(d.dataset.k)||[],false)},true);
$('rb').addEventListener('click',e=>{if(!e.target.classList.contains('more'))return;const d=e.target.closest('details');d.lastElementChild.innerHTML=patList(RG.get(d.dataset.k)||[],true)});
function setView(v){view=v;$('vp').setAttribute('aria-selected',v==='p');$('vr').setAttribute('aria-selected',v==='r');$('pv').hidden=v!=='p';$('rv').hidden=v!=='r';$('psl').hidden=v!=='p';$('rsl').hidden=v!=='r';draw()}
$('vp').addEventListener('click',()=>{location.hash='patterns'});$('vr').addEventListener('click',()=>{location.hash='risks'});
addEventListener('hashchange',()=>setView(location.hash==='#risks'?'r':'p'));
for(const b of document.querySelectorAll('th button'))b.addEventListener('click',()=>{$('so').value=b.dataset.s;draw()});
$('f').addEventListener('input',draw);figs();setView(location.hash==='#risks'?'r':'p');
}</script>
<script type="module">const h=self.claude?.hot,$=i=>document.getElementById(i),v=e=>/checkbox|radio/.test(e.type)?e.checked:e.value,was={},t={},L=new Promise(r=>addEventListener('DOMContentLoaded',r)).then(()=>document.querySelectorAll('input,textarea,select').forEach(e=>{if(/^[cr]|-o/.test(e.type)||!/[^a-z](file|select-m.*|pass(wd|words?|code|phrase|port)?|pwd|[a-z]*(secret|token)|(api|private)[\\W_]*keys?|cc(n.*)?|(credit|debit)?card(n.*)?|cv[vc]|security[\\W_]*(code|num.*)|ssn|iban|pin(code)?|t?otp|(account|routing)[\\W_]*n(um(ber)?|o)|one-time)[^a-z]/i.test(['',e.type,e.id,e.name,e.autocomplete,e.ariaLabel,e.placeholder,e.labels?.[0]?.textContent,''].join().replace(/[A-Z]+/g,c=>' '+c)))was[e.id]=v(e)}));let n=0;for(const x of['keydown','pointerdown'])addEventListener(x,e=>e.isTrusted&&(n=0),true);addEventListener('input',e=>{t[e.target.id]=1;h?.snapshot(()=>({_:Object.keys(t).filter(i=>i in was&&$(i)).map(i=>[i,was[i],v($(i))]),n:n+1}))},true);h?.ready(async d=>{await L;if((n=d.n|0)<9)d._?.forEach(([i,a,b])=>{const e=$(i),c=e&&v(e);if(e&&was[i]===a&&c!==b)if(b===!!b)e.click();else if(e.value=b,e.value!==b)e.value=c;else for(const x of['input','change'])e.dispatchEvent(new Event(x,{bubbles:true}))})})</script>
</body></html>"""
EX = any(r.get("ex") for r in rows)
MIN = min(r["n"] for r in rows)
TXT = {"__H1__": "Each workflow pattern keeps only the risks its own incidents name" if EX else
                 "Each workflow pattern with its risks, split into explicit and contained incidents",
       "__INTRO__": (f"Whole-system grouping of {NPROF} incident profiles, minimum {MIN} incidents per group. "
                     "Each pattern is a lifted workflow. Its defining incidents are the profiles whose whole workflow is the pattern; "
                     "a group is the pattern plus one risk that at least that many defining incidents name. Bigger workflows that "
                     "contain the pattern are shown as support only.") if EX else
                    (f"Whole-system grouping of {NPROF} incident profiles, patterns with at least {MIN} member{'s' if MIN > 1 else ''}. Each pattern "
                     "is a lifted workflow; its members are all profiles that contain it whole. Each pattern lists every risk that "
                     "an explicit incident names, even a single one. Explicit: incidents whose "
                     "whole workflow is the pattern. Contained: bigger workflows that contain it."),
       "__LIFT__": ("Share: the part of the defining incidents that name the risk. Lift: that share against the risk's rate across "
                    f"all {NPROF} profiles;") if EX else
                   (f"Lift: how much more often the risk appears among the pattern's members than across all {NPROF} profiles. "
                    "Generic patterns (hundreds of members) score near 1;"),
       "__MEMH__": "Defining" if EX else "Members",
       "__PROV__": (f"Profile data: {PROV['profiles']} profiles from {PROV['profiles_file']}, answers generated "
                    f"{PROV['answers_generated_from']} to {PROV['answers_generated_to']} by "
                    f"{', '.join(PROV['models'])} (prompt {', '.join(PROV['prompt_sha256'])}). "
                    + (f"Integrated from {PROV['integration']['runs']} runs: tiers "
                       + ", ".join(f"{k} {v}" for k, v in sorted(PROV['integration']['tiers'].items()))
                       + "; answer chosen by rule (tier A) or by a Sonnet 5.5 judge (tiers B and C: "
                       + f"{PROV['integration']['decided_by'].get('sonnet', 0)}); risks by majority vote. "
                       if PROV.get('integration') else "")
                    + (f"Re-typed to the {PROV['ontology']['name']} ontology (upstream commit {PROV['ontology']['commit'][:7]}) "
                       f"by {', '.join(PROV['retype']['model'])}, effort {PROV['retype']['effort']}; workflows and risks unchanged. "
                       if PROV.get('ontology') and PROV.get('retype') else "")
                    + f"Grouping built {PROV['grouping_built']}.") if PROV else "Profile data: not recorded.",
       "__PDX__": ("Sens = SensitivePersonalData, SpCat = SpecialCategoryPersonalData (each element shows only the most "
                   "specific; a pattern with Pers also matches Sens and SpCat), " if any("SpCat" in r["pat"] or "Sens" in r["pat"] for r in rows) else ""),
       "__TITLE__": "Whole-system patterns and risks" + (f" ({PROV['ontology']['name']})" if PROV.get("ontology") else ""),
       "__GEN__": datetime.now().astimezone().strftime("%Y-%m-%d %H:%M %Z (UTC%z)")}
for k, v in TXT.items():
    page = page.replace(k, html.escape(v, quote=False))
open(f"{D}/index.html", "w").write(page.replace("__DATA__", data).replace("__URLS__", urls))
