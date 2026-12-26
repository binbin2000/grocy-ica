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
</style>
<header>GROCY-ICA<h1>Mat &amp; inköp</h1><p id="period">Inköpshistorik</p></header>
<div class="grid"><article>Beställningar<strong id="orders">–</strong></article>
<article>Varuvärde<strong id="net">–</strong></article>
<article>Att granska<strong id="reviews">–</strong></article></div>
<section id="controls" hidden><h2>Importera historik</h2>
<p>Endast det syntetiska testformatet stöds. Historik påverkar aldrig lagersaldot.</p>
<details><summary>Testa med fiktiva kvitton</summary>
<p>Ladda ner en fil och välj den nedan. Använd samma dags filer. Testköpen sparas i betans historik.</p>
<ol><li><a href="./examples/receipt.eml" download>Kvitto</a> · 50 kr, även efter upprepad import.</li>
<li><a href="./examples/correction.eml" download>Rättelse</a> · ersätter köpet med 52 kr.</li>
<li><a href="./examples/review.eml" download>Felaktig summa</a> · kräver granskning.</li></ol></details>
<label>Välj ett testmejl <input id="mail" type="file" accept=".eml"></label><br>
<button id="preview">Förhandsgranska fil</button>
<button id="save" disabled>Importera fil</button>
<button id="imap" hidden>Förhandsgranska IMAP</button>
<button id="sync" hidden disabled>Importera från IMAP</button>
<button id="grocy" hidden>Kontrollera Grocy</button>
<output id="result" aria-live="polite"></output></section>
<section><h2>Granska uppgifter</h2>
<button data-view="imports">Importavvikelser</button>
<button data-view="mappings">Produktkopplingar</button>
<button data-view="prices">Priser i öre</button>
<button data-view="suggestions">Förslag</button>
<button data-view="operations">Åtgärder</button>
<pre></pre></section>
<script>
const el=id=>document.getElementById(id);
async function api(path,body){
 const r=await fetch('./api/v1/'+path,body?{method:'POST',headers:{'X-Grocy-ICA':'1','Content-Type':'application/octet-stream'},body}:{});
 if(!r.ok)throw Error('Kontrollera inställningarna och försök igen.');
 return r.json()
}
async function refresh(){
 const s=await api('overview');
 el('orders').textContent=s.orders;
 el('net').textContent=(s.net/100).toLocaleString('sv-SE',{style:'currency',currency:'SEK'});
 el('reviews').textContent=s.reviews;
 el('period').textContent=s.start+' – '+s.end+' · Slutliga köp';
 el('controls').hidden=!s.ha;
 el('imap').hidden=el('sync').hidden=!s.imap;
 el('grocy').hidden=!s.grocy
}
el('mail').onchange=()=>el('save').disabled=true;
for(const id of ['preview','save','imap','sync','grocy'])el(id).onclick=async()=>{
 const local=['preview','save'].includes(id),file=el('mail').files[0];
 if(local&&!file)return el('result').textContent='Välj en fil först.';
 if(['save','sync'].includes(id)&&!confirm('Spara köpen i lokal historik?'))return;
 el('result').textContent='Arbetar…';
 el('save').disabled=el('sync').disabled=true;
 try{
 const r=await api(id,local?file:'1');
 el('result').textContent=id==='grocy'?'Grocy svarar. Produkter: '+r.products:
 'Behandlade: '+r.count+' · Att granska: '+r.review+' · Utanför perioden: '+r.outside+' · Nya versioner: '+r.new;
 if(id==='preview'&&file===el('mail').files[0]&&(r.new||r.review))el('save').disabled=false;
 if(id==='imap'&&r.new)el('sync').disabled=false;
 await refresh()
 }catch(e){el('result').textContent=e.message}
};
for(const b of document.querySelectorAll('[data-view]'))b.onclick=async()=>{
 const out=document.querySelector('pre');
 try{const rows=await api(b.dataset.view);out.textContent=rows.length?JSON.stringify(rows,null,2):'Inga uppgifter ännu.'}
 catch(e){out.textContent=e.message}
};
refresh().catch(()=>document.querySelector('pre').textContent='Kunde inte läsa historiken.')
</script></html>"""
