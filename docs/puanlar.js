const $=i=>document.getElementById(i),tv=$('nokta'),c=tv.getContext('2d'),az=x=>x.toLocaleLowerCase('tr');
let P=null,nok=[],secili=null,ust=null,n=40,oneriler=[],oi=-1,istek=0;
const RENK={Strong:'#ffd84d',Neutral:'#98a4f7',Weak:'#ff9d7d'};
const ara=(q,l)=>{q=q.trim();if(!q)return[];const a=az(q),b=q.toLowerCase(),t=x=>az(x.sembol).startsWith(a)||x.sembol.toLowerCase().startsWith(b)?0:az(x.isim).includes(a)||x.isim.toLowerCase().includes(b)?1:9;return l.map(x=>[t(x),x]).filter(x=>x[0]<9).sort((x,y)=>x[0]-y[0]||x[1].sembol.length-y[1].sembol.length).map(x=>x[1])};

function yerlestir(){
 const w=tv.clientWidth,h=tv.clientHeight,k=devicePixelRatio||1;tv.width=w*k;tv.height=h*k;c.setTransform(k,0,0,k,0,0);
 if(!P)return;const s=P.liste.map(x=>Math.abs(x.ay)).sort((a,b)=>a-b),u=Math.max(s[Math.floor(s.length*.97)]||0,.05);
 const sol=w<560?54:58,sag=12,al=34,yk=12,f=v=>Math.sign(v)*Math.sqrt(Math.min(Math.abs(v)/u,1));
 const X=p=>sol+p*(w-sol-sag)/100,Y=v=>yk+(1-f(v))/2*(h-al-yk);
 nok=P.liste.map(x=>({x:X(x.puan),y:Y(x.ay),v:x}));nok.e={X,Y,u,w,h,al,sol};ciz()}
function ciz(){
 const{X,Y,u,w,h,al,sol}=nok.e;c.clearRect(0,0,w,h);c.font='15px Schibsted,sans-serif';c.lineWidth=1;
 c.fillStyle='#1b289f';c.fillRect(X(30),0,X(70)-X(30),h-al);
 c.strokeStyle='#7884ea';c.beginPath();c.moveTo(sol,Y(0));c.lineTo(w,Y(0));c.stroke();
 c.fillStyle='#e3e7ff';c.textAlign='right';c.textBaseline='middle';for(const v of[u,u/4,0,-u/4,-u])c.fillText(v?yuzde(v,0):'0%',sol-10,Math.min(Math.max(Y(v),10),h-al-8));
 c.textBaseline='alphabetic';for(const p of[0,30,70,100]){c.textAlign=p==0?'left':p==100?'right':'center';c.fillText(p==0?'Score 0':p==100?'100':p,X(p),h-10)}
 const r=nok.length>900?2.6:nok.length>300?3.4:4.4,sec=secili||ust;
 for(const y of['Neutral','Weak','Strong']){c.fillStyle=RENK[y];c.globalAlpha=sec?.v&&secili?.v?.35:.85;for(const p of nok)if(p.v.yon===y){c.beginPath();c.arc(p.x,p.y,r,0,7);c.fill()}}
 c.globalAlpha=1;if(sec){c.fillStyle=RENK[sec.v.yon];c.strokeStyle='#fff';c.lineWidth=3;c.beginPath();c.arc(sec.x,sec.y,8,0,7);c.fill();c.stroke()}
 const i=$('ipucu');i.hidden=!sec;if(sec){i.replaceChildren(el('strong','',`${sec.v.sembol}, score ${Math.round(sec.v.puan)}`),el('div','',`Last 20 days ${yuzde(sec.v.ay)}`));i.style.left=Math.min(Math.max(sec.x,100),w-100)+'px';i.style.top=(sec.y<80?sec.y+92:sec.y)+'px'}}
const yakin=e=>{const b=tv.getBoundingClientRect(),x=e.clientX-b.left,y=e.clientY-b.top;let m=null,d=400;for(const p of nok){const q=(p.x-x)**2+(p.y-y)**2;if(q<d){d=q;m=p}}return m};
tv.onpointermove=e=>{if(!P)return;const y=yakin(e);if(y!==ust){ust=y;ciz()}};tv.onpointerleave=()=>{ust=null;if(P)ciz()};
tv.onclick=e=>{const y=P&&yakin(e);if(y)ac(y.v)};

function ac(x){
 const d=$('ayrinti'),h=el('header'),b=el('div'),k=el('button','kapat','×');k.setAttribute('aria-label','Close');k.onclick=()=>d.close();b.append(el('h2','',x.sembol));if(x.isim)b.append(el('p','soluk',x.isim));h.append(b,k);
 const u=el('ul');x.neden.split(', ').forEach(s=>u.append(el('li','',s[0].toUpperCase()+s.slice(1))));
 const kr=kivrim(x.cizgi,460,110);kr.classList.add(x.yon);
 d.replaceChildren(h,el('div','buyuk '+x.yon,Math.round(x.puan)),cetvel(x),el('p','',`${x.yon}. Ranked ${(P.liste.indexOf(x)+1).toLocaleString('en')} of ${P.liste.length.toLocaleString('en')} assets scored today.`),
  el('h3','','Last 40 days'),kr,el('p','',`${yuzde(x.ay)} over the last 20 trading days.`),el('h3','','What the price shows'),u);d.querySelectorAll('h3').forEach(e=>e.style.marginTop='20px');
 if(x.uyari)d.append(el('p','',`${x.uyari}. It may be hard to buy or sell at the price you want.`));
 d.append(el('p','not',P.karne.kazanc==='Yes'?'A high score does not guarantee a gain.':'In this market, high scorers have not made money after costs and interest.'));d.showModal()}
