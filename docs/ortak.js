const PIYASA=[['bist','Borsa Istanbul'],['binance','Crypto'],['abd','US stocks']];
const el=(t,c,x)=>{const e=document.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e};
const yuzde=(x,b=1)=>(x>0?'+':x<0?'−':'')+Math.abs(100*x).toLocaleString('en',{minimumFractionDigits:b,maximumFractionDigits:b})+'%';
const tarih=g=>new Date(g+'T12:00:00Z').toLocaleDateString('en-US',{day:'numeric',month:'long',year:'numeric',timeZone:'UTC'});
const cetvel=x=>{const c=el('div','cetvel'),i=el('i',x.yon);i.style.left=x.puan+'%';c.append(i);return c};
const NS='http://www.w3.org/2000/svg';
function kivrim(x,en=110,boy=32){const s=document.createElementNS(NS,'svg'),p=document.createElementNS(NS,'polyline');s.setAttribute('viewBox',`0 0 ${en} ${boy}`);s.setAttribute('preserveAspectRatio','none');s.setAttribute('class','kiv');s.setAttribute('aria-hidden','true');
 p.setAttribute('points',x.map((y,i)=>`${(i*en/(x.length-1)).toFixed(1)},${(boy-3-y*(boy-6)/99).toFixed(1)}`).join(' '));s.append(p);return s}
/* Veri .js dosyası olarak yüklenir; site bilgisayarda çift tıklayınca da çalışır. */
const yukle=ad=>window.BP?.[ad]?Promise.resolve(BP[ad]):new Promise(r=>{const s=el('script');s.src=`veri/${ad}.js`;s.onload=()=>r(window.BP?.[ad]||null);s.onerror=()=>r(null);document.head.append(s)});
/* GitHub Pages adresinden proje bağlantısını çıkarır. */
{const h=location.hostname.match(/^(.+)\.github\.io$/),d=location.pathname.split('/')[1];document.querySelectorAll('[data-depo]').forEach(a=>{if(h){a.href=`https://github.com/${h[1]}/${d&&!d.endsWith('.html')?d:location.hostname}`;a.hidden=false}})}
