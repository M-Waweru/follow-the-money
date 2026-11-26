import json
from datetime import date

data = [e for e in json.load(open("ftm_data.json")) if e.get("ok")]
A = json.load(open("ftm_analysis.json"))

TYPES = ["Institution", "Index/ETF Manager", "Asset Manager", "Investment Manager",
         "Bank", "Hedge Fund / Partnership", "Sovereign Wealth Fund", "Insurance",
         "Pension Fund", "Holding Company"]
TI = {t: i for i, t in enumerate(TYPES)}
SRC = {"Nasdaq": 0, "Yahoo Finance": 1}

compact = []
for e in data:
    hs = []
    for h in e["holders"]:
        hs.append([h["holder"], TI.get(h["type"], 0),
                   int(h["shares"]) if h.get("shares") else None,
                   round(h["pct_owned"], 3) if h.get("pct_owned") is not None else None,
                   int(h["market_value_usd"]) if h.get("market_value_usd") else None,
                   h.get("date"), SRC.get(h.get("source", "Nasdaq"), 0)])
    compact.append({"c": e["company"], "t": e["symbol"], "s": e.get("sector"),
                    "si": e.get("sub_industry"),
                    "so": int(e["shares_outstanding"]) if e.get("shares_outstanding") else None,
                    "ip": e.get("institutional_pct"), "h": hs})

gen = date.today().isoformat()
data_json = json.dumps(compact, separators=(",", ":"))
analysis_json = json.dumps(A, separators=(",", ":"))

html = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Follow the Money — S&P 500 Institutional Ownership</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Newsreader:ital,opsz,wght@0,6..72,400;0,6..72,600;0,6..72,700;1,6..72,400&family=Inter:wght@400;500;600;700&family=IBM+Plex+Mono:wght@400;500;600&display=swap" rel="stylesheet">
<script src="https://cdn.jsdelivr.net/npm/xlsx@0.18.5/dist/xlsx.full.min.js"></script>
<script src="https://cdn.jsdelivr.net/npm/echarts@5/dist/echarts.min.js"></script>
<style>
:root{--ink:#0d1b15;--paper:#fff;--bg:#f4f2ec;--green:#0b3d2e;--green2:#13533f;--gold:#b08d2e;--line:#e3e0d6;--muted:#6b7066;--chip:#eef1ec}
*{box-sizing:border-box}html,body{margin:0;padding:0}
body{background:var(--bg);color:var(--ink);font-family:'Inter',sans-serif;-webkit-font-smoothing:antialiased;line-height:1.5}
.num{font-family:'IBM Plex Mono',monospace;font-variant-numeric:tabular-nums}
a{color:var(--green2)}
.wrap{max-width:1180px;margin:0 auto;padding:0 28px}
header{background:var(--green);color:#f4f2ec;padding:34px 0 30px;border-bottom:4px solid var(--gold)}
.kicker{font-size:11px;letter-spacing:.22em;text-transform:uppercase;color:#9bb3a8;margin:0 0 6px}
.brand{font-family:'Newsreader',serif;font-weight:700;font-size:42px;letter-spacing:-.5px;line-height:1.05;margin:0}
.brand .em{font-style:italic;color:#e9c977}
.tag{font-size:13.5px;color:#cdd8d0;max-width:640px;margin:10px 0 0}
.stats{display:flex;gap:30px;flex-wrap:wrap;margin-top:22px}
.stat .v{font-family:'IBM Plex Mono',monospace;font-size:26px;font-weight:600;color:#fff}
.stat .l{font-size:11px;letter-spacing:.13em;text-transform:uppercase;color:#9bb3a8;margin-top:2px}

/* ===== Concentration of Power ===== */
.power{background:linear-gradient(180deg,#0d1b15 0%, #11271d 100%);color:#eef1ec;padding:50px 0 56px}
.sec-kick{font-size:11px;letter-spacing:.24em;text-transform:uppercase;color:var(--gold);margin:0 0 8px;font-weight:600}
.sec-title{font-family:'Newsreader',serif;font-size:34px;font-weight:700;margin:0 0 12px;color:#fff;letter-spacing:-.4px}
.sec-dek{font-size:15px;color:#b9c7bf;max-width:760px;margin:0 0 30px;line-height:1.6}
.bigrow{display:grid;grid-template-columns:repeat(4,1fr);gap:16px;margin-bottom:14px}
.bigstat{background:rgba(255,255,255,.04);border:1px solid rgba(176,141,46,.28);border-radius:14px;padding:20px 18px}
.bigstat .v{font-family:'IBM Plex Mono',monospace;font-size:34px;font-weight:600;color:#e9c977;line-height:1}
.bigstat .l{font-size:12px;color:#c3d0c8;margin-top:9px;line-height:1.4}
.caveat{font-size:12.5px;color:#9fb0a7;border-left:3px solid var(--gold);padding:9px 14px;margin:18px 0 34px;background:rgba(255,255,255,.03);border-radius:0 8px 8px 0}
.panels{display:grid;grid-template-columns:1fr 1fr;gap:22px}
.panel{background:rgba(255,255,255,.035);border:1px solid rgba(255,255,255,.09);border-radius:14px;padding:20px 20px 16px}
.panel.full{grid-column:1/-1}
.panel h3{font-family:'Newsreader',serif;font-size:20px;font-weight:600;margin:0 0 4px;color:#fff}
.panel p.sub{font-size:12.5px;color:#9fb0a7;margin:0 0 14px}
.chart{width:100%;height:340px}
.chart.tall{height:430px}
.dtable{width:100%;border-collapse:collapse;font-size:13px}
.dtable th{text-align:left;font-size:10px;letter-spacing:.09em;text-transform:uppercase;color:#8fa49a;padding:7px 10px;border-bottom:1px solid rgba(255,255,255,.12);font-weight:600}
.dtable td{padding:8px 10px;border-bottom:1px solid rgba(255,255,255,.06)}
.dtable td.r{text-align:right}
.dbar{height:7px;border-radius:4px;background:linear-gradient(90deg,var(--gold),#e9c977);display:inline-block;vertical-align:middle;margin-right:8px}
.tk2{font-family:'IBM Plex Mono',monospace;font-size:11px;background:rgba(176,141,46,.2);color:#e9c977;padding:2px 6px;border-radius:5px}
.heatwrap{overflow-x:auto}
.heat{border-collapse:collapse;font-size:12.5px;margin-bottom:8px;min-width:100%}
.heat th{font-size:10.5px;letter-spacing:.04em;color:#9fb0a7;padding:7px 9px;font-weight:600;text-align:center;font-family:'IBM Plex Mono',monospace}
.heat th.row{text-align:left;color:#cdd8d0;min-width:120px}
.heat td{padding:0;text-align:center}
.heat .cell{padding:9px 6px;font-family:'IBM Plex Mono',monospace;font-weight:600;color:#0d1b15;border-radius:5px;margin:2px;font-size:12px}
.heat td.rowlab{text-align:left;font-weight:600;color:#eef1ec;padding-left:4px;font-family:'Inter',sans-serif}
.grouplab{font-size:11px;letter-spacing:.1em;text-transform:uppercase;color:var(--gold);font-weight:600;margin:18px 0 8px}
.cogrid{display:grid;grid-template-columns:1fr 1fr;gap:26px}

/* ===== toolbar + explorer (existing) ===== */
.exptop{background:var(--green2);color:#eef1ec;padding:26px 0 20px;border-top:4px solid var(--gold)}
.exptop h2{font-family:'Newsreader',serif;font-size:26px;margin:0;font-weight:600}
.exptop p{font-size:13px;color:#cdd8d0;margin:6px 0 0}
.toolbar{position:sticky;top:0;z-index:20;background:rgba(244,242,236,.96);backdrop-filter:blur(8px);border-bottom:1px solid var(--line);padding:14px 0}
.tools{display:flex;gap:12px;align-items:center;flex-wrap:wrap}
input[type=search],select{font-family:'Inter',sans-serif;font-size:14px;border:1px solid var(--line);background:#fff;border-radius:9px;padding:10px 13px;color:var(--ink);outline:none}
input[type=search]{flex:1;min-width:220px}
input[type=search]:focus,select:focus{border-color:var(--green2);box-shadow:0 0 0 3px rgba(19,83,63,.12)}
.seg{display:flex;border:1px solid var(--line);border-radius:9px;overflow:hidden;background:#fff}
.seg button{border:0;background:#fff;padding:10px 15px;font-size:13px;font-weight:600;color:var(--muted);cursor:pointer}
.seg button.on{background:var(--green);color:#fff}
.btn{border:0;border-radius:9px;padding:10px 17px;font-size:13.5px;font-weight:600;cursor:pointer;display:inline-flex;align-items:center;gap:8px}
.btn-gold{background:var(--gold);color:#1c1404}.btn-gold:hover{background:#c79a33}
.count{font-size:12.5px;color:var(--muted);margin-left:auto}
main{padding:26px 0 70px}
.co{background:var(--paper);border:1px solid var(--line);border-radius:13px;margin-bottom:11px;overflow:hidden;box-shadow:0 1px 2px rgba(13,27,21,.04)}
.co-head{display:flex;align-items:center;gap:16px;padding:15px 20px;cursor:pointer;user-select:none}
.co-head:hover{background:#faf9f5}
.tk{font-family:'IBM Plex Mono',monospace;font-weight:600;font-size:13px;background:var(--green);color:#fff;padding:5px 9px;border-radius:7px;min-width:62px;text-align:center}
.co-name{font-weight:600;font-size:16px;font-family:'Newsreader',serif}
.co-sec{font-size:11.5px;color:var(--muted);margin-top:1px}
.co-right{margin-left:auto;text-align:right;display:flex;gap:26px;align-items:center}
.mini .v{font-family:'IBM Plex Mono',monospace;font-weight:600;font-size:15px}
.mini .l{font-size:10px;letter-spacing:.1em;text-transform:uppercase;color:var(--muted)}
.chev{color:var(--muted);transition:transform .2s;font-size:13px}.co.open .chev{transform:rotate(90deg)}
.co-body{display:none;border-top:1px solid var(--line);background:#fcfbf7}.co.open .co-body{display:block}
table{width:100%;border-collapse:collapse;font-size:13.5px}
thead th{text-align:left;font-size:10.5px;letter-spacing:.1em;text-transform:uppercase;color:var(--muted);padding:10px 14px;border-bottom:1px solid var(--line);font-weight:600;white-space:nowrap}
tbody td{padding:9px 14px;border-bottom:1px solid #efece3;vertical-align:middle}tbody tr:last-child td{border-bottom:0}
.rk{color:var(--muted);font-family:'IBM Plex Mono',monospace;font-size:12px}
td.r,th.r{text-align:right}
.bar{height:7px;border-radius:4px;background:linear-gradient(90deg,var(--green2),var(--gold));display:inline-block;vertical-align:middle;margin-right:8px}
.chip{display:inline-block;font-size:10.5px;font-weight:600;padding:3px 8px;border-radius:20px;background:var(--chip);color:var(--green2);white-space:nowrap}
.src1{color:var(--gold);font-size:10px;margin-left:5px;font-weight:600}
.empty{text-align:center;color:var(--muted);padding:60px 20px;font-size:15px}
footer{border-top:1px solid var(--line);padding:26px 0;font-size:12.5px;color:var(--muted)}footer b{color:var(--ink)}
.note{background:#fff;border:1px solid var(--line);border-left:3px solid var(--gold);border-radius:8px;padding:12px 16px;font-size:12.5px;color:#5a5f55;margin-top:14px}
@media(max-width:860px){.bigrow{grid-template-columns:repeat(2,1fr)}.panels,.cogrid{grid-template-columns:1fr}.sec-title{font-size:27px}.brand{font-size:31px}.co-right .mini:nth-child(2){display:none}}
</style>
</head>
<body>
<header><div class="wrap">
  <p class="kicker">S&P 500 · Institutional Ownership</p>
  <h1 class="brand">Follow the <span class="em">Money</span></h1>
  <p class="tag">Who owns America's largest public companies — and how few hands hold the controls. Top institutional shareholders for every S&P 500 constituent, with shares, percent owned, and the market value of each stake.</p>
  <div class="stats">
    <div class="stat"><div class="v" id="s-co">—</div><div class="l">Companies</div></div>
    <div class="stat"><div class="v" id="s-h">—</div><div class="l">Holder Positions</div></div>
    <div class="stat"><div class="v">25</div><div class="l">Top Holders / Co.</div></div>
    <div class="stat"><div class="v num">__GEN__</div><div class="l">Generated</div></div>
  </div>
</div></header>

<!-- ===== CONCENTRATION OF POWER ===== -->
<section class="power"><div class="wrap">
  <p class="sec-kick">The Big Picture</p>
  <h2 class="sec-title">The Concentration of Power</h2>
  <p class="sec-dek">Behind 503 different corporate logos sits a remarkably short list of owners. A handful of asset managers — led by Vanguard, BlackRock and State Street — sit atop the share register of almost every major American company at once. Here is how concentrated it really is.</p>

  <div class="bigrow">
    <div class="bigstat"><div class="v" id="h-b4pct">—</div><div class="l">Combined stake the <b>Big Four</b> hold in the average S&P 500 company</div></div>
    <div class="bigstat"><div class="v" id="h-b4val">—</div><div class="l">Reported value those four firms hold across the index</div></div>
    <div class="bigstat"><div class="v" id="h-vg">—</div><div class="l">Companies where <b>Vanguard</b> is the single largest shareholder</div></div>
    <div class="bigstat"><div class="v" id="h-all3">—</div><div class="l">Companies where Vanguard, BlackRock <b>and</b> State Street are all top holders</div></div>
  </div>
  <div class="caveat" id="caveat">Note: these are mostly index-fund managers holding shares on behalf of millions of ordinary savers. They don't own the money — but they vote the shares, which concentrates influence over corporate America in very few hands.</div>

  <div class="panels">
    <div class="panel"><h3>Who holds the most</h3><p class="sub">Top institutions by reported value held across the S&P 500 (de-duplicated to each firm's largest filing per company)</p><div id="chartLead" class="chart tall"></div></div>
    <div class="panel"><h3>The name atop nearly every register</h3><p class="sub">Number of companies where each firm is the single largest shareholder</p><div id="chartN1" class="chart tall"></div></div>
    <div class="panel full"><h3>Concentration by sector</h3><p class="sub">Average combined stake of the Big Four (Vanguard, BlackRock, State Street, Geode) by sector</p><div id="chartSec" class="chart"></div></div>
    <div class="panel"><h3>Most dominated by a single shareholder</h3><p class="sub">Companies with the highest ownership by one holder — where concentration is most extreme</p><div id="domTable"></div></div>
    <div class="panel"><h3>Common ownership across rivals</h3><p class="sub">The same three firms are simultaneously top owners of direct competitors (% owned)</p><div id="coWrap"></div></div>
  </div>
</div></section>

<div class="exptop"><div class="wrap"><h2>Explore every company</h2><p>Search all 503 constituents, or switch to shareholder view to trace one investor across the index.</p></div></div>

<div class="toolbar"><div class="wrap tools">
  <div class="seg" id="mode"><button data-m="co" class="on">By Company</button><button data-m="ho">By Shareholder</button></div>
  <input type="search" id="q" placeholder="Search company or ticker…">
  <select id="sec"><option value="">All sectors</option></select>
  <button class="btn btn-gold" id="dl">⬇ Download Excel</button>
  <span class="count" id="count"></span>
</div></div>

<main><div class="wrap" id="list"></div></main>

<footer><div class="wrap">
  <b>Source:</b> Nasdaq institutional-holdings data (Brown-Forman / BF.B via Yahoo Finance). Figures reflect the latest quarterly 13F filings and are not real-time. <b>% Owned</b> = shares held ÷ shares outstanding. Where a firm files under several related entities (e.g. multiple Vanguard or BlackRock units), the concentration analysis uses its <b>largest single position</b> per company to avoid double-counting. <b>Holder Type</b> is a best-effort label — all holders shown are institutional 13F filers.
  <div class="note">Click any company to expand its top holders. Use “Download Excel” for the full workbook (Holdings + Companies summary + notes).</div>
</div></footer>

<script>
const TYPES=__TYPES__;
const DATA=JSON.parse(__DATA__);
const A=JSON.parse(__ANALYSIS__);
const entities = {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'};
const escapeHTML = value => String(value).replace(/[&<>"']/g, char => entities[char]);
const fmtN=n=>n==null?'—':n.toLocaleString('en-US');
const fmtUSD=n=>n==null?'—':'$'+n.toLocaleString('en-US');
const fmtPct=n=>n==null?'—':n.toFixed(2)+'%';
const T=1e12;
let mode='co';

/* ---------- Concentration section ---------- */
document.getElementById('s-co').textContent=DATA.length.toLocaleString();
document.getElementById('s-h').textContent=DATA.reduce((a,d)=>a+d.h.length,0).toLocaleString();
document.getElementById('h-b4pct').textContent=A.big4.combinedAvgPct.toFixed(1)+'%';
document.getElementById('h-b4val').textContent='$'+(A.big4.totalValue/T).toFixed(1)+'T';
const vgN1=(A.numberOne.find(x=>x[0]==='Vanguard')||['',0])[1];
document.getElementById('h-vg').textContent=vgN1+' / '+A.meta.nCompanies;
document.getElementById('h-all3').textContent=A.big4.big3AllPresent+' / '+A.meta.nCompanies;

const GREEN='#1f6b50',GOLD='#c79a33',AX='#8fa49a',GRID='rgba(255,255,255,.07)';
function hbar(el,cats,vals,color,labFmt,axFmt){
  const c=echarts.init(document.getElementById(el));
  c.setOption({
    grid:{left:8,right:54,top:6,bottom:24,containLabel:true},
    tooltip:{trigger:'axis',axisPointer:{type:'shadow'}},
    xAxis:{type:'value',axisLabel:{color:AX,formatter:axFmt},splitLine:{lineStyle:{color:GRID}},axisLine:{show:false},axisTick:{show:false}},
    yAxis:{type:'category',data:cats.slice().reverse(),axisLabel:{color:'#dbe5df',fontSize:12},axisLine:{lineStyle:{color:GRID}},axisTick:{show:false}},
    series:[{type:'bar',data:vals.slice().reverse(),barWidth:'62%',
      itemStyle:{color:color,borderRadius:[0,4,4,0]},
      label:{show:true,position:'right',color:'#e9c977',fontFamily:'IBM Plex Mono',fontSize:11,formatter:labFmt}}]
  });
  return c;
}
const charts=[];
// leaderboard (top 12 by value)
const lb=A.leaderboard.slice(0,12);
charts.push(hbar('chartLead',lb.map(x=>x.firm),lb.map(x=>+(x.value/T).toFixed(2)),
  GREEN,p=>'$'+p.value+'T',v=>'$'+v+'T'));
// #1 holder (top 8)
const n1=A.numberOne.slice(0,8);
charts.push(hbar('chartN1',n1.map(x=>x[0]),n1.map(x=>x[1]),
  GOLD,p=>p.value,v=>v));
// sector
charts.push(hbar('chartSec',A.sector.map(x=>x.sector),A.sector.map(x=>x.big4_avg),
  GREEN,p=>p.value+'%',v=>v+'%'));

// dominated table
(function(){
  const mx=Math.max(...A.dominated.map(d=>d.pct));
  let h='<table class="dtable"><thead><tr><th>Company</th><th>Largest holder</th><th class="r">% Owned</th></tr></thead><tbody>';
  A.dominated.forEach(d=>{
    const w=Math.max(3,Math.round(d.pct/mx*70));
    h+=`<tr><td><span class="tk2">${escapeHTML(d.ticker)}</span> ${escapeHTML(d.company)}</td><td style="color:#cdd8d0">${escapeHTML(d.holder)}</td><td class="r"><span class="dbar" style="width:${w}px"></span><b style="color:#e9c977">${d.pct.toFixed(1)}%</b></td></tr>`;
  });
  document.getElementById('domTable').innerHTML=h+'</tbody></table>';
})();

// common ownership heatmaps
(function(){
  const groups=A.commonOwnership.filter(g=>g.tickers.length);
  const firms=Object.keys(groups[0].firms);
  function cellColor(p){const l=Math.max(34,72-p*3.0);return `hsl(150 42% ${l}%)`;}
  let html='<div class="cogrid">';
  groups.forEach((g,i)=>{
    html+=`<div><div class="grouplab">${escapeHTML(g.group)}</div><div class="heatwrap"><table class="heat"><thead><tr><th class="row"></th>`+
      g.tickers.map(t=>`<th>${escapeHTML(t)}</th>`).join('')+'</tr></thead><tbody>';
    firms.forEach(f=>{
      html+=`<tr><td class="rowlab">${escapeHTML(f)}</td>`+
        g.tickers.map(t=>{const p=g.firms[f][t]||0;return `<td><div class="cell" style="background:${cellColor(p)}">${p?p.toFixed(1):'·'}</div></td>`;}).join('')+'</tr>';
    });
    html+='</tbody></table></div></div>';
  });
  document.getElementById('coWrap').innerHTML=html+'</div>';
})();
window.addEventListener('resize',()=>charts.forEach(c=>c.resize()));

/* ---------- Explorer (company / shareholder) ---------- */
const secs=[...new Set(DATA.map(d=>d.s).filter(Boolean))].sort();
const secSel=document.getElementById('sec');
secs.forEach(s=>{const o=document.createElement('option');o.value=s;o.textContent=s;secSel.appendChild(o);});
const list=document.getElementById('list'),q=document.getElementById('q'),count=document.getElementById('count');

function holderTable(d){
  const maxPct=Math.max(...d.h.map(h=>h[3]||0),0.001);
  let r='<table><thead><tr><th class="rk">#</th><th>Shareholder</th><th>Type</th><th class="r">Shares Held</th><th class="r">% Owned</th><th class="r">Market Value</th><th class="r">As Of</th></tr></thead><tbody>';
  d.h.forEach((h,i)=>{const w=Math.max(2,Math.round((h[3]||0)/maxPct*46));
    r+=`<tr><td class="rk">${i+1}</td><td><b>${escapeHTML(h[0])}</b>${h[6]===1?'<span class=src1>YF</span>':''}</td><td><span class="chip">${escapeHTML(TYPES[h[1]])}</span></td><td class="r num">${fmtN(h[2])}</td><td class="r num"><span class="bar" style="width:${w}px"></span>${fmtPct(h[3])}</td><td class="r num">${fmtUSD(h[4])}</td><td class="r num" style="color:var(--muted)">${escapeHTML(h[5]||'—')}</td></tr>`;});
  return r+'</tbody></table>';
}
function companyCard(d,idx){const val=d.h.reduce((a,h)=>a+(h[4]||0),0);
  return `<div class="co" data-i="${idx}"><div class="co-head"><span class="tk">${escapeHTML(d.t)}</span><div><div class="co-name">${escapeHTML(d.c)}</div><div class="co-sec">${escapeHTML(d.s||'')}${escapeHTML(d.si?' · '+d.si:'')}</div></div><div class="co-right"><div class="mini"><div class="v num">${d.ip!=null?d.ip.toFixed(1)+'%':'—'}</div><div class="l">Inst. Owned</div></div><div class="mini"><div class="v num">${d.h.length}</div><div class="l">Holders</div></div><div class="mini"><div class="v num">$${(val/1e9).toFixed(1)}B</div><div class="l">Top Stakes</div></div><span class="chev">▶</span></div></div><div class="co-body"></div></div>`;}
function renderCompanies(){const term=q.value.trim().toLowerCase(),sec=secSel.value;
  const f=DATA.filter(d=>(!sec||d.s===sec)&&(!term||d.c.toLowerCase().includes(term)||d.t.toLowerCase().includes(term)));
  count.textContent=f.length+' companies';
  if(!f.length){list.innerHTML='<div class="empty">No companies match your search.</div>';return;}
  list.innerHTML=f.map(d=>companyCard(d,DATA.indexOf(d))).join('');}
function renderHolders(){const term=q.value.trim().toLowerCase();count.textContent='';
  if(term.length<2){list.innerHTML='<div class="empty">Type a shareholder name (e.g. “Berkshire”, “Vanguard”, “Norges”) to see every S&P 500 company they hold.</div>';return;}
  const rows=[];DATA.forEach(d=>d.h.forEach(h=>{if(h[0].toLowerCase().includes(term))rows.push({d,h});}));
  rows.sort((a,b)=>(b.h[4]||0)-(a.h[4]||0));count.textContent=rows.length+' positions';
  if(!rows.length){list.innerHTML='<div class="empty">No shareholder matches “'+escapeHTML(q.value)+'”.</div>';return;}
  const tot=rows.reduce((a,r)=>a+(r.h[4]||0),0);
  let html=`<div class="co" style="cursor:default"><div class="co-head" style="cursor:default"><div><div class="co-name">${rows.length} positions across ${new Set(rows.map(r=>r.d.t)).size} companies</div><div class="co-sec">Combined reported value ${fmtUSD(tot)}</div></div></div><div class="co-body" style="display:block"><table><thead><tr><th>Company</th><th>Ticker</th><th>Shareholder (as filed)</th><th>Type</th><th class="r">Shares</th><th class="r">% Owned</th><th class="r">Market Value</th></tr></thead><tbody>`;
  rows.slice(0,400).forEach(r=>{html+=`<tr><td><b>${escapeHTML(r.d.c)}</b></td><td class="num">${escapeHTML(r.d.t)}</td><td>${escapeHTML(r.h[0])}</td><td><span class="chip">${escapeHTML(TYPES[r.h[1]])}</span></td><td class="r num">${fmtN(r.h[2])}</td><td class="r num">${fmtPct(r.h[3])}</td><td class="r num">${fmtUSD(r.h[4])}</td></tr>`;});
  html+='</tbody></table>';if(rows.length>400)html+='<div class="co-sec" style="padding:12px 14px">Showing top 400 by market value. Refine your search to narrow.</div>';
  list.innerHTML=html+'</div></div>';}
function render(){mode==='co'?renderCompanies():renderHolders();}
list.addEventListener('click',e=>{const head=e.target.closest('.co-head');if(!head||mode!=='co')return;const co=head.parentElement;if(!co.dataset.i)return;const body=co.querySelector('.co-body');if(!co.classList.contains('open'))body.innerHTML=holderTable(DATA[+co.dataset.i]);co.classList.toggle('open');});
document.getElementById('mode').addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;document.querySelectorAll('#mode button').forEach(x=>x.classList.remove('on'));b.classList.add('on');mode=b.dataset.m;q.placeholder=mode==='co'?'Search company or ticker…':'Search shareholder name…';secSel.style.display=mode==='co'?'':'none';render();});
q.addEventListener('input',render);secSel.addEventListener('change',render);

document.getElementById('dl').addEventListener('click',()=>{const btn=document.getElementById('dl');btn.textContent='Building…';setTimeout(()=>{
  const wb=XLSX.utils.book_new();
  const H=[['Company','Ticker','Sector','Sub-Industry','Holder Rank','Shareholder','Holder Type','Shares Held','% Owned','Market Value (USD)','Report Date','Source']];
  const C=[['Company','Ticker','Sector','Shares Outstanding','Institutional Ownership %','# Holders Listed','Value of Listed Holdings (USD)']];
  DATA.forEach(d=>{let tv=0;d.h.forEach((h,i)=>{tv+=h[4]||0;H.push([d.c,d.t,d.s,d.si,i+1,h[0],TYPES[h[1]],h[2],h[3],h[4],h[5],h[6]===1?'Yahoo Finance':'Nasdaq']);});C.push([d.c,d.t,d.s,d.so,d.ip,d.h.length,tv]);});
  const wsH=XLSX.utils.aoa_to_sheet(H);wsH['!cols']=[{wch:34},{wch:9},{wch:22},{wch:30},{wch:11},{wch:38},{wch:24},{wch:16},{wch:10},{wch:18},{wch:12},{wch:12}];
  const wsC=XLSX.utils.aoa_to_sheet(C);wsC['!cols']=[{wch:34},{wch:9},{wch:22},{wch:18},{wch:22},{wch:16},{wch:28}];
  XLSX.utils.book_append_sheet(wb,wsH,'Holdings');XLSX.utils.book_append_sheet(wb,wsC,'Companies');
  const rd=[['Follow the Money — S&P 500 Institutional Ownership'],[],['Generated: __GEN__'],['Companies: '+DATA.length],['Holder rows: '+DATA.reduce((a,d)=>a+d.h.length,0)],[],['Source: Nasdaq institutional-holdings; Brown-Forman (BF.B) via Yahoo Finance.'],['% Owned = shares held / shares outstanding. Figures from quarterly 13F filings, not real-time.'],['Holder Type is a best-effort label; all holders are institutional 13F filers.']];
  XLSX.utils.book_append_sheet(wb,XLSX.utils.aoa_to_sheet(rd),'README');
  XLSX.writeFile(wb,'Follow_the_Money_SP500.xlsx');btn.textContent='⬇ Download Excel';},30);});

render();
</script>
</body>
</html>"""

html = (html.replace("__DATA__", json.dumps(data_json).replace("<", "\\u003c"))
            .replace("__ANALYSIS__", json.dumps(analysis_json).replace("<", "\\u003c"))
            .replace("__TYPES__", json.dumps(TYPES))
            .replace("__GEN__", gen))

with open("netlify-publish/index.html", "w", encoding="utf-8") as f:
    f.write(html)
print(f"Wrote netlify-publish/index.html ({len(html)/1e6:.2f} MB)")
