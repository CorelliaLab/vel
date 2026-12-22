import json
from html import escape

STYLE="""
*{box-sizing:border-box}body{margin:0;background:#eef2f5;color:#152c39;font:16px/1.5 system-ui,sans-serif}
main{max-width:880px;padding:24px 16px;margin:auto}header,summary,.row{display:flex;align-items:center;justify-content:space-between;gap:12px}
header{color:#14665d;letter-spacing:1px;font:bold 13px monospace;border-bottom:1px solid #bdccd1;padding-bottom:18px}
h1{font-size:34px;margin:18px 0 0}h2{font-size:19px;margin:24px 0 8px}
section{background:white;border:1px solid #ced9e0;border-radius:12px;overflow:hidden}
summary,.row{padding:13px 16px;cursor:pointer}summary:before{content:'+';color:#527181}details[open]>summary:before{content:'–'}
summary span{flex:1}details+details,.row+.row{border-top:1px solid #e3ebef}
b{padding:4px 8px;font:600 12px monospace;border-radius:5px;background:#ffe6af;color:#774900}
.PASS{background:#cdf5e5;color:#075642}.FAIL{background:#ffdcd6;color:#972c1c}
pre{padding:16px;margin:0;background:#142b38;color:#e4fbf8;overflow-wrap:anywhere;white-space:pre-wrap;font:13px/1.5 monospace}
p,li{color:#435f6c}footer{margin-top:20px;font-size:14px}a{color:#075e60}article+article{border-top:2px solid #91abae;margin-top:40px}
@media(max-width:530px){main{padding:12px}summary{font-size:14px;padding:12px 9px;gap:6px}b{font-size:11px}}
"""
def badge(s):
    return f'<b class="{s}">{s}</b>'


def detail(title,obj,state=None):
    flag=badge(state) if state else ''
    data=escape(json.dumps(obj,indent=2,sort_keys=True,ensure_ascii=False))
    return f'<details><summary><span>{escape(title)}</span>{flag}</summary><pre>{data}</pre></details>'


def page(reports):
    html=['<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>VEL • Bench results</title><style>'+STYLE+'</style><main><header>CORELLIALAB / VEL <span>OFFLINE • 0.1</span></header>']
    for r in reports:
        name=escape(r['name']+(' / '+r['fault'] if r['fault'] else ''))
        html.append('<article><h1>'+name+'</h1><p>'+badge(r['status'])+' &nbsp; Configured tests only. Expand a row for evidence.</p>')
        if any(x['name']=='Copper' and x['status']!='PASS' for x in r['checks']):
            html.append('<p><strong>Copper continuity is unresolved.</strong> Simulated results assume the named connections exist.</p>')
        for layer,title in enumerate(['Design basics','Connectivity','Functional behavior'],1):
            html.append(f'<h2>0{layer} &nbsp; {title}</h2><section>')
            for x in r['checks']:
                if x['layer']==layer:
                    html.append(detail(x['name'],x['evidence'],x['status']))
            html.append('</section>')
        if 'campaign' in r:
            html.append('<h2>Injected faults detected</h2><section>')
            for label,key in [('Single read','single'),('Two consecutive reads','double')]:
                x=r['campaign'][key]
                html.append(detail(f"{label} • {x['detected']} / {x['total']}",x))
            html.append('</section><p>Modeled faults only. Missed cases remain visible in each row.</p>')
        html.append('<h2>Outside this test plan</h2><ul>'+''.join('<li>'+escape(x)+'</li>' for x in r['limits'])+'</ul><section>'+detail('Input hashes • SHA-256',r['inputs'])+'</section></article>')
    return ''.join(html)+'<footer>Simulation only. These reports do not establish manufacturing readiness. Virtual scans use synthetic cells.</footer></main></html>'
