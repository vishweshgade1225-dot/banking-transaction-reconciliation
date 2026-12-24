from pathlib import Path
import pandas as pd,json
root=Path(__file__).resolve().parents[1]
d=root/'03_Cleaned_Data'
ex=pd.read_csv(d/'exceptions.csv').fillna('—')
s=pd.read_csv(d/'summary.csv')
m=s[s.outcome=='Matched'].iloc[0]
rate=m.cases/s.loc[s.expected_usd>0,'cases'].sum()
template="""<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>November • Settlement review</title>
<style>
*{box-sizing:border-box}body{margin:auto;max-width:1220px;background:#f2f6f8;color:#142b42;font:15px/1.5 Segoe UI,Arial;padding:4vw}header{background:#102d44;color:white;border-radius:19px;padding:28px 34px}small{letter-spacing:2px;color:#79e1d4;font-weight:700}h1{margin:6px 0;font-size:clamp(25px,4vw,42px)}h2{font-size:20px;margin:0 0 12px}main{display:grid;gap:14px;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));margin:18px 0}section,article{padding:22px;background:white;border:1px solid #dbe4e9;border-radius:16px;margin-bottom:14px}article{margin:0}b{display:block;font-size:26px;color:#076c69}button,input,select{font:inherit;color:inherit;border-radius:7px;padding:8px;background:white;border:1px solid #b7cbd4;cursor:pointer;margin:3px}button:hover,button.on{background:#d3f2eb}button.bar{display:grid;width:100%;grid-template-columns: minmax(140px,1fr) 2fr 55px 100px;align-items:center;text-align:left;border:none}i{background:#14857e;height:14px;border-radius:3px}span,td,th{text-align:right;font-variant-numeric:tabular-nums}table{width:100%;white-space:nowrap;border-collapse:collapse}td,th{padding:9px;border-bottom:1px solid #ddd}td:first-child,th:first-child{text-align:left}th{position:sticky;top:0;background:#eaf1f5}p{color:#486175}#note{color:#9b451c;font-weight:bold}@media(max-width:620px){button.bar{grid-template-columns:1fr 0 40px 95px}section{padding:10px}}body:has(#queue:target){padding:20px}body:has(#queue:target)>:is(header,main,#bars,section:not(#queue)){display:none}</style>
<header><small>HARBORLINE / SIMULATION &nbsp; • &nbsp; NOV 2026</small><h1>Card payment reconciliation</h1>November captures · Postings through Dec 2 UTC · USD</header>
<main>CARDS</main>
<section><h2>Exceptions by absolute difference</h2>Choose a category to filter the queue. Counts and dollars describe separate review cases.<div id=bars></div><p>Unlinked entries may refer to the same payment. Gross differences measure review volume, not losses.</p></section>
<section id="queue"><h2>Operations queue</h2><input id=q placeholder="Reference or entry ID" aria-label="Search"><select id=ch aria-label="Channel"><option value="">All channels</option></select><button id=reset>Reset filters</button><button id=save>Export selection</button><p id=note></p><div style="overflow:auto;max-height:440px"><table><thead><tr><th>Case</th><th>Outcome</th><th>Channel</th><th>Entries</th><th>Expected</th><th>Posted</th><th>Difference</th><th>First ID</th></tr></thead><tbody id=rows></tbody></table></div></section>
<script>
const data=DATASET, money=x=>x.toLocaleString('en-US',{style:'currency',currency:'USD'}), el=id=>document.getElementById(id);
let filter=new URLSearchParams(location.search).get('outcome')||'',selection=[];
for(let c of new Set(data.map(x=>x.channel)))el('ch').add(new Option(c,c));
let groups=[...new Set(data.map(x=>x.outcome))].map(k=>{let a=data.filter(x=>x.outcome===k);return [k,a.length,a.reduce((s,x)=>s+x.priority_usd,0)]}).sort((a,b)=>b[2]-a[2]);
function draw(){
el('bars').replaceChildren();
for(let [k,n,v] of groups){let b=document.createElement('button');b.className='bar'+(filter===k?' on':'');b.innerHTML=k+'<i style="width:'+100*v/groups[0][2]+'%"></i><span>'+n+'</span><span>'+money(v)+'</span>';b.onclick=()=>{filter=filter===k?'':k;draw()};el('bars').append(b)}
selection=data.filter(x=>(!filter||filter===x.outcome)&&(!el('ch').value||el('ch').value===x.channel)&&(x.case_id+' '+x.first_id).includes(el('q').value.trim().toUpperCase()));
el('note').textContent=(filter?filter+' / ':'')+selection.length+' cases  /  '+money(selection.reduce((s,x)=>s+x.priority_usd,0))+' gross  /  '+money(selection.reduce((s,x)=>s+x.delta,0))+' net';
el('rows').innerHTML=selection.map(x=>'<tr>'+[x.case_id,x.outcome,x.channel,x.postings,money(x.expected),money(x.booked),money(x.delta),x.first_id].map(v=>'<td>'+v+'</td>').join('')+'</tr>').join('')}
el('q').oninput=el('ch').onchange=draw;el('reset').onclick=()=>{filter=el('q').value=el('ch').value='';draw()};
el('save').onclick=()=>{let a=document.createElement('a');a.href=URL.createObjectURL(new Blob([[Object.keys(data[0]),...selection.map(Object.values)].map(x=>x.join(',')).join('\\n')]));a.download='review.csv';a.click()};draw()</script></html>"""
cards=[('Capture match rate',f'{rate:.2%}'),('Review cases',len(ex)),('Gross differences',f'${s.gross_usd.sum():,.2f}'),('Ledger above captures',f'${s.net_usd.sum():,.2f}')]
(root/'Dashboard.html').write_text(template.replace('CARDS',''.join(f'<article>{k}<b>{v}</b></article>' for k,v in cards)).replace('DATASET',ex.to_json(orient='records')),encoding='utf8')

