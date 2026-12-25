"""Build index.html from supermarket_large_dataset.parquet (pip install duckdb)."""
import duckdb, json

c = duckdb.connect()
c.execute("""create view d as select *, year(transaction_date)::varchar y
  from read_parquet('supermarket_large_dataset.parquet') where payment_status='Completed'""")

def rows(sql): return c.execute(sql).fetchall()

data = {}
for year in ('All', '2023', '2024'):
    for clean in (0, 1):
        w = "1=1" + (f" and y='{year}'" if year != 'All' else "") + (" and quantity=units_sold" if clean else "")
        group = lambda col: rows(f"select {col}, round(sum(net_sales),2) from d where {w} group by 1 order by 2 desc limit 10")
        data[f"{year}{clean}"] = {
            "k": rows(f"""select sum(net_sales), sum(gross_profit)/sum(net_sales), count(*), sum(quantity),
                count(distinct customer_id), sum(net_sales)/count(*), sum(refund_amount) from d where {w}""")[0],
            "month": rows(f"select strftime(transaction_date,'%Y-%m'), round(sum(net_sales),2) from d where {w} group by 1 order by 1"),
            "category": group("product_category"),
            "payment": group("payment_method"),
            "channel": group("sales_channel"),
        }

html = """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Supermarket KPI dashboard</title>
<style>
:root{--bg:#eef3ee;--card:#fff;--ink:#17251d;--mute:#56685d;--bar:#1f7a4d;--hi:#7b2d5e;color-scheme:light}
@media(prefers-color-scheme:dark){:root{--bg:#101a14;--card:#19261e;--ink:#e8f0ea;--mute:#9fb2a5;--bar:#57c48a;--hi:#e08cc0;color-scheme:dark}}
body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 "Segoe UI",system-ui,sans-serif}
main{max-width:1040px;margin:auto;padding:24px 16px}h1{margin:0;font-size:2rem}h2{font-size:1rem;margin:0 0 12px}
p{color:var(--mute);margin:4px 0 16px}select,label{font:inherit;margin-right:16px}
#kpi{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));margin:16px 0;background:var(--card);border-top:4px solid var(--hi)}
#kpi div{padding:14px;color:var(--mute)}#kpi b{display:block;font-size:1.6rem;color:var(--ink);font-variant-numeric:tabular-nums}
section{background:var(--card);padding:16px;margin-bottom:16px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(290px,1fr));gap:16px}.grid section{margin:0}
.r{display:grid;grid-template-columns:110px 1fr 80px;gap:8px;align-items:center;margin:6px 0}.r span:last-child{text-align:right}
.r i{display:block;height:12px;background:var(--bar)}
#month{display:flex;align-items:flex-end;gap:3px;height:200px}#month i{flex:1;background:var(--bar)}#month i:hover{background:var(--hi)}
#range{display:flex;justify-content:space-between;margin:6px 0 0}
</style><main>
<h1>Supermarket KPI dashboard</h1><p>Completed transaction lines, 2023 to 2024</p>
<select id="year" aria-label="Year"><option value="All">All years</option><option>2023</option><option>2024</option></select>
<label><input type="checkbox" id="clean"> Exclude rows where quantity and units sold disagree</label>
<div id="kpi"></div>
<section><h2>Monthly net sales</h2><div id="month"></div><p id="range"></p><p id="tip">Point at a bar to see its value.</p></section>
<div class="grid"><section><h2>Top 10 categories</h2><div id="category"></div></section>
<div><section><h2>Sales by payment method</h2><div id="payment"></div></section><br>
<section><h2>Sales by channel</h2><div id="channel"></div></section></div></div>
<p>Refunds are shown separately and are not deducted from net sales. Gross margin is gross profit divided by net sales.</p>
</main><script>
const D=__DATA__,$=id=>document.getElementById(id);
const n=v=>Math.round(v).toLocaleString('en-US'),short=v=>v>=1e6?(v/1e6).toFixed(2)+'M':v>=1e3?(v/1e3).toFixed(1)+'K':n(v);
const esc=s=>String(s??'Unknown').replace(/&/g,'&amp;').replace(/</g,'&lt;');
function draw(){
 const d=D[$('year').value+($('clean').checked?1:0)],k=d.k;
 $('kpi').innerHTML=[['Net sales',short(k[0])],['Gross margin',(k[1]*100).toFixed(1)+'%'],['Transaction lines',n(k[2])],['Items',n(k[3])],['Customers',n(k[4])],['Average line sale',k[5].toFixed(2)],['Refunds',short(k[6])]]
  .map(([a,b])=>`<div>${a}<b>${b}</b></div>`).join('');
 const max=Math.max(...d.month.map(r=>r[1]));
 $('month').innerHTML=d.month.map(([m,v])=>`<i style="height:${v/max*100}%" title="${m}: ${n(v)}" data-t="${m}: ${n(v)}"></i>`).join('');
 $('range').innerHTML=`<span>${d.month[0][0]}</span><span>${d.month.at(-1)[0]}</span>`;
 for(const id of ['category','payment','channel']){const m=d[id][0][1];
  $(id).innerHTML=d[id].map(([a,v])=>`<div class="r"><span>${esc(a)}</span><span><i style="width:${v/m*100}%"></i></span><span>${short(v)}</span></div>`).join('')}
}
$('month').onpointerover=e=>{if(e.target.dataset.t)$('tip').textContent=e.target.dataset.t};
$('year').onchange=$('clean').onchange=draw;draw();
</script></html>"""

open("index.html", "w", encoding="utf-8").write(html.replace("__DATA__", json.dumps(data, default=float)))
k = data["All0"]["k"]
print("net sales", k[0], "margin", k[1], "lines", k[2], "customers", k[4])
print(data["All0"]["payment"], data["All0"]["channel"], len(data["All0"]["month"]))
