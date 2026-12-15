import csv
import json
from pathlib import Path

BASE = Path(__file__).resolve().parent

def read(name):
    with (BASE / 'data' / name).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))

def main():
    data = {'products': read('combined_products.csv'), 'matches': read('price_comparison.csv')}
    payload = json.dumps(data, ensure_ascii=False).replace('<', '\\u003c')
    (BASE / 'index.html').write_text(TEMPLATE.replace('__DATA__', payload), encoding='utf-8')
    print('Dashboard created:', BASE / 'index.html')

TEMPLATE = '''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>MobileCompare</title><style>
*{box-sizing:border-box}body{margin:0;background:#f4f6fa;color:#17233b;font:15px system-ui,sans-serif}main{max-width:1200px;margin:auto;padding:32px 20px}h1{font-size:36px;margin:0}p{color:#64748b}button,input,select{font:inherit;padding:12px;border:1px solid #cbd5e1;border-radius:9px;background:white;color:inherit}button{cursor:pointer}button.active{background:#17233b;color:white}nav,.filters,.metrics{display:flex;gap:12px;flex-wrap:wrap;margin:20px 0}.metric,.card,.offer{background:white;border:1px solid #e0e5ed;border-radius:12px;padding:18px}.metric{flex:1;min-width:130px}.metric strong{display:block;font-size:30px}.filters input{flex:1;min-width:180px}.card{display:flex;gap:20px;margin:12px 0;align-items:center}.photo{width:110px;height:130px;object-fit:contain;flex-shrink:0}.detail{flex:1;min-width:0}h2{font-size:19px;margin:0 0 12px}.offers{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}.price{font-size:25px;font-weight:700;margin:8px 0}.low,.stock{color:#087a45}.out{color:#b42318}.offer a{display:inline-block;margin-top:12px;color:#2459a8}small{display:block;color:#64748b;margin:5px 0}footer{margin-top:30px;color:#64748b}@media(max-width:600px){.card{align-items:flex-start;flex-direction:column}.detail{width:100%}.offers{grid-template-columns:1fr}.photo{height:90px}}
</style></head><body><main><h1>MobileCompare</h1><p>Discover and compare smartphones across LDLC and Electro Dépôt.</p><div class="metrics" id="metrics"></div><nav><button id="compare" class="active">Compare Prices</button><button id="catalogue">All Smartphones</button></nav><div class="filters"><input id="search" placeholder="Search smartphones" aria-label="Search smartphones"><select id="filter" aria-label="Filter"></select><select id="availability" aria-label="Availability"></select><select id="sort" aria-label="Sort"><option value="asc">Price: Low to High</option><option value="desc">Price: High to Low</option><option value="name">Product Name</option></select></div><p id="count"></p><div id="results"></div><footer>MobileCompare · ESILV Academic Web Scraping Project<br>Prices and stock reflect the extraction date. Candidate matches require specification verification. Shipping costs are not included.</footer></main>
<script type="application/json" id="dataset">__DATA__</script><script>
const {products,matches}=JSON.parse(document.getElementById('dataset').textContent);const $=id=>document.getElementById(id);let mode='compare';
function el(tag,text,cls){const n=document.createElement(tag);if(text!=null)n.textContent=text;if(cls)n.className=cls;return n}
function url(s){try{const u=new URL(s);return ['http:','https:'].includes(u.protocol)?u.href:null}catch{return null}}
function price(x){return new Intl.NumberFormat('en-IE',{style:'currency',currency:'EUR'}).format(Number(x))}
function options(node,values){node.replaceChildren(...values.map(v=>{const o=el('option',v);o.value=v;return o}))}
function offer(p,low){const n=el('div',null,'offer');n.append(el('strong',p.website),el('div',price(p.price_eur),'price'+(low?' low':'')),el('div',p.availability||'Unknown',p.availability==='In Stock'?'stock':p.availability==='Out of Stock'?'out':''));n.append(el('small',p.rating&&Number.isFinite(Number(p.rating))?'★ '+Number(p.rating).toFixed(1)+'/5 · '+(p.review_count||'Unknown')+' reviews':'Rating unavailable'));const link=url(p.product_url);if(link){const a=el('a','View product ↗');a.href=link;a.target='_blank';a.rel='noopener noreferrer';n.append(a)}return n}
function side(row,suffix){const p={};for(const k of ['product_name','brand','website','price_eur','availability','rating','review_count','product_url','image_url'])p[k]=row[k+'_'+suffix];return p}
function card(name,items){const c=el('article',null,'card');const src=url(items[0].image_url);if(src){const img=el('img',null,'photo');img.src=src;img.alt=name;img.loading='lazy';img.onerror=()=>img.remove();c.append(img)}const d=el('div',null,'detail');d.append(el('h2',name));const offers=el('div',null,'offers');items.forEach(p=>offers.append(offer(p,items.length===2&&Number(p.price_eur)<Number(items.find(q=>q!==p).price_eur))));d.append(offers);c.append(d);return c}
function render(){const q=$('search').value.toLowerCase(),f=$('filter').value,a=$('availability').value;let rows=mode==='compare'?matches.map(r=>({name:r.product_name_ldlc,items:[side(r,'ldlc'),side(r,'electro')]})):products.map(p=>({name:p.product_name,items:[p]}));rows=rows.filter(r=>r.name.toLowerCase().includes(q)&&(f==='All'||(mode==='compare'?r.name.toLowerCase().includes(f.toLowerCase()):r.items[0].website===f))&&(a==='All'||r.items.some(p=>p.availability===a)));const min=r=>Math.min(...r.items.map(p=>Number(p.price_eur)));rows.sort((x,y)=>$('sort').value==='name'?x.name.localeCompare(y.name):($('sort').value==='asc'?1:-1)*(min(x)-min(y)));$('count').textContent=rows.length+' results';$('results').replaceChildren(...rows.map(r=>card(r.name,r.items)));if(!rows.length)$('results').append(el('p','No matching products.'))}
function tab(m){mode=m;$('compare').classList.toggle('active',m==='compare');$('catalogue').classList.toggle('active',m==='catalogue');options($('filter'),m==='compare'?['All','Apple','Samsung','Xiaomi']:['All',...new Set(products.map(p=>p.website))]);options($('availability'),['All',...new Set(products.map(p=>p.availability))]);$('availability').hidden=m==='compare';render()}
for(const [label,value] of [['Product listings',products.length],['Retailers',new Set(products.map(p=>p.website)).size],['Candidate matches',matches.length]]){const n=el('div',null,'metric');n.append(el('small',label),el('strong',value));$('metrics').append(n)}$('compare').onclick=()=>tab('compare');$('catalogue').onclick=()=>tab('catalogue');for(const id of ['search','filter','availability','sort'])$(id).addEventListener('input',render);tab('compare');
</script></body></html>'''

if __name__ == '__main__':
    main()
