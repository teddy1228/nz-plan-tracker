from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from database import get_all_plans

app = FastAPI(title="NZ Mobile Plan Tracker")


@app.get("/")
def home():
    return {"message": "NZ Mobile Plan Tracker API. Visit /dashboard for the UI or /plans for raw data."}


@app.get("/plans")
def plans():
    return get_all_plans()


@app.get("/compare")
def compare():
    """Return only the latest snapshot for each provider+plan."""
    all_plans = get_all_plans()
    seen = set()
    latest = []
    for p in all_plans:
        key = (p["provider"], p["name"], p["period"])
        if key not in seen:
            seen.add(key)
            latest.append(p)
    return latest


@app.get("/dashboard", response_class=HTMLResponse)
def dashboard():
    return """
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>NZ Mobile Plan Tracker</title>
<script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
<style>
:root{
  --bg:#f5f5f7; --card:rgba(255,255,255,0.72); --ink:#1d1d1f; --sub:#86868b;
  --line:rgba(0,0,0,0.07); --2d:#e6007e; --one:#00a45f; --sk:#ff6900;
  --radius:22px; --shadow:0 8px 30px rgba(0,0,0,0.06);
}
*{box-sizing:border-box;margin:0;padding:0}
body{
  font-family:-apple-system,BlinkMacSystemFont,"SF Pro Display","Segoe UI",sans-serif;
  background:var(--bg); color:var(--ink);
  -webkit-font-smoothing:antialiased; padding-bottom:80px;
}
header{
  position:sticky; top:0; z-index:50;
  background:rgba(245,245,247,0.8); backdrop-filter:saturate(180%) blur(20px);
  -webkit-backdrop-filter:saturate(180%) blur(20px);
  border-bottom:1px solid var(--line); padding:22px 0;
}
.wrap{max-width:1040px; margin:0 auto; padding:0 24px;}
header h1{font-size:24px; font-weight:700; letter-spacing:-0.02em;}
header p{color:var(--sub); font-size:14px; margin-top:4px;}
.section-title{font-size:13px; font-weight:600; color:var(--sub);
  text-transform:uppercase; letter-spacing:0.06em; margin:48px 4px 16px;}
.stats{display:grid; grid-template-columns:repeat(3,1fr); gap:18px;}
.stat-card{
  background:var(--card); backdrop-filter:blur(20px); -webkit-backdrop-filter:blur(20px);
  border:1px solid var(--line); border-radius:var(--radius); padding:24px;
  box-shadow:var(--shadow); position:relative; overflow:hidden;
}
.stat-card::before{content:""; position:absolute; top:0; left:0; right:0; height:4px;}
.stat-card.c2d::before{background:var(--2d);}
.stat-card.cone::before{background:var(--one);}
.stat-card.csk::before{background:var(--sk);}
.stat-name{font-size:17px; font-weight:700; margin-bottom:18px;}
.stat-name.c2d{color:var(--2d);} .stat-name.cone{color:var(--one);} .stat-name.csk{color:var(--sk);}
.stat-row{display:flex; justify-content:space-between; padding:7px 0; font-size:14px;}
.stat-row span:first-child{color:var(--sub);}
.stat-row span:last-child{font-weight:600;}
.panel{
  background:var(--card); backdrop-filter:blur(20px); -webkit-backdrop-filter:blur(20px);
  border:1px solid var(--line); border-radius:var(--radius); padding:8px 26px 14px;
  box-shadow:var(--shadow); margin-bottom:18px;
}
.panel h3{font-size:16px; font-weight:700; padding:18px 0 6px; display:flex; align-items:center; gap:9px;}
.dot{width:9px; height:9px; border-radius:50%;}
.dot.c2d{background:var(--2d);} .dot.cone{background:var(--one);} .dot.csk{background:var(--sk);}
table{width:100%; border-collapse:collapse; font-size:14px;}
th{text-align:left; color:var(--sub); font-weight:500; font-size:12px;
  text-transform:uppercase; letter-spacing:0.04em; padding:10px 8px; border-bottom:1px solid var(--line);}
td{padding:13px 8px; border-bottom:1px solid var(--line);}
tr:last-child td{border-bottom:none;}
tbody tr{transition:background 0.15s;}
tbody tr:hover{background:rgba(0,0,0,0.025);}
.price{font-weight:700;}
.sale{color:var(--2d); font-weight:600;}
.muted{color:var(--sub);}
.controls{padding:16px 0 6px;}
select{
  font-family:inherit; font-size:14px; padding:10px 16px; border-radius:12px;
  border:1px solid var(--line); background:rgba(255,255,255,0.9); color:var(--ink);
  outline:none; cursor:pointer; min-width:320px;
}
canvas{margin-top:14px;}
@media(max-width:760px){.stats{grid-template-columns:1fr;} select{min-width:100%;}}
</style>
</head>
<body>
<header><div class="wrap">
  <h1>NZ Mobile Plan Tracker</h1>
  <p>Live pricing across 2degrees, One NZ and Skinny</p>
</div></header>

<div class="wrap">
  <div class="section-title">Overview</div>
  <div class="stats" id="stats"></div>

  <div class="section-title">By Provider</div>
  <div id="providerPanels"></div>

  <div class="section-title">Price History</div>
  <div class="panel">
    <div class="controls">
      <select id="planSelect"></select>
    </div>
    <canvas id="priceChart" height="92"></canvas>
  </div>
</div>

<script>
let allPlans=[], chart=null;
const PROVIDERS=[
  {name:"2degrees", cls:"c2d"},
  {name:"One NZ",   cls:"cone"},
  {name:"Skinny",   cls:"csk"}
];

async function load(){
  allPlans=await (await fetch('/plans')).json();
  const latest=await (await fetch('/compare')).json();
  renderStats(latest);
  renderProviders(latest);
  renderDropdown(latest);
}

function numericPrices(plans){
  return plans.map(p=>parseFloat(p.price)).filter(n=>!isNaN(n));
}

function renderStats(latest){
  const el=document.getElementById('stats');
  el.innerHTML='';
  PROVIDERS.forEach(prov=>{
    const plans=latest.filter(p=>p.provider===prov.name);
    const prices=numericPrices(plans);
    const min=prices.length?Math.min(...prices):0;
    const max=prices.length?Math.max(...prices):0;
    const avg=prices.length?(prices.reduce((a,b)=>a+b,0)/prices.length):0;
    el.innerHTML+=`<div class="stat-card ${prov.cls}">
      <div class="stat-name ${prov.cls}">${prov.name}</div>
      <div class="stat-row"><span>Plans</span><span>${plans.length}</span></div>
      <div class="stat-row"><span>Lowest</span><span>$${min.toFixed(2)}</span></div>
      <div class="stat-row"><span>Highest</span><span>$${max.toFixed(2)}</span></div>
      <div class="stat-row"><span>Average</span><span>$${avg.toFixed(2)}</span></div>
    </div>`;
  });
}

function renderProviders(latest){
  const el=document.getElementById('providerPanels');
  el.innerHTML='';
  PROVIDERS.forEach(prov=>{
    const plans=latest.filter(p=>p.provider===prov.name);
    let rows='';
    plans.forEach(p=>{
      const sale=p.sale_price?`<span class="sale">$${p.sale_price}</span>`:'<span class="muted">-</span>';
      rows+=`<tr>
        <td>${p.name}</td>
        <td class="price">$${p.price}</td>
        <td>${sale}</td>
        <td class="muted">${p.data_mb}</td>
        <td class="muted">${p.period}</td>
      </tr>`;
    });
    el.innerHTML+=`<div class="panel">
      <h3><span class="dot ${prov.cls}"></span>${prov.name}</h3>
      <table>
        <thead><tr><th>Plan</th><th>Price</th><th>Sale</th><th>Data</th><th>Period</th></tr></thead>
        <tbody>${rows}</tbody>
      </table>
    </div>`;
  });
}

function renderDropdown(latest){
  const sel=document.getElementById('planSelect');
  sel.innerHTML='';
  latest.forEach(p=>{
    const key=p.provider+' | '+p.name+' | '+p.period;
    const opt=document.createElement('option');
    opt.value=key; opt.textContent=key;
    sel.appendChild(opt);
  });
  sel.addEventListener('change',()=>drawChart(sel.value));
  if(latest.length) drawChart(sel.value);
}

function drawChart(key){
  const [provider,name,period]=key.split(' | ');
  const hist=allPlans
    .filter(p=>p.provider===provider&&p.name===name&&p.period===period)
    .sort((a,b)=>a.scraped_at.localeCompare(b.scraped_at));
  const labels=hist.map(p=>p.scraped_at);
  const prices=hist.map(p=>parseFloat(p.price));
  if(chart) chart.destroy();
  chart=new Chart(document.getElementById('priceChart'),{
    type:'line',
    data:{labels,datasets:[{
      label:name+' price ($)', data:prices,
      borderColor:'#0071e3', backgroundColor:'rgba(0,113,227,0.08)',
      borderWidth:2.5, tension:0.3, pointRadius:5, pointBackgroundColor:'#0071e3', fill:true
    }]},
    options:{
      plugins:{legend:{labels:{font:{family:'-apple-system'}}}},
      scales:{
        y:{beginAtZero:false, grid:{color:'rgba(0,0,0,0.05)'}},
        x:{grid:{display:false}}
      }
    }
  });
}
load();
</script>
</body>
</html>
"""