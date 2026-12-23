const T=['All assets','Strong','Neutral','Weak'];
function cubuklar(satir,esik){const d=el('div'),v=satir.map(x=>x.ortalama).concat(esik??0,0),a=Math.min(...v),b=Math.max(...v),ar=(b-a)||.01,X=x=>14+(x-a)/ar*70;
 T.forEach(g=>{const s=satir.find(x=>x.grup===g);if(!s)return;const r=el('div','cubuk'),y=el('div','yol'),i=el('i',g),o=el('span','',yuzde(s.ortalama)),z=el('u');i.style.left=Math.min(X(0),X(s.ortalama))+'%';i.style.width=Math.max(Math.abs(X(s.ortalama)-X(0)),.4)+'%';z.style.left=X(0)+'%';
  if(s.ortalama<0){o.style.right=100-X(s.ortalama)+'%'}else o.style.left=X(s.ortalama)+'%';y.append(i,z,o);if(esik!=null&&g==='Strong'){const e=el('s');e.style.left=X(esik)+'%';y.append(e)}r.append(el('div','',g),y);d.append(r)});return d}
function tablo(satir){const k=el('div','kaydir'),t=el('table'),h=el('tr');['Group','Scores','Rose','Average','Median'].forEach((x,i)=>h.append(el('th',i?'sag':'',x)));const b=el('tbody');T.forEach(g=>{const s=satir.find(x=>x.grup===g);if(!s)return;const r=el('tr');[g,s.adet.toLocaleString('en'),Math.round(100*s.yukselen)+'%',yuzde(s.ortalama),yuzde(s.ortanca)].forEach((x,i)=>r.append(el('td',i?'sag':'',x)));b.append(r)});const e=el('thead');e.append(h);t.append(e,b);k.append(t);return k}
(async()=>{const y=document.getElementById('karneler');let var_=0;
 for(const[ad,isim]of PIYASA){const v=await yukle(ad);if(!v)continue;var_++;const k=v.karne,s=el('section','pk'),iki=el('div','iki'),dl=el('dl'),sag=el('div');
  s.append(el('h2','',isim));for(const[a,b]of[['Did the ranking hold up?',k.siralama],['Did high scorers make money?',k.kazanc]]){const d=el('div');d.append(el('dt','',a),el('dd',b,b));dl.append(d)}
  sag.append(el('h3','','Average return over the 10 trading days after scoring'),cubuklar(k.satir,k.esik),el('p','not',`${tarih(k.donem[0])} to ${tarih(k.donem[1])}. Dashed line: the return needed to cover costs and interest (${yuzde(k.esik)}).`),tablo(k.satir));
  const c=el('div');c.style.marginTop='36px';c.append(el('h3','','Scores measured after publication'));
  if(v.canli.length)c.append(tablo(v.canli),el('p','not',`Days on record: ${v.kayitli_gun}. Neighboring days give similar results, so the first months are only an impression.`));
  else c.append(el('p','soluk',`Days on record: ${v.kayitli_gun}. The first results appear here 10 trading days after a score is recorded.`));
  sag.append(c);iki.append(dl,sag);s.append(iki);y.append(s)}
 if(!var_)y.append(el('p','','The track record appears after the first scoring run. Run bot.py on your computer.'))})();