$('ayrinti').onclick=e=>{if(e.target===$('ayrinti'))$('ayrinti').close()};

function listele(){
 let l=P.liste;const y=$('yon').value,s=$('sira').value;if(y)l=l.filter(x=>x.yon===y);if($('likit').value)l=l.filter(x=>!x.uyari);
 if(s!=='puan')l=[...l].sort(s==='ters'?(a,b)=>a.puan-b.puan:s==='ay'?(a,b)=>b.ay-a.ay:(a,b)=>a.ay-b.ay);
 $('satirlar').replaceChildren(...l.slice(0,n).map(x=>{const r=el('tr'),v=el('td'),a=el('button','ad',x.sembol),p=el('td'),g=el('div','pn'),k=el('td','gizle '+x.yon);if(x.isim)a.append(el('small','',x.isim));v.append(a);g.append(el('b',x.yon,Math.round(x.puan)),cetvel(x));p.append(g);k.append(kivrim(x.cizgi));
  r.append(p,v,el('td','gizle '+x.yon,x.yon),k,el('td','sag',yuzde(x.ay)));r.onclick=()=>ac(x);return r}));
 $('dahaKutu').hidden=l.length<=n;$('daha').textContent=`Show ${Math.min(100,l.length-n)} more`;$('bulunan').textContent=l.length===P.liste.length?'':l.length?`${l.length.toLocaleString('en')} assets`:'No assets match these filters.'}
['yon','sira','likit'].forEach(i=>$(i).onchange=()=>{n=40;listele()});$('daha').onclick=()=>{n+=100;listele()};

async function sec(ad){
 const no=++istek;[...$('sekme').children].forEach(b=>b.setAttribute('aria-pressed',b.dataset.a===ad));const v=await yukle(ad);if(no!==istek)return;
 P=v;secili=ust=null;n=40;$('ara').value='';oner([]);for(const i of['harita','lejant','hukum','puanlar'])$(i).hidden=!v;$('bos').hidden=!!v;$('ara').disabled=!v;if(!v)return;
 try{history.replaceState(null,'','#'+ad)}catch{}
 $('adet').textContent=`${v.liste.length.toLocaleString('en')} assets scored at the ${tarih(v.gun)} close.`+(v.piyasa?'':' The overall market is trending down, so scores are reduced and nothing rates as strong today.');
 for(const[i,k]of[['h1','siralama'],['h2','kazanc']]){$(i).textContent=v.karne[k];$(i).className=v.karne[k]}
 $('h3').textContent=v.karne.kazanc==='Yes'?'High scorers came out ahead in the past, even after costs and interest. That does not mean they will again.':v.karne.siralama==='Yes'?'Scores separated better from worse, but high scorers still did not earn enough.':'There is not enough evidence that scores predict returns. Do not use this list to make decisions.';
 $('liste').setAttribute('aria-label',v.baslik+' scores');tv.setAttribute('aria-label',`${v.baslik}: score and 20-day change for ${v.liste.length} assets. The table below has the same data.`);yerlestir();listele()}

function oner(l){oneriler=l.slice(0,6);oi=-1;const o=$('oneri');o.hidden=!oneriler.length;$('ara').setAttribute('aria-expanded',!o.hidden);
 o.replaceChildren(...oneriler.map((x,i)=>{const e=el('li');e.id='o'+i;e.setAttribute('role','option');e.append(el('b','',x.sembol),el('span','',x.isim),el('strong','',Math.round(x.puan)));e.onmousedown=v=>{v.preventDefault();bul(x)};return e}))}
function isaret(x){secili=x?nok.find(p=>p.v===x):null;ciz()}
function bul(x){$('ara').value=x.sembol;oner([]);isaret(x);ac(x)}
$('ara').oninput=e=>{const l=ara(e.target.value,P.liste);oner(l);isaret(l[0])};$('ara').onblur=()=>oner([]);
$('ara').onkeydown=e=>{if(e.key==='Escape')return oner([]);if(e.key==='Enter'){e.preventDefault();const x=oneriler[Math.max(oi,0)]||ara(e.target.value,P.liste)[0];if(x)bul(x);return}
 if(!oneriler.length||!['ArrowDown','ArrowUp'].includes(e.key))return;e.preventDefault();oi=(oi+(e.key==='ArrowDown'?1:-1)+oneriler.length)%oneriler.length;[...$('oneri').children].forEach((c,i)=>c.setAttribute('aria-selected',i===oi));e.target.setAttribute('aria-activedescendant','o'+oi);isaret(oneriler[oi])};
PIYASA.forEach(([a,b])=>{const d=el('button','',b);d.dataset.a=a;d.onclick=()=>sec(a);$('sekme').append(d)});
new ResizeObserver(()=>{if(P)yerlestir()}).observe(tv);document.fonts?.ready.then(()=>P&&ciz());
(async()=>{const h=location.hash.slice(1);if(PIYASA.some(x=>x[0]===h))return sec(h);for(const[a]of PIYASA)if(await yukle(a))return sec(a);sec('bist')})();
