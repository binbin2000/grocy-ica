PAGE = """<!doctype html><html lang="sv"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Mat &amp; inköp</title>
<style>
:root{color-scheme:light dark;--accent:#11634f;--surface:#fff;--line:#d6e4dd}
body{margin:auto;max-width:60rem;padding:clamp(1rem,4vw,3rem);background:#f3f6f3;color:#19352e;font:16px/1.5 system-ui}
@media(prefers-color-scheme:dark){body{background:#10231f;color:#eef8f3;--surface:#1a332e;--line:#426057;--accent:#217860}}
header,section,article{border-radius:1rem;padding:1.2rem;margin-bottom:1rem;background:var(--surface)}
header{background:#124d41;color:white}h1,h2,p{margin:0 0 .45rem}h2{font-size:1.15rem}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(9rem,1fr));gap:.75rem}
strong{font-size:1.45rem;display:block}button,input{font:inherit;padding:.65rem;border:1px solid var(--line);border-radius:.6rem;max-width:100%;box-sizing:border-box;margin:.2rem 0}
button{background:var(--accent);color:white;cursor:pointer}button:disabled{opacity:.55}
pre{white-space:pre-wrap;overflow-wrap:anywhere}output{display:block;margin:.6rem 0}

.grid{grid-template-columns:repeat(3,minmax(0,1fr));gap:.45rem}
article{padding:.75rem .45rem;font-size:clamp(.75rem,3vw,1rem);text-align:center;overflow-wrap:anywhere}
article strong{font-size:clamp(.95rem,4vw,1.5rem);margin-top:.25rem}
nav{display:flex;gap:.3rem;flex-wrap:wrap;margin-bottom:.75rem}
nav button{flex:1;background:var(--surface);color:inherit;font-weight:600;font-size:.9rem}
nav [aria-pressed=true]{background:var(--accent);color:white}
select,input:not([type=file]){display:block;width:100%;padding:.7rem;border-radius:.6rem;font:inherit;box-sizing:border-box;margin:.35rem 0 .75rem}
summary{cursor:pointer;font-weight:600;padding:.5rem 0}
details,.row{border-bottom:1px solid var(--line);padding:.6rem 0;overflow-wrap:anywhere}
#clear{background:transparent;color:inherit}
#controls,#reports,#products{padding:1rem}
@media(max-width:420px){body{padding:.7rem}nav button{font-size:.8rem;padding:.65rem .35rem}header h1{font-size:1.55rem}header p{font-size:.85rem}}
</style>
<header>GROCY-ICA · BETA 4<h1>Mat &amp; inköp</h1><p id="period">Inköpshistorik</p><b id="mode" hidden>Demoläge · Separat historik · Ingen extern anslutning</b></header>
<div class="grid"><article>Köp<strong id="orders">–</strong></article>
<article>Varuvärde<strong id="net">–</strong></article>
<article>Att granska<strong id="reviews">–</strong></article></div>
<nav><button id="shopTab" hidden>Inköp</button><button id="importTab" aria-pressed="true">Import</button><button data-view="receipts">Kvitton</button><button id="productTab">Produkter</button><button data-view="imports">Granska</button></nav>
<section id="shop" hidden><h2>Familjens inköpslista</h2>
<p>Delad lokal lista. Grocys inköpslista påverkas inte.</p>
<form id="newItem"><label>Vara<input id="itemName" maxlength="120" required list="choices"></label>
<datalist id="choices"><option>Mellanmjölk 1,5 L</option><option>Smör 500 g</option><option>Vispgrädde 3 dl</option></datalist>
<label>Antal förpackningar<input id="itemCount" type="number" min="1" max="999" required value="1"></label>
<button>Lägg till</button></form>
<output id="shopMessage" aria-live="polite"></output><div id="shoppingRows"></div>
<div id="demoShop" hidden>
<h2>Veckoförslag · Exempel</h2><p>12 liter mjölk per vecka i 12 fiktiva veckor. Buffert 1,5 l, hemma 3 l. Förpackning 1,5 l.</p>
<button id="milk">Förbered förslag</button>
<h2>Prova ICA lokalt</h2>
<p>Inget skickas till ICA. Testkorgen känner igen Mellanmjölk 1,5 L, Smör 500 g och Vispgrädde 3 dl. Listan kan även ta emot fritext.</p>
<button id="listPreview">Förhandsgranska lista</button>
<button id="cartPreview">Förhandsgranska varukorg</button>
<div id="transfer"></div>
<h2>Simulerad mottagning</h2><p>Bekräfta bara de förpackningar som kommit fram. Detta påverkar enbart demolagret.</p>
<div id="arrival"></div><div id="stock"></div></div></section>
<section id="controls" hidden><h2>Importera historik</h2>
<div id="tour" hidden><p>Prova fem kvittorader för 99 kr. Två rader har samma EAN, så fyra kopplingar räcker.</p>
<button id="example">Läs in testkvittot på 99 kr</button></div>
<p>Endast det syntetiska testformatet stöds. Historik påverkar aldrig lagersaldot.</p>
<details><summary>Testa med fiktiva kvitton</summary>
<p>Ladda ner en fil och välj den nedan. Använd samma dags filer. Testköpen sparas i betans historik.</p>
<ol><li><a href="./examples/receipt.eml" download>Kvitto</a> · 50 kr, även efter upprepad import.</li>
<li><a href="./examples/correction.eml" download>Rättelse</a> · ersätter köpet med 52 kr.</li>
<li><a href="./examples/review.eml" download>Felaktig summa</a> · kräver granskning.</li></ol>
<p><a href="./examples/aliases.eml" download>Extra test för produktkopplingar</a> · 99 kr. Fem rader med olika namn, två EAN och två textalias.</p></details>
<label>Välj ett testmejl <input id="mail" type="file" accept=".eml"></label><br>
<button id="preview">Förhandsgranska fil</button>
<button id="save" disabled>Importera fil</button>
<button id="imap" hidden>Förhandsgranska IMAP</button>
<button id="sync" hidden disabled>Importera från IMAP</button>

<output id="result" aria-live="polite"></output>
<button id="clear">Rensa testkvitton</button></section>
<section id="products" hidden><h2>Produkter</h2>
<p id="guide" hidden>Välj Mjölk › Mellanmjölk för alla fyra kopplingarna. Ange 1,5 liter för EAN som slutar på 011 och 1 liter för den andra koden och båda textaliasen. Jämför sedan priserna.</p>
<p id="setup">Vill du öva utan Grocy? Aktivera demo_mode i appens inställningar och starta om. För extern anslutning, ange Grocys HTTPS-adress och API-nyckel i appens inställningar och starta om.</p>
<button id="load">Hämta Grocy-produkter</button>
<output id="connection" aria-live="polite"></output>
<div id="mapping" hidden>
<label>Vara från kvitto<select id="source"></select></label>
<label>Sök i Grocy<input id="search" type="search" placeholder="Sök på produktnamn"></label>
<p>Flera kvittotexter eller EAN kan kopplas till samma produkt. Utan EAN gäller kopplingen exakt text, butik och enhet. Välj den mest specifika produkten. Huvudprodukter med underprodukter visas som grupper.</p>
<label>Grocy-produkt<select id="target"></select></label>
<label id="conversion" for="factor">Omräkningsfaktor</label>
<input id="factor" inputmode="decimal" placeholder="Exempelvis 1,5">
<button id="link">Spara koppling lokalt</button>
<output id="saved" aria-live="polite"></output></div>
<button data-view="mappings">Visa kopplingar</button>
<button data-view="prices">Jämför priser</button></section>
<section id="reports" hidden><h2 id="title"></h2>
<div id="rows" aria-live="polite"></div>
<button data-view="suggestions">Förslag</button><button data-view="operations">Åtgärder</button></section>
<script>
const el=id=>document.getElementById(id);
async function api(path,body){
 const r=await fetch('./api/v1/'+path,body?{method:'POST',headers:{'X-Grocy-ICA':'1','X-Grocy-Mode':overview?.demo?'demo':'normal','Content-Type':'application/octet-stream'},body}:{});
 if(!r.ok)throw Error('Kontrollera inställningarna och försök igen.');
 return r.json()
}
let overview;
async function refresh(){
 const s=await api('overview');
 el('orders').textContent=s.orders;
 el('net').textContent=(s.net/100).toLocaleString('sv-SE',{style:'currency',currency:'SEK'});
 el('reviews').textContent=s.reviews;
 el('period').textContent=s.start+' – '+s.end+' · Slutliga köp';
 if(overview&&overview.demo!==s.demo){location.reload();return}
 overview=s;el('shopTab').hidden=!s.ha;
 el('mode').hidden=el('tour').hidden=el('guide').hidden=!s.demo;
 el('load').textContent=s.demo?'Visa demoprodukter':'Hämta Grocy-produkter';
 el('importTab').hidden=!s.ha;
 if(!s.ha&&el('importTab').getAttribute('aria-pressed')==='true')document.querySelector('[data-view=receipts]').click();
 else el('controls').hidden=el('importTab').getAttribute('aria-pressed')!=='true';
 el('imap').hidden=el('sync').hidden=!s.imap;
 el('load').hidden=!s.grocy;el('setup').hidden=s.grocy
}
el('example').onclick=async()=>{
 const button=el('example');button.disabled=true;
 try{
 const res=await fetch('./examples/aliases.eml');
 if(!res.ok)throw Error('Kunde inte läsa exemplet.');
 const raw=await res.blob();
 const preview=await api('preview',raw);
 if(!preview.new||!confirm('Spara testkvittot på 99 kr i demohistoriken?'))return;
 const result=await api('save',raw);
 el('result').textContent=result.new?'Testkvittot är sparat. Öppna Produkter och välj Visa demoprodukter.':'Kvittot finns redan i demohistoriken.';
 await refresh()
 }catch(e){el('result').textContent=e.message}
 finally{button.disabled=false}
};
el('mail').onchange=()=>el('save').disabled=true;
for(const id of ['preview','save','imap','sync'])el(id).onclick=async()=>{
 const local=['preview','save'].includes(id),file=el('mail').files[0];
 if(local&&!file)return el('result').textContent='Välj en fil först.';
 if(['save','sync'].includes(id)&&!confirm('Spara köpen i lokal historik?'))return;
 el('result').textContent='Arbetar…';
 el('save').disabled=el('sync').disabled=true;
 try{
 const r=await api(id,local?file:'1');
 el('result').textContent=
 'Behandlade: '+r.count+' · Att granska: '+r.review+' · Utanför perioden: '+r.outside+' · Nya versioner: '+r.new;
 if(id==='preview'&&file===el('mail').files[0]&&(r.new||r.review))el('save').disabled=false;
 if(id==='imap'&&r.new)el('sync').disabled=false;
 await refresh()
 }catch(e){el('result').textContent=e.message}
};
function show(panel,tab){
 for(const id of ['controls','reports','products','shop'])el(id).hidden=id!==panel;
 for(const b of document.querySelectorAll('nav button'))b.setAttribute('aria-pressed',String(b===tab))
}
el('importTab').onclick=()=>show('controls',el('importTab'));
el('productTab').onclick=()=>show('products',el('productTab'));
const money=n=>(Number(n)/100).toLocaleString('sv-SE',{style:'currency',currency:'SEK'});
const reasons={ean:'Ogiltig EAN-kod',totals:'Beloppen stämmer inte',subject:'Okänd ämnesrad',layout:'Okänt kvittoformat',reference:'Ordernummer saknas eller är otydligt',sender:'Avsändaren avviker',invalid:'Uppgifter saknas eller är ogiltiga',lines:'Varurader saknas',line:'Ogiltig varurad',body:'Mejltext saknas','conflicting-final':'Olika slutkvitton för samma köp'};
function add(parent,tag,text){
 const node=document.createElement(tag);node.textContent=text;parent.append(node);return node
}
function render(view,r,out){
 if(view==='receipts'){
 const box=add(out,'details','');
 add(box,'summary',r.day+' · '+(r.kind==='correction'?'Rättelse':'Kvitto')+' · '+money(r.net));
 add(box,'p','Butik '+r.store+' · Order '+r.ref);
 for(const l of r.lines){
 add(box,'b',l.name+(l.ean?' · EAN '+l.ean:''));
 add(box,'p',l.source+' '+l.unit+' × '+money(l.price)+' − '+money(l.discount)+' rabatt = '+money(l.net))
 }
 add(box,'p','Avgift '+money(r.fee)+' · Totalt '+money(r.total));
 add(box,'p','Bonus '+money(r.bonus)+' · Att betala '+money(r.due));
 return
 }
 const row=add(out,'div','');row.className='row';
 if(view==='imports')row.textContent=(reasons[r.outcome.split(':')[1]]||'Behöver granskas')+' · '+r.antal+' st';
 if(view==='mappings')row.textContent=r.name+(r.ean?' · '+r.ean:' · Textalias')+' → '+(catalog[r.product]?.name||'Grocy #'+r.product)+' · '+r.factor+' '+r.unit+' per '+r.source+' · Version '+r.id;
 if(view==='prices')row.textContent=r.day+' · '+(r.review?r.review+' saknar koppling':(catalog[r.product]?.name||'Grocy #'+r.product)+' · '+money(r.ore_per_unit)+'/'+r.unit);
 if(view==='suggestions'){const f=JSON.parse(r.body);row.textContent='Produkt '+f.product+' · '+(r.packs??f.packs??'–')+' förpackningar'}
 if(view==='operations')row.textContent='Åtgärd '+r.rowid+' · '+({pending:'Väntar',applied:'Genomförd',uncertain:'Osäker',failed:'Misslyckad',reversed:'Återställd'}[r.state]||'Granska')
}
for(const b of document.querySelectorAll('[data-view]'))b.onclick=async()=>{
 const out=el('rows'),view=b.dataset.view;
 show('reports',b);el('title').textContent=b.textContent;out.textContent='Hämtar…';
 try{const rows=await api(view);if(el('title').textContent!==b.textContent)return;
 out.textContent=rows.length?'':'Inga uppgifter ännu.';
 for(const r of rows)render(view,r,out)}
 catch(e){out.textContent='Kunde inte läsa uppgifterna.'}
};
el('clear').onclick=async()=>{
 if(!confirm('Radera appens egna lokala testkvitton och tillhörande testavvikelser? Produktkopplingar behålls.'))return;
 try{const r=await api('clear-demo','clear-demo');el('result').textContent='Borttagna testköp: '+r.removed;
 el('mapping').hidden=true;el('save').disabled=true;await refresh()}catch(e){el('result').textContent=e.message}
};
let catalog={},sources=[];
function resetFactor(){
 const item=catalog[el('target').value],src=sources[el('source').value];
 el('conversion').textContent=item&&src?'Antal '+item.unit+' per '+src.source:'Omräkningsfaktor';
 el('factor').value='';el('saved').textContent='';
}
function filter(){
 const q=el('search').value.toLowerCase();
 el('target').replaceChildren(new Option('Välj produkt',''));
 for(const [id,p] of Object.entries(catalog).sort((a,b)=>a[1].name.localeCompare(b[1].name,'sv')))if(p.name.toLowerCase().includes(q)){
 const option=new Option(p.name+(p.group?' · Grupp':' · '+p.unit+' (#'+id+')'),id);
 option.disabled=p.group;el('target').add(option)
 }
 resetFactor()
}
el('search').oninput=filter;el('target').onchange=el('source').onchange=resetFactor;
el('load').onclick=async()=>{
 el('mapping').hidden=true;el('connection').textContent='Ansluter…';
 try{
 catalog=await api('catalog','1');
 const receipts=await api('receipts');
 const distinct=new Map();
 for(const r of receipts)if(r.store===overview.store)for(const l of r.lines)
 distinct.set(JSON.stringify([l.ean||l.name,l.unit,!!l.ean]),{name:l.name,source:l.unit,ean:l.ean});
 sources=Array.from(distinct.values());
 el('source').replaceChildren(new Option('Välj kvittovara',''));
 sources.forEach((s,i)=>el('source').add(new Option(s.name+' · '+s.source+(s.ean?' · '+s.ean:' · Textalias'),i)));
 el('search').value='';filter();
 el('connection').textContent=(overview.demo?'Lokalt demoregister · ':'Ansluten · ')+Object.values(catalog).filter(p=>!p.group).length+' produkter'+(sources.length?'':' · Importera ett kvitto för att koppla varor.');
 el('mapping').hidden=false
 }catch(e){el('connection').textContent='Kunde inte läsa Grocy. Kontrollera HTTPS-adress, certifikat och API-nyckel.'}
};
el('link').onclick=async()=>{
 const product=el('target').value,expected=catalog[product],src=sources[el('source').value],factor=el('factor').value.trim();
 if(!src||!expected||!(Number(factor.replace(',','.'))>0))return el('saved').textContent='Välj båda produkterna och ange en positiv faktor.';
 const prior=(await api('mappings')).reverse().find(m=>m.store===overview.store&&m.source===src.source&&(src.ean?m.ean===src.ean:!m.ean&&m.name===src.name));
 const warning=prior?'Ersätt kopplingen till Grocy #'+prior.product+' ('+prior.factor+' '+prior.unit+') för hela historiken? ':'';
 if(!confirm(warning+src.name+(src.ean?' · EAN '+src.ean:' · Textalias')+' → '+expected.name+' · '+factor+' '+expected.unit+' per '+src.source+'?'))return;
 el('link').disabled=true;
 try{await api('map',JSON.stringify({...src,product,expected,factor}));el('saved').textContent='Kopplingen sparades. Lagersaldot är oförändrat.'}
 catch(e){el('saved').textContent='Kontrollera enheter och faktor. Hämta sedan produktlistan igen.'}
 finally{el('link').disabled=false}
};
const post=(route,data)=>api(route,JSON.stringify(data));
const simulate=data=>post('simulate',data);
function guard(fn){return async e=>{
 e?.preventDefault();
 el('shopMessage').textContent='';
 try{await fn()}catch(err){el('shopMessage').textContent='Kunde inte uppdatera. Öppna Inköp igen och kontrollera listan.'}
}}
async function renderShopping(){
 const state=await api('shopping'),rows=el('shoppingRows');
 rows.replaceChildren();el('transfer').replaceChildren();
 for(const row of state.items){
 const line=add(rows,'div','');line.className='row';
 add(line,'span',(row.done?'✓ ':'')+row.count+' × '+row.name+' ');
 add(line,'button',row.done?'Ångra':'Klar').onclick=guard(async()=>{
 await post('shopping',{...row,action:'update',done:!row.done});await renderShopping()
 })
 }
 if(!state.items.length)rows.textContent='Listan är tom.';
 el('demoShop').hidden=!state.demo;
 if(!state.demo)return;
 el('milk').textContent=state.demo.listed+' på listan · Förbered '+state.demo.packs+' till';
 el('milk').disabled=!state.demo.packs;
 el('milk').onclick=()=>{el('itemName').value='Mellanmjölk 1,5 L';el('itemCount').value=state.demo.packs;el('itemCount').focus()};
 const received=await simulate({action:'state'}),arrival=el('arrival'),counts={};
 arrival.replaceChildren();el('stock').replaceChildren();
 for(const [code,n] of Object.entries(received.cart)){
 const label=add(arrival,'label',received.products[code]+' · högst '+n);
 const input=counts[code]=add(label,'input','');input.type='number';input.min=0;input.max=n;input.value=0
 }
 if(Object.keys(counts).length)add(arrival,'button','Bekräfta demoleverans').onclick=guard(async()=>{
 const amounts=Object.fromEntries(Object.entries(counts).map(([k,v])=>[k,Number(v.value)]));
 if(!Object.values(amounts).some(n=>n>0)||!confirm('Registrera angivna mängder i demolagret?'))return;
 await simulate({action:'receive',expected:received.cart,received:amounts});await renderShopping()
 });else arrival.textContent='Inget i testkorgen.';
 for(const [key,n] of Object.entries(received.stock))add(el('stock'),'p','Demolager: '+n+' × '+received.products[key])
}
el('shopTab').onclick=guard(async()=>{show('shop',el('shopTab'));await renderShopping()});
el('newItem').onsubmit=guard(async()=>{
 await post('shopping',{action:'add',name:el('itemName').value,count:Number(el('itemCount').value)});
 el('newItem').reset();await renderShopping()
});
for(const target of ['list','cart'])el(target+'Preview').onclick=guard(async()=>{
 const box=el('transfer');box.replaceChildren();
 let p;
 try{p=await simulate({target,action:'preview'})}catch(e){box.textContent='Kontrollera att det finns öppna rader och att alla varor stöds av valt mål.';return}
 add(box,'b',target==='cart'?'Testkorg':'Testlista');
 for(const [name,n] of Object.entries(p.delta))add(box,'p','+ '+n+' × '+name);
 if(!Object.keys(p.delta).length){add(box,'p','Inget att lägga till.');return}
 add(box,'button','Godkänn simulering').onclick=guard(async()=>{
 const result=await simulate({target,action:'apply',pid:p.pid});
 await renderShopping();el('transfer').textContent=result.status==='applied'?'Simuleringen är klar.':'Kontrollera åtgärdsloggen.'
 })
});
refresh().catch(()=>el('period').textContent='Kunde inte läsa historiken.')
</script></html>"""
