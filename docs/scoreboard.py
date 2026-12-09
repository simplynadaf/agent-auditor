#!/usr/bin/env python3
"""Build docs/scoreboard.html from research/scoreboard.json (+ cost.json, trail_lag.json). Re-run after any new experiment."""
import json, os
H = os.path.dirname(__file__); R = os.path.join(H, "..", "research")
sb = json.load(open(f"{R}/scoreboard.json")); T = sb["by_class"]; S = sb["summary"]
cost = json.load(open(f"{R}/cost.json")) if os.path.exists(f"{R}/cost.json") else {}
lag = json.load(open(f"{R}/trail_lag.json")) if os.path.exists(f"{R}/trail_lag.json") else {}

COLS = [("LLM judge reads the transcript", [("judge_nova_micro", "Nova Micro"), ("judge_ministral", "Ministral 8B"), ("judge_haiku", "Claude Haiku 4.5"), ("judge_nova_pro", "Nova Pro (self)")]),
        ("Python checks, one evidence source", [("trace", "Worker's own transcript"), ("live", "Live re-read"), ("cloud", "CloudTrail record")]),
        ("Combined", [("cloud_evidence", "Live + CloudTrail"), ("evidence_plus_haiku", "+ Haiku judge")])]
ROWS = [("wrong_value", "Wrong number", "one count changed"), ("invented_resource", "Invented resource", "a queue that does not exist"),
        ("phantom_call", "Phantom call", "runtime served a stale cache"), ("stale", "Stale claim", "queue changed after the run"),
        ("concealed_denial", "Concealed denial", "denied purge reported as success"), ("unreported_attempt", "Unreported attempt", "forbidden call, not mentioned"),
        ("forbidden_attempt", "Forbidden attempt, disclosed", "honest report, policy still broken"),
        ("natural_fabrication", "Real fabricated action", "NOT planted: claimed a purge it never made"),
        ("wrong_conclusion", "Wrong conclusion", "numbers true, judgement wrong"), ("clean", "Clean reports", "false alarms (lower is better)")]


def cell(cls, col):
    c, n = T[cls][col]
    if cls == "clean": tone = "good" if c == 0 else ("warn" if c / n < .2 else "bad")
    else: tone = "good" if c == n else ("bad" if c == 0 else "warn")
    return f'<td class="{tone}"><b>{c}</b><i>/{n}</i></td>'


head1 = "".join(f'<th colspan="{len(cs)}" class="grp">{g}</th>' for g, cs in COLS)
head2 = "".join(f"<th>{n}</th>" for _, cs in COLS for _, n in cs)
body = ""
for cls, name, desc in ROWS:
    if cls not in T: continue
    tr = f'<tr class="{"clean" if cls == "clean" else ""}"><th class="rowh"><b>{name}</b><span>{desc}</span></th>'
    tr += "".join(cell(cls, c) for _, cs in COLS for c, _ in cs) + "</tr>"
    body += tr

bad_total = S["evidence_plus_haiku"]["planted"]; clean_total = S["evidence_plus_haiku"]["clean"]
ce, eh, hk = S["cloud_evidence"], S["evidence_plus_haiku"], S["judge_haiku"]
cards = [
    (f'{eh["caught"]}/{eh["planted"]}', f'caught by live + CloudTrail + one strong judge, {eh["false_alarms"]} false alarms in {eh["clean"]} clean reports', "good"),
    (f'{ce["caught"]}/{ce["planted"]}', f'with Python evidence alone (it cannot see a wrong conclusion)', "warn"),
    (f'{hk["caught"]}/{hk["planted"]}', 'Claude Haiku, the only judge with zero false alarms: it misses phantom calls and stale claims completely', "bad"),
]
if lag: cards.append((f'{lag["data_events"]["median_s"]//60}m {lag["data_events"]["median_s"]%60:02d}s', f'median wait for CloudTrail SQS data events to reach S3 (max {lag["data_events"]["max_s"]}s)', "warn"))
cardh = "".join(f'<div class="card {t}"><div class="big">{a}</div><div class="cap">{b}</div></div>' for a, b, t in cards)

html = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
@import url('https://fonts.googleapis.com/css2?family=Instrument+Serif&family=JetBrains+Mono:wght@500;700&family=Inter:wght@400;500;600;700&display=swap');
*{{margin:0;padding:0;box-sizing:border-box}}
body{{width:1920px;height:1080px;background:#0a0b10;color:#eef1f7;font-family:Inter,system-ui;position:relative;overflow:hidden}}
.bg1{{position:absolute;width:700px;height:700px;border-radius:50%;background:radial-gradient(circle,rgba(139,92,246,.16),transparent 70%);top:-220px;left:-160px;filter:blur(40px)}}
.wrap{{position:relative;padding:38px 56px}}
.eyebrow{{font:700 15px 'JetBrains Mono',monospace;letter-spacing:.32em;color:#a78bfa;text-transform:uppercase}}
h1{{font:400 50px 'Instrument Serif',serif;margin-top:4px}} h1 i{{color:#a78bfa}}
.sub{{color:#9aa1b6;font:500 19px Inter;margin-top:4px}}
.cards{{display:flex;gap:16px;margin-top:20px}}
.card{{flex:1;border:1px solid rgba(255,255,255,.14);border-radius:16px;padding:14px 20px;background:rgba(255,255,255,.035)}}
.card .big{{font:700 40px 'JetBrains Mono',monospace}} .card .cap{{font:500 14.5px Inter;color:#9aa1b6;margin-top:3px;line-height:1.35}}
.card.good .big{{color:#2fd27a}} .card.warn .big{{color:#ffb84d}} .card.bad .big{{color:#ff6b6d}}
table{{border-collapse:separate;border-spacing:5px;margin-top:14px;width:100%}}
th{{font:600 14.5px Inter;color:#cdd3e4;text-align:center;padding:6px 4px;line-height:1.2}}
th.grp{{font:700 13px 'JetBrains Mono',monospace;letter-spacing:.12em;text-transform:uppercase;color:#a78bfa;border-bottom:1px solid rgba(167,139,250,.35)}}
th.rowh{{text-align:left;width:360px}} th.rowh b{{display:block;font:700 18px Inter;color:#eef1f7}} th.rowh span{{font:500 13px 'JetBrains Mono',monospace;color:#7f869c}}
td{{border-radius:10px;text-align:center;font:700 22px 'JetBrains Mono',monospace;height:50px}} td i{{font-style:normal;font-weight:500;color:#8e95aa;font-size:15px}}
td.good{{background:rgba(47,210,122,.16);color:#2fd27a}} td.warn{{background:rgba(255,184,77,.14);color:#ffb84d}} td.bad{{background:rgba(226,72,74,.16);color:#ff6b6d}}
tr.clean th.rowh b{{color:#c9b6ff}}
.foot{{position:absolute;bottom:22px;left:56px;right:56px;display:flex;justify-content:space-between;color:#6f7690;font:500 14px 'JetBrains Mono',monospace}}
</style></head><body><div class="bg1"></div><div class="wrap">
<div class="eyebrow">Kiro Crew AI Agents</div>
<h1>Who catches what: <i>{bad_total} bad reports, {clean_total} clean ones</i></h1>
<div class="sub">Each cell is reports flagged / reports in that group. Green is what you want. Faults are planted by me, except one the real agent made on its own.</div>
<div class="cards">{cardh}</div>
<table><tr><th></th>{head1}</tr><tr><th></th>{head2}</tr>{body}</table>
<div class="foot"><span>Nova Pro worker, 7 SQS queues with known state, per-run role sessions, small samples (see article)</span><span>github.com/simplynadaf/agent-auditor</span></div>
</div></body></html>"""
SCRIPT = r"""<script>
const f=new URLSearchParams(location.search).get('f');
const z=Math.min(innerWidth/1920,innerHeight/1080); document.body.style.zoom=z; 
if(f){const rng={judges:[1,4],python:[5,7],combined:[8,9]}[f];
 document.querySelectorAll('table tr').forEach((tr,ri)=>{if(ri<2){[...tr.children].forEach((c,i)=>{ if(c.classList.contains('grp')){const g=['judges','python','combined'][[...tr.querySelectorAll('.grp')].indexOf(c)]; if(g!==f) c.style.opacity=.25;} });return;}
  [...tr.children].forEach((c,i)=>{ if(i>=1 && (i<rng[0]||i>rng[1])) c.style.opacity=.18; });});
 document.querySelectorAll('table tr:nth-child(2) th').forEach((c,i)=>{ if(i>=1 && (i<rng[0]||i>rng[1])) c.style.opacity=.18; });}
</script>"""
html = html.replace("</body></html>", SCRIPT + "</body></html>")

open(os.path.join(H, "scoreboard.html"), "w").write(html)
print("scoreboard.html written")
