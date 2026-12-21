(()=>{
'use strict';
const root=document.documentElement, MODE=root.dataset.mode==='static'?'static':'local';
const $=id=>document.getElementById(id);
const TOKEN=(document.querySelector('meta[name="on-numara-token"]')||{}).content||'';
const VERIFIED=['OFFICIAL_VERIFIED','CROSS_VERIFIED','VERIFIED'];
const VALID_STATUSES=['SINGLE_SOURCE','PENDING_VERIFICATION',...VERIFIED];
const STATUS_TR={SINGLE_SOURCE:'Tek kaynak',PENDING_VERIFICATION:'Doğrulama bekliyor',CONFLICTED:'Çelişkili',OFFICIAL_VERIFIED:'Resmî doğrulanmış',CROSS_VERIFIED:'Çapraz doğrulanmış',VERIFIED:'Doğrulanmış'};
const SOURCE_HOSTS=['www.lotobak.com.tr','lotobak.com.tr','www.lotobil.com','lotobil.com','www.millipiyangoonline.com','millipiyangoonline.com','www.mpi.gov.tr','sonucu.gen.tr'];
const PRIZE_TIERS=[0,6,7,8,9,10];
const EXPECTED=22/80;
const nf=new Intl.NumberFormat('tr-TR');
const PAGE=25;
let firstRenderDone=false, state=null, sortKey='n', sortDir=1, page=0, selectedNumber=null, simResult=[], scopeTouched=false, offlineCopy=false;

/* ---------- helpers ---------- */
const el=(tag,txt,cls)=>{const e=document.createElement(tag);if(txt!=null)e.textContent=String(txt);if(cls)e.className=cls;return e};
const today=()=>new Date().toLocaleDateString('sv-SE',{timeZone:'Europe/Istanbul'});
const validDay=d=>typeof d==='string'&&/^\d{4}-\d{2}-\d{2}$/.test(d)&&Number.isFinite(Date.parse(d))&&new Date(d).toISOString().slice(0,10)===d;
function pct(p){ if(p==null||!Number.isFinite(p))return '—'; if(p===0)return '%0'; const a=Math.abs(p*100); const d=a>=10?1:a>=1?2:a>=0.01?4:6; return '%'+(p*100).toLocaleString('tr-TR',{minimumFractionDigits:Math.min(d,1),maximumFractionDigits:d}); }
function odds(p){ if(!p||!Number.isFinite(p))return '—'; const n=1/p; return '1 / '+(n<10?n.toLocaleString('tr-TR',{maximumFractionDigits:2}):nf.format(Math.round(n))); }
function num(x,d=2){ return x==null||!Number.isFinite(x)?'—':x.toLocaleString('tr-TR',{minimumFractionDigits:0,maximumFractionDigits:d}); }
function utc(d){ const [y,m,dd]=d.split('-').map(Number); return new Date(Date.UTC(y,m-1,dd)); }
function addDays(d,n){ const x=utc(d); x.setUTCDate(x.getUTCDate()+n); return x.toISOString().slice(0,10); }
function longDate(d){ return validDay(d)?utc(d).toLocaleDateString('tr-TR',{timeZone:'UTC',day:'numeric',month:'long',year:'numeric',weekday:'long'}):(d||'—'); }
function shortDate(d){ return validDay(d)?utc(d).toLocaleDateString('tr-TR',{timeZone:'UTC',day:'2-digit',month:'2-digit',year:'numeric'}):(d||'—'); }
function badge(status){ const b=el('span',STATUS_TR[status]||status||'Bilinmiyor','badge st-'+(status||'x')); if(status)b.title=status; return b; }
function ball(n,cls){ return el('span',n,'ball'+(cls?' '+cls:'')); }
function metric(label,value,note){ const e=el('div',null,'metric'); e.append(el('span',label),el('b',value)); if(note)e.append(el('em',note)); return e; }
function safeSource(u){ try{ const url=new URL(String(u)); if(url.protocol==='https:'&&SOURCE_HOSTS.includes(url.hostname))return url; }catch(e){} return null; }
function sourceNodes(list){ const frag=document.createDocumentFragment(); (list||[]).forEach((s,i)=>{ if(i)frag.append(' · '); const u=safeSource(s); if(u){ const a=el('a',u.hostname.replace(/^www\./,'')); a.href=u.href; a.rel='noopener noreferrer'; a.target='_blank'; frag.append(a);} else frag.append(el('span',String(s))); }); if(!(list||[]).length)frag.append('Bilinmiyor'); return frag; }
function cell(v){ const td=el('td'); if(v&&typeof v==='object'&&v.nodeType)td.append(v); else if(v&&typeof v==='object'&&'v' in v){ td.textContent=v.v==null?'—':v.v; if(v.c)td.className=v.c; } else td.textContent=v==null?'—':v; return td; }
function rowsOf(tbody,values){ tbody.replaceChildren(...values.map(a=>{ const t=el('tr'); a.forEach(v=>t.append(cell(v))); return t; })); }
function setMsg(id,text,kind){ const m=$(id); if(!m)return; m.textContent=text||''; m.classList.remove('error','ok'); if(kind)m.classList.add(kind); }
function download(name,text,type){ const blob=new Blob([text],{type}); const a=el('a'); a.href=URL.createObjectURL(blob); a.download=name; document.body.append(a); a.click(); setTimeout(()=>{URL.revokeObjectURL(a.href);a.remove()},500); }
function csvCell(v){ let s=String(v??''); if(/^[\s\u0000-\u001f]*[=+\-@]/.test(s))s="'"+s; return /[;"\r\n]/.test(s)?'"'+s.replace(/"/g,'""')+'"':s; }
function csvText(rows){ return '\ufeff'+rows.map(row=>row.map(csvCell).join(';')).join('\r\n')+'\r\n'; }
function toCSV(rows){ return csvText([['tarih','cekilis','sayilar','durum','kaynaklar','lisans_atfi'],...rows.map(r=>{ const src=(r.sources||[]).join(' '); const attribution=/lotobak/i.test(src)?'Kaynak: Lotobak (lotobak.com.tr) · Resmi veri: Milli Piyango Online (Sisal Şans) · CC BY 4.0 · https://www.lotobak.com.tr/veri/':'Kaynak ve lisans koşullarını kontrol edin'; return [r.day,r.number??'',(r.numbers||[]).join(' '),r.status,src,attribution]; })]); }
function parseNumberList(value){ const raw=String(value??'').trim(); if(!raw)return {numbers:[],invalid:false}; const tokens=raw.split(/[\s,;]+/).filter(Boolean); if(tokens.some(x=>!/^\d+$/.test(x)))return {numbers:[],invalid:true}; return {numbers:tokens.map(Number),invalid:false}; }
function parseIntegerField(id,label){ const raw=String($(id).value??'').trim(); if(!/^\d+$/.test(raw))throw new Error(label+' tam sayı olmalı.'); const n=Number(raw); if(!Number.isSafeInteger(n))throw new Error(label+' geçerli bir tam sayı olmalı.'); return n; }
function isValidDraw(r,t){ return r&&validDay(r.day)&&r.day<=t&&VALID_STATUSES.includes(r.status)&&Array.isArray(r.numbers)&&r.numbers.length===22&&new Set(r.numbers).size===22&&r.numbers.every(n=>Number.isInteger(n)&&n>=1&&n<=80); }
let validCache=null;
function validDraws(){ if(!validCache){ const t=today(); validCache=(state.draws||[]).filter(r=>isValidDraw(r,t)).sort((a,b)=>a.day.localeCompare(b.day)); } return validCache; }
function nextNominal(fromDay){ let d=fromDay; for(let i=0;i<8;i++){ const w=utc(d).getUTCDay(); if(w===1||w===5)return d; d=addDays(d,1); } return null; }
function hexRGB(v){ const m=String(v).trim().match(/^#([0-9a-f]{6})$/i); return m?[0,2,4].map(i=>parseInt(m[1].slice(i,i+2),16)):null; }
function lum(c){ const f=x=>{ x/=255; return x<=0.03928?x/12.92:Math.pow((x+0.055)/1.055,2.4); }; return 0.2126*f(c[0])+0.7152*f(c[1])+0.0722*f(c[2]); }
function contrast(a,b){ const x=lum(a),y=lum(b); return (Math.max(x,y)+0.05)/(Math.min(x,y)+0.05); }
/* Mix a theme colour into the card colour and pick the text colour with the higher contrast (WCAG). */
function mixColor(varName,percent){ const cs=getComputedStyle(root), a=hexRGB(cs.getPropertyValue(varName)), b=hexRGB(cs.getPropertyValue('--card2')); if(!a||!b)return null;
  const t=percent/100, c=a.map((v,i)=>Math.round(v*t+b[i]*(1-t))), dark=[20,32,51], light=[255,255,255];
  return {css:`rgb(${c.join(',')})`,text:contrast(c,dark)>=contrast(c,light)?'#142033':'#ffffff'}; }
function wilson(k,n){ if(!n)return null; const z=1.96,p=k/n,den=1+z*z/n,c=(p+z*z/(2*n))/den,h=z*Math.sqrt(p*(1-p)/n+z*z/(4*n*n))/den; return [Math.max(0,c-h),Math.min(1,c+h)]; }

/* ---------- keyboard access to scrollable tables and charts ---------- */
document.querySelectorAll('.scroll,.chart').forEach(e=>{ if(!e.hasAttribute('tabindex'))e.tabIndex=0; });

/* ---------- theme ---------- */
function applyTheme(t){ root.dataset.theme=t; const b=$('theme'); b.textContent=t==='dark'?'☀':'☾'; b.setAttribute('aria-label',t==='dark'?'Açık temaya geç':'Koyu temaya geç'); const m=document.querySelector('meta[name=theme-color]'); if(m)m.content=t==='dark'?'#0b1422':'#f4f6fa'; }
let savedTheme=null; try{ savedTheme=localStorage.getItem('on-numara-theme'); }catch(e){}
applyTheme(savedTheme==='light'||savedTheme==='dark'?savedTheme:(window.matchMedia&&matchMedia('(prefers-color-scheme: light)').matches?'light':'dark'));
$('theme').addEventListener('click',()=>{ const t=root.dataset.theme==='dark'?'light':'dark'; applyTheme(t); try{localStorage.setItem('on-numara-theme',t)}catch(e){} if(state)try{ renderRecent(); }catch(e){} });

/* ---------- simple / advanced view ---------- */
function setAdv(on,persist){ root.dataset.adv=on?'1':'0'; const b=$('advtoggle'); if(b){ b.setAttribute('aria-pressed',String(on)); b.setAttribute('aria-expanded',String(on)); b.textContent=on?'Gelişmiş analizleri gizle':'Gelişmiş analizler'; } if(persist){ try{ localStorage.setItem('on-numara-adv',on?'1':'0'); }catch(e){} } }
function advTarget(){ const id=decodeURIComponent(location.hash.slice(1)); const t=id&&document.getElementById(id); return t&&t.closest('.adv')?t:null; }
{ let saved=null; try{ saved=localStorage.getItem('on-numara-adv'); }catch(e){} setAdv(saved==='1'||!!advTarget(),false); }
$('advtoggle').addEventListener('click',()=>{ const on=root.dataset.adv!=='1'; setAdv(on,true); if(on){ const a=$('analiz'); if(a)a.scrollIntoView(); } });
window.addEventListener('hashchange',()=>{ const t=advTarget(); if(t&&root.dataset.adv!=='1'){ setAdv(true,false); t.scrollIntoView(); } });

/* ---------- nav highlight ---------- */
const navLinks=[...document.querySelectorAll('nav.tabs a')];
if('IntersectionObserver' in window){ const io=new IntersectionObserver(es=>{ es.forEach(e=>{ if(!e.isIntersecting)return; navLinks.forEach(a=>{ const on=a.getAttribute('href')==='#'+e.target.id; a.classList.toggle('active',on); if(on){ a.setAttribute('aria-current','true'); const ul=a.closest('ul'); if(ul){ const l=a.offsetLeft-ul.offsetLeft; if(l<ul.scrollLeft||l+a.offsetWidth>ul.scrollLeft+ul.clientWidth)ul.scrollTo({left:l-16}); } } else a.removeAttribute('aria-current'); }); }); },{rootMargin:'-35% 0px -60% 0px'}); document.querySelectorAll('main section.card').forEach(s=>io.observe(s)); }

/* ---------- mode specifics ---------- */
if(MODE==='static'){ ['excel','excel2'].forEach(id=>$(id).href='On_Numara_Master_Database.xlsx'); ['jsonlink','jsonlink2'].forEach(id=>$(id).href='state.json'); }
else document.querySelectorAll('.static-note').forEach(n=>n.remove());

/* ---------- summary ---------- */
function renderSummary(){
  const rows=validDraws(), last=rows.at(-1), all=state.draws||[], t=today();
  $('version').textContent='v'+(state.release_version||'—');
  if(last){
    $('latestdate').textContent=longDate(last.day);
    $('latestmeta').replaceChildren(el('span','Çekiliş No '+(last.number??'—')),badge(last.status));
    $('latestdraw').textContent=last.day+' · No '+last.number+' · '+(STATUS_TR[last.status]||last.status);
    $('latestballs').replaceChildren(...last.numbers.map(n=>ball(n)));
    const src=$('latestsources'); src.replaceChildren('Kaynak: ',sourceNodes(last.sources));
  } else {
    $('latestdate').textContent='Geçerli kayıt yok'; $('latestmeta').replaceChildren(); $('latestdraw').textContent='Geçerli kayıt yok'; $('latestballs').replaceChildren(); $('latestsources').textContent='';
  }
  const cnt=s=>all.filter(r=>r.status===s).length;
  const nxt=nextNominal(last&&last.day>=t?addDays(t,1):t);
  $('metrics').replaceChildren(
    metric('Arşivdeki çekiliş',nf.format(all.length),(rows[0]?shortDate(rows[0].day):'—')+' – '+(last?shortDate(last.day):'—')),
    ...[metric('Doğrulanmış',nf.format(state.verified||0),'Resmî veya bağımsız kanıtlı'),
    metric('Ön kayıt',nf.format(cnt('SINGLE_SOURCE')+cnt('PENDING_VERIFICATION')),nf.format(cnt('PENDING_VERIFICATION'))+' tanesi çoklu kaynaklı'),
    metric('Çelişkili',nf.format(cnt('CONFLICTED')),'Analize alınmaz')].map(m=>{ m.classList.add('adv'); return m; }),
    metric('Sonraki çekiliş günü',nxt?shortDate(nxt):'—','Nominal Pazartesi/Cuma takvimi'));
}

/* ---------- recent analysis ---------- */
function recentData(){
  const t=today(), year=Number(t.slice(0,4)), w=$('recentwindow').value, scope=$('recentscope').value;
  let d=validDraws().filter(r=>scope==='exploratory'||VERIFIED.includes(r.status));
  if(w.startsWith('n'))d=d.slice(-Number(w.slice(1)));
  else if(w.startsWith('d')){ const start=addDays(t,-Number(w.slice(1))+1); d=d.filter(r=>r.day>=start); }
  else if(w==='year'||w==='prev')d=d.filter(r=>r.day.startsWith(String(year-(w==='prev'?1:0))+'-'));
  else if(w==='custom'){ const f=$('customfrom').value, to=$('customto').value; d=d.filter(r=>(!f||r.day>=f)&&(!to||r.day<=to)); }
  return d;
}
function customRangeError(){ if($('recentwindow').value!=='custom')return ''; const f=$('customfrom').value, to=$('customto').value, t=today(); if(!f||!to)return 'Özel aralık için başlangıç ve bitiş tarihlerini seç.'; if(!validDay(f)||!validDay(to))return 'Geçerli başlangıç ve bitiş tarihleri gir.'; if(f>to)return 'Başlangıç tarihi bitiş tarihinden sonra olamaz.'; if(f>t||to>t)return 'Gelecek tarih içeren aralık seçilemez.'; return ''; }
function renderRecent(){
  const rangeError=customRangeError(), d=rangeError?[]:recentData(), n=d.length, scope=$('recentscope').value;
  $('recentinfo').textContent=rangeError||n+' kayıt · '+(d[0]?shortDate(d[0].day):'—')+' – '+(d.at(-1)?shortDate(d.at(-1).day):'—')+' · Ön kayıtlar resmî teyit değildir; kapsam tamlığı garanti edilmez.'+(n>0&&n<20?' · Küçük örneklem (n<20); oranlar kararsızdır.':'');
  const empty=$('recentempty');
  if(!n){ empty.hidden=false; $('useexploratory').hidden=!!rangeError||scope==='exploratory'; $('recentemptytext').textContent=rangeError||(scope==='verified'?'Arşivde henüz resmî veya bağımsız olarak doğrulanmış çekiliş yok. Tek kaynaklı ön kayıtlarla keşifsel analiz yapabilirsin.':'Seçilen dönemde geçerli kayıt yok; daha geniş bir dönem seç.'); }
  else empty.hidden=true;
  const stats=Array.from({length:80},(_,i)=>({n:i+1,count:0,p:null,ci:null,last:null}));
  for(const r of d)for(const x of r.numbers){ stats[x-1].count++; stats[x-1].last=r.day; }
  stats.forEach(s=>{ if(n){ s.p=s.count/n; s.ci=wilson(s.count,n); } });
  $('heat').replaceChildren(...stats.map(s=>{ const b=el('button'); b.type='button'; b.append(el('b',s.n),el('span',n?s.count:'—'));
    if(n){ const dev=Math.max(-1,Math.min(1,(s.p-EXPECTED)/EXPECTED)); const strength=Math.round(Math.abs(dev)*75); if(strength>=6){ const bg=mixColor(dev>0?'--gold2':'--info',dev>0?strength:Math.round(strength*.75)); if(bg){ b.style.background=bg.css; b.style.color=bg.text; } } }
    b.append(el('span',' numara: '+(n?s.count+' çekilişte, '+pct(s.p):'veri yok'),'sr')); b.setAttribute('aria-pressed',String(selectedNumber===s.n)); b.title=n?(s.n+': '+s.count+' kez · '+pct(s.p)):String(s.n);
    b.addEventListener('click',()=>{ selectedNumber=selectedNumber===s.n?null:s.n; $('archivequery').value=selectedNumber?String(selectedNumber):''; page=0; renderArchive(); renderRecent(); if(selectedNumber)$('arsiv').scrollIntoView(); });
    return b; }));
  const sorted=[...stats].sort((a,b)=>{ let va=a[sortKey],vb=b[sortKey]; if(va==null&&vb==null)return a.n-b.n; if(va==null)return 1; if(vb==null)return -1; return (va<vb?-1:va>vb?1:a.n-b.n)*sortDir; });
  rowsOf($('recentrows'),sorted.map(s=>[s.n,{v:s.count,c:'num'},{v:n?pct(s.p):'—',c:'num'},n&&s.ci?pct(s.ci[0])+' – '+pct(s.ci[1]):'—',s.last?shortDate(s.last):'—']));
}
document.querySelectorAll('#analiz th[data-sort] button').forEach(btn=>btn.addEventListener('click',()=>{ const th=btn.closest('th'), k=th.dataset.sort; if(sortKey===k)sortDir=-sortDir; else { sortKey=k; sortDir=k==='n'?1:-1; } document.querySelectorAll('#analiz th[data-sort]').forEach(h=>h.removeAttribute('aria-sort')); th.setAttribute('aria-sort',sortDir>0?'ascending':'descending'); if(state)renderRecent(); }));
$('recentrun').addEventListener('click',()=>state&&renderRecent());
$('recentwindow').addEventListener('change',()=>{ const c=$('recentwindow').value==='custom'; $('customfromwrap').hidden=!c; $('customtowrap').hidden=!c; if(state)renderRecent(); });
['customfrom','customto'].forEach(id=>$(id).addEventListener('change',()=>state&&renderRecent()));
$('recentscope').addEventListener('change',()=>{ scopeTouched=true; $('recentauto').hidden=true; if(state)renderRecent(); });
$('useexploratory').addEventListener('click',()=>{ scopeTouched=true; $('recentauto').hidden=true; $('recentscope').value='exploratory'; renderRecent(); $('recentscope').focus(); });

/* ---------- result checker ---------- */
function renderCheckOptions(){ const sel=$('checkdraw'), cur=sel.value, rows=validDraws().slice().reverse(); sel.replaceChildren(...rows.map(r=>{ const o=el('option',shortDate(r.day)+' · No '+(r.number??'—')); o.value=r.day; return o; })); if(!rows.length){ const o=el('option','Kayıt yok'); o.value=''; sel.append(o); } if(rows.some(r=>r.day===cur))sel.value=cur; }
$('checkform').addEventListener('submit',ev=>{ ev.preventDefault(); if(!state)return;
  const parsed=parseNumberList($('checknums').value), nums=parsed.numbers, out=$('checkresult'); out.hidden=true;
  if(parsed.invalid)return setMsg('checkhelp','Yalnızca tam sayıları boşluk, virgül veya noktalı virgülle ayır. Ondalık değer ve harf kullanma.','error');
  if(nums.length!==10)return setMsg('checkhelp','Tam olarak 10 sayı gir (şu an '+nums.length+' sayı var).','error');
  if(nums.some(n=>!Number.isInteger(n)||n<1||n>80))return setMsg('checkhelp','Sayılar 1 ile 80 arasında olmalı.','error');
  if(new Set(nums).size!==10)return setMsg('checkhelp','Aynı sayıyı iki kez giremezsin.','error');
  const draws=validDraws(), target=draws.find(r=>r.day===$('checkdraw').value);
  if(!target)return setMsg('checkhelp','Karşılaştırılacak çekiliş bulunamadı.','error');
  setMsg('checkhelp','');
  const mine=new Set(nums), k=target.numbers.filter(n=>mine.has(n)).length, prob=(state.prob||[])[k];
  const box=el('div',null,'result');
  box.append(el('div',k+' / 10','big'),el('p',longDate(target.day)+' çekilişinde sayılarından '+k+' tanesi çıktı. '+(PRIZE_TIERS.includes(k)?'Bu eşleşme sayısı resmî kurallardaki ikramiye kademelerinden biri; kesin sonucu resmî kaynaktan kontrol et.':'Bu eşleşme sayısı bir ikramiye kademesi değil.')));
  const drawBalls=el('div',null,'balls'); target.numbers.forEach(n=>drawBalls.append(ball(n,mine.has(n)?'hit':'dim')));
  const yours=el('div',null,'balls'); [...nums].sort((a,b)=>a-b).forEach(n=>yours.append(ball(n,target.numbers.includes(n)?'hit':'')));
  box.append(el('h3','Çekilen sayılar'),drawBalls,el('h3','Senin sayıların'),yours);
  if(prob!=null)box.append(el('p','Tam '+k+' bilme olasılığı: '+pct(prob)+' ('+odds(prob)+').','note'));
  const dist=Array(11).fill(0); draws.forEach(r=>{ let c=0; for(const n of r.numbers)if(mine.has(n))c++; dist[c]++; });
  const tbl=el('table'), thead=el('thead'), tr=el('tr'), tb=el('tbody');
  ['Eşleşme','Çekiliş','Gözlenen','Teorik'].forEach(h=>{ const x=el('th',h,'num'); x.scope='col'; tr.append(x); }); thead.append(tr);
  rowsOf(tb,dist.map((c,i)=>[{v:i,c:'num'},{v:nf.format(c),c:'num'},{v:draws.length?pct(c/draws.length):'—',c:'num'},{v:pct((state.prob||[])[i]),c:'num'}]).reverse());
  tbl.append(thead,tb); const sc=el('div',null,'scroll x'); sc.append(tbl);
  box.append(el('h3','Bu sayılar arşivdeki '+nf.format(draws.length)+' geçerli çekilişte'),sc,el('p','Geçmişteki eşleşmeler gelecekteki sonuçlar hakkında bilgi vermez.','note'));
  out.replaceChildren(box); out.hidden=false;
});

/* ---------- archive ---------- */
function archiveFiltered(){ const q=$('archivequery').value.trim(), status=$('archivestatus').value, year=$('archiveyear').value, qn=/^\d{1,3}$/.test(q)?Number(q):null;
  return (state.draws||[]).filter(r=>(!status||r.status===status)&&(!year||String(r.day).startsWith(year+'-'))&&(!q||String(r.day).includes(q)||(qn!=null&&((r.numbers||[]).includes(qn)||r.number===qn)))).slice().reverse(); }
function renderArchive(){
  const d=archiveFiltered(), pages=Math.max(1,Math.ceil(d.length/PAGE)); page=Math.max(0,Math.min(page,pages-1)); const slice=d.slice(page*PAGE,page*PAGE+PAGE);
  const q=$('archivequery').value.trim(), qn=/^\d{1,2}$/.test(q)?Number(q):null;
  $('archivecount').textContent=nf.format(d.length)+' kayıt'+(qn!=null&&qn>=1&&qn<=80?' · '+qn+' sayısını içeren veya '+qn+' numaralı çekilişler':'');
  const numsNode=r=>{ const b=el('div',null,'balls'); if(!(r.numbers||[]).length){ b.append(el('span',r.status==='CONFLICTED'?'Kaynaklar çelişiyor; sayılar gösterilmiyor':'—','muted')); return b; } r.numbers.forEach(n=>b.append(ball(n,'sm'+(qn===n?' hit':'')))); return b; };
  $('rows').replaceChildren(...slice.map(r=>{ const tr=el('tr'); const s=el('span'); s.append(sourceNodes(r.sources)); [shortDate(r.day),{v:r.number??'—',c:'num'},badge(r.status),numsNode(r),s].forEach(v=>tr.append(cell(v))); return tr; }));
  $('archivecards').replaceChildren(...slice.map(r=>{ const c=el('article',null,'drawcard'); const h=el('header'); h.append(el('b',shortDate(r.day)+' · No '+(r.number??'—')),badge(r.status)); const s=el('p',null,'note'); s.style.margin='8px 0 0'; s.append('Kaynak: ',sourceNodes(r.sources)); c.append(h,numsNode(r),s); return c; }));
  $('pageinfo').textContent=d.length?('Sayfa '+(page+1)+' / '+pages):'Eşleşen kayıt yok';
  $('prevpage').disabled=page<=0; $('nextpage').disabled=page>=pages-1;
}
function renderYears(){ const sel=$('archiveyear'), cur=sel.value, years=[...new Set((state.draws||[]).map(r=>String(r.day).slice(0,4)))].filter(y=>/^\d{4}$/.test(y)).sort().reverse(); const all=el('option','Tümü'); all.value=''; sel.replaceChildren(all,...years.map(y=>{ const o=el('option',y); o.value=y; return o; })); sel.value=years.includes(cur)?cur:''; }
let qTimer; $('archivequery').addEventListener('input',()=>{ clearTimeout(qTimer); qTimer=setTimeout(()=>{ page=0; if(state)renderArchive(); },150); });
$('archivestatus').addEventListener('change',()=>{ page=0; if(state)renderArchive(); });
$('archiveyear').addEventListener('change',()=>{ page=0; if(state)renderArchive(); });
$('prevpage').addEventListener('click',()=>{ page--; renderArchive(); $('arsiv').scrollIntoView(); });
$('nextpage').addEventListener('click',()=>{ page++; renderArchive(); $('arsiv').scrollIntoView(); });
$('csvall').addEventListener('click',()=>state&&download('on-numara-arsiv-'+today()+'.csv',toCSV(state.draws||[]),'text/csv;charset=utf-8'));
$('csvall2').addEventListener('click',()=>$('csvall').click());
$('csvfiltered').addEventListener('click',()=>state&&download('on-numara-filtre-'+today()+'.csv',toCSV(archiveFiltered().slice().reverse()),'text/csv;charset=utf-8'));

/* ---------- frequency chart ---------- */
function renderFreq(){
  const sel=$('freqwindow'), W=(state.stats&&state.stats.windows)||[];
  if(!sel.options.length||sel.dataset.n!==String(W.length)){ const cur=sel.value; sel.replaceChildren(...W.map(w=>{ const o=el('option',w.window==='all'?'Tüm arşiv ('+nf.format(w.n)+')':'Son '+w.window+' çekiliş'+(w.complete?'':' (eksik)')); o.value=w.window; return o; })); sel.dataset.n=String(W.length); sel.value=W.some(w=>w.window===cur)?cur:'all'; }
  const w=W.find(x=>x.window===sel.value);
  const f=w?w.counts.map((c,i)=>({number:i+1,count:c,rate:w.n?c/w.n:null})):(state.freq||[]);
  const max=Math.max(EXPECTED*1.5,...f.map(r=>r.rate||0));
  const bars=$('bars'); bars.replaceChildren(...f.map(r=>{ const b=el('div',null,'bar'); const i=el('i'); i.style.height=((r.rate||0)/max*100)+'%'; b.title=r.number+': '+r.count+' kez ('+pct(r.rate)+')'; b.append(i); return b; }));
  const line=el('div',null,'expected'); line.style.bottom=(EXPECTED/max*100)+'%'; line.append(el('span','Teorik %27,5')); bars.append(line);
  $('axis').replaceChildren(...f.map(r=>el('span',r.number)));
  const n=w?w.n:0;
  $('freqinfo').textContent=nf.format(n)+' çelişkisiz kayıt üzerinden'+(w&&w.first?' ('+shortDate(w.first)+' – '+shortDate(w.last)+')':'')+'. Bir çubuğun üzerine gelince sayı ve oranı görünür.';
}
$('freqwindow').addEventListener('change',()=>state&&renderFreq());

/* ---------- pool ---------- */
function renderPool(){
  const p=state.pool; if(!p)return; const s=p.summary;
  $('poolmatrix').replaceChildren(...Array.from({length:80},(_,i)=>{ const n=i+1; return ball(n,'sm'+(n<5||n>41?' dim':'')); }));
  $('poolmetrics').replaceChildren(metric('Aktif havuz','5–41'),metric('Havuzdaki sayı','37'),metric('Ön kayıt',nf.format(s.observations)),metric('Ortalama isabet',num(s.mean),'Teorik '+num(s.expected,3)),metric('Teorik havuz ≥10',pct(s.theory_at_least_10)),metric('Sabit kolon 10/10',pct(s.fixed_column_all_10),odds(s.fixed_column_all_10)));
  rowsOf($('pooldist'),s.distribution.filter(r=>r.theory>1e-6||r.count).map(r=>[{v:r.k,c:'num'},{v:pct(r.observed),c:'num'},{v:pct(r.theory),c:'num'}]));
  rowsOf($('poolwindows'),p.windows.map(r=>[r.window,{v:r.n,c:'num'},{v:num(r.mean),c:'num'},{v:pct(r.at_least_10),c:'num'}]));
  rowsOf($('poolalternatives'),p.alternatives.map(r=>[r.start+'–'+r.end,{v:r.n,c:'num'},{v:num(r.mean),c:'num'}]));
}

/* ---------- probability ---------- */
function renderProb(){
  const sim=simResult&&simResult.hits?simResult:null;
  rowsOf($('prob'),(state.prob||[]).map((p,k)=>{ let simCell='—';
    if(sim){ const c=sim.hits[k], ci=wilson(c,sim.trials), inside=ci&&p>=ci[0]&&p<=ci[1]; simCell=pct(c/sim.trials)+' ('+(inside?'Wilson %95 aralığında':'Wilson %95 aralığı dışında')+')'; if(k===10&&c===0)simCell+=' · beklenen olay: '+num(sim.trials*p,3); }
    return [{v:k,c:'num'},{v:pct(p),c:'num'},{v:odds(p),c:'num'},{v:simCell,c:'num'}]; }).reverse());
}

/* ---------- integrity ---------- */
function kv(id,pairs){ $(id).replaceChildren(...pairs.flatMap(([k,v])=>[el('dt',k),el('dd',v==null||v===''?'—':v)])); }
const RSTATUS={INSUFFICIENT_SAMPLE:'Yetersiz örneklem (en az 30 kayıt gerekir)',DESCRIPTIVE_UNVERIFIED:'Betimleyici, doğrulanmamış veri',DESCRIPTIVE_VERIFIED:'Betimleyici, doğrulanmış veri'};
const GSTATUS={BLOCKED_INSUFFICIENT_VERIFIED_DATA:'Kapalı: yeterli doğrulanmış veri yok',REVIEW_REQUIRED_NOT_TRAINED:'İnceleme gerekli; model eğitilmedi'};
const REASONS={'Fewer than 200 verified draws':'200’den az doğrulanmış çekiliş','Verified chronological gaps >30 days':'Doğrulanmış kayıtlarda 30 günden uzun boşluk','Repeated target dates':'Tekrarlanan hedef tarihler','Independent protocol and statistical power review required before training':'Eğitimden önce bağımsız protokol ve istatistiksel güç incelemesi gerekli'};
const MODES={expanded_single_source:'Genişletilmiş arşiv (tek kaynaklı açık CSV ve tarihsel kayıtlar)',seed_only:'Yalnızca başlangıç kayıtları',local_bundled:'Yerel paket arşiv',local_database:'Yerel veritabanı'};
function renderIntegrity(){
  rowsOf($('coverage'),(state.coverage||[]).filter(r=>r.found||r.expected_nominal).slice().reverse().map(r=>{ const cov=r.nominal_coverage; let node='Bilinmiyor'; if(cov!=null){ node=el('div'); node.style.cssText='display:flex;gap:8px;align-items:center'; const bm=el('div',null,'bar-mini'); const i=el('i'); i.style.width=Math.round(Math.min(1,cov)*100)+'%'; bm.append(i); node.append(bm,el('span',pct(cov))); } return [r.year,{v:r.found,c:'num'},{v:r.verified,c:'num'},{v:r.single,c:'num'},{v:r.pending,c:'num'},{v:r.conflicted,c:'num'},{v:r.nominal_missing??'Bilinmiyor',c:'num'},node]; }));
  const R=state.research||{};
  kv('researchkv',[['Durum',RSTATUS[R.status]||R.status],['Kayıt',R.n!=null?nf.format(R.n):null],['Ortalama havuz isabeti',num(R.mean,3)],['Teorik beklenen',num(R.expected,3)],['Bootstrap %95',R.bootstrap_95?num(R.bootstrap_95[0],3)+' – '+num(R.bootstrap_95[1],3):null],['Gecikme-1 korelasyonu',num(R.lag1,3)],['Entropi (bit)',num(R.entropy_bits,3)],['Referans p değeri',R.reference_p!=null?num(R.reference_p,4):null],['Kapsam','Yalnızca betimleyici; tahmin veya model eğitimi yok']]);
  $('research').textContent=JSON.stringify(R,null,2);
  const G=state.model_gate||{};
  kv('modelkv',[['Durum',GSTATUS[G.status]||G.status],['Doğrulanmış kayıt',G.verified!=null?nf.format(G.verified)+' / '+nf.format(G.minimum||200):null],['Model eğitildi mi','Hayır'],['Eğitim / doğrulama / test',[G.train,G.validation,G.final_test].map(x=>x??0).join(' / ')],['Gerekçeler',(G.reasons||[]).map(r=>REASONS[r]||r).join(' · ')]]);
  $('modelgate').textContent=JSON.stringify(G,null,2);
  const M={uniform:'Düzgün rastgele referans',frequency:'Frekans ağırlıklı deney'};
  rowsOf($('backrows'),(state.backtest||[]).map(b=>[M[b.method]||b.method,{v:b.n,c:'num'},{v:b.columns,c:'num'},{v:num(b.mean_hits,3),c:'num'},{v:num(b.brier,4),c:'num'}]));
  $('back').textContent=JSON.stringify(state.backtest,null,2);
  const A=state.archive||{};
  kv('releasekv',[['Sürüm','v'+(state.release_version||'—')],['Arşivdeki en yeni tarih',state.snapshot?longDate(state.snapshot):null],['Arşiv türü',MODES[A.mode]||A.mode],['Kaynak dosya SHA-256',A.sha256?String(A.sha256).slice(0,16)+'…':null],['Veri seti özeti',state.dataset_sha256?String(state.dataset_sha256).slice(0,16)+'…':null]]);
  $('pubinfo').textContent=MODE==='static'?'Bu sayfa her gün otomatik denetlenen arşiv kopyasından üretilir. Canlı web sürümünde veri yazma, güncelleme veya deney çalıştırma yoktur.':'Yerel uygulama: veriler bilgisayarındaki SQLite veritabanından okunur.';
  const logs=$('logs'); if(logs)logs.textContent=(state.logs||[]).map(x=>x.created+'  '+x.event+'  '+x.detail).join('\n')||'Günlük kaydı yok.';
}

/* ---------- load ---------- */
async function refresh(){
  const res=await fetch(MODE==='static'?'state.json':'/api/state',{cache:'no-cache'});
  if(!res.ok)throw new Error('HTTP '+res.status);
  offlineCopy=res.headers.get('X-On-Numara-Offline')==='true';
  const data=await res.json();
  if(!data||!Array.isArray(data.draws))throw new Error('Beklenmeyen veri biçimi');
  state=data; validCache=null;
  $('loaderror').classList.remove('show');
  if(!scopeTouched){ const auto=!validDraws().some(r=>VERIFIED.includes(r.status)); $('recentscope').value=auto?'exploratory':'verified'; $('recentauto').hidden=!auto; }
  renderSummary(); renderRecent(); renderCheckOptions(); renderYears(); renderArchive(); renderFreq(); renderPool(); renderProb(); renderIntegrity();
  [renderPredictions,renderReport,renderStats,renderAI,renderCombos,renderBacktest,renderExperiments,renderSystem,renderMCHistory].forEach(f=>{ try{ f(); }catch(e){ console.warn('Bölüm çizilemedi',e); } });
  showOffline();
  if(!firstRenderDone){ firstRenderDone=true; const id=decodeURIComponent(location.hash.slice(1)); const tg=id&&document.getElementById(id); if(tg)requestAnimationFrame(()=>tg.scrollIntoView()); }
}
function load(){ refresh().catch(e=>{ $('loaderrortext').textContent=e.message+(navigator.onLine===false?' · İnternet bağlantısı yok gibi görünüyor.':''); $('loaderror').classList.add('show'); $('latestdate').textContent='Arşiv yüklenemedi'; $('latestdraw').textContent='Arşiv yüklenemedi: '+e.message; }); }
$('retry').addEventListener('click',load);
load();

/* ---------- local actions ---------- */
if(MODE==='local'){
  const action=async(path,data,kind)=>{ setMsg('msg','İşlem çalışıyor…'); try{ const res=await fetch(path,{method:'POST',headers:{'Content-Type':'application/json','X-Local-Token':TOKEN},body:JSON.stringify(data)}); const r=await res.json(); if(!res.ok||r.error)throw Error(r.error||res.status); await refresh();
      if(kind==='sets'){ if(!Array.isArray(r.sets)||r.sets.length!==10||new Set(r.sets.map(s=>s.join(','))).size!==10||r.sets.some(s=>s.length!==10||new Set(s).size!==10||s.some((n,i)=>!Number.isInteger(n)||n<5||n>41||(i>0&&s[i-1]>=n))))throw Error('Geçersiz havuz çıktısı'); $('sets').replaceChildren(...r.sets.map((s,i)=>{ const d=el('p',null,'balls'); d.append(el('span',(i+1)+':')); s.forEach(n=>d.append(ball(n))); return d; })); }
      setMsg('msg',kind?'İşlem tamamlandı.':'Tamamlandı: '+JSON.stringify(r),'ok');
    }catch(e){ setMsg('msg','İşlem başarısız: '+e.message,'error'); } };
  document.querySelectorAll('[data-action]').forEach(b=>b.addEventListener('click',()=>action(b.dataset.action,{})));
  const imp=$('importbtn'); if(imp)imp.addEventListener('click',async()=>{ const f=$('file').files[0]; if(!f)return setMsg('msg','Önce bir CSV dosyası seç.','error'); await action('/api/import',{csv:await f.text()}); });
  const ex=$('exprun'); if(ex)ex.addEventListener('click',()=>action('/api/experiment',{target:$('target').value},'sets'));
}


/* ---------- prediction centre ---------- */
const PR=window.OnNumaraPredict||null;
const PSTATUS={SCORED:'Değerlendirildi',PENDING:'Çekiliş bekleniyor',NO_RESULT:'Sonuç bulunamadı'};
let myDraft=null, myRange=[5,41];
function methodName(m){ return (state&&state.predictions&&state.predictions.methods&&state.predictions.methods[m])||(PR&&PR.NAMES[m])||m; }
function colBalls(nums,drawn){ const d=el('div',null,'balls'); const s=drawn?new Set(drawn):null; nums.forEach(n=>{ const b=ball(n,'sm'+(s&&s.has(n)?' hit':'')); if(s&&s.has(n))b.title=n+': tuttu'; d.append(b); });
  d.setAttribute('role','group'); const hitList=s?nums.filter(n=>s.has(n)):null;
  d.setAttribute('aria-label','Kolon: '+nums.join(', ')+(hitList?' · tutan sayılar: '+(hitList.length?hitList.join(', '):'yok')+' ('+hitList.length+' / 10)':''));
  return d; }
function copyText(text,btn){
  const done=ok=>{ $('copystatus').textContent=ok?'Kolon panoya kopyalandı: '+text:'Kopyalanamadı; sayıları seçip elle kopyalayabilirsin: '+text; if(btn){ const old=btn.dataset.label||btn.textContent; btn.dataset.label=old; btn.textContent=ok?'Kopyalandı':'Kopyalanamadı'; setTimeout(()=>{ btn.textContent=old; },1600); } };
  const fallback=()=>{ try{ const t=el('textarea'); t.value=text; t.setAttribute('readonly',''); t.style.position='fixed'; t.style.opacity='0'; document.body.append(t); t.select(); const ok=document.execCommand('copy'); t.remove(); done(ok); }catch(e){ done(false); } };
  if(navigator.clipboard&&window.isSecureContext)navigator.clipboard.writeText(text).then(()=>done(true),fallback); else fallback(); }
function predCard(title,nums,extra,drawn,score,desc){ const c=el('div',null,'predcol'); const head=el('div',null,'colhead'); const h=el('h4',title); if(score)h.append(' ',el('span',score,'score')); const cp=el('button','Kopyala','copybtn'); cp.type='button'; cp.setAttribute('aria-label','Kopyala: '+title); cp.addEventListener('click',()=>copyText(nums.join(' '),cp)); head.append(h,cp); c.append(head); if(desc)c.append(el('span',desc,'desc')); c.append(colBalls(nums,drawn)); if(extra)c.append(el('small',extra)); return c; }
function renderConsensus(cols){ const wrap=$('predconsensuswrap'), box=$('predconsensus'); const cnt=new Map(); cols.forEach(c=>c.forEach(n=>cnt.set(n,(cnt.get(n)||0)+1)));
  const shared=[...cnt].filter(([,k])=>k>=2).sort((a,b)=>b[1]-a[1]||a[0]-b[0]);
  wrap.hidden=!cols.length; if(!cols.length)return;
  box.replaceChildren(...(shared.length?shared.map(([n,k])=>{ const w=el('span'); w.append(ball(n,'sm'),el('span',k+' yöntem','cnt')); w.setAttribute('aria-label',n+': '+k+' yöntemde'); return w; }):[el('span','Bu çekilişte iki yöntemin ortak seçtiği sayı yok.','muted')])); }
function renderLastScored(p){ const recs=(p.records||[]).filter(r=>r.status==='SCORED'); const box=$('predlast');
  if(!recs.length){ $('predlastnote').textContent='Henüz sonucu gelmiş kayıtlı kolon yok. Kayıtlı ilk kolonlar çekiliş sonucu arşive girdiğinde burada her yöntemin kaç sayı tutturduğu görünür.'; box.replaceChildren(); $('predsummary').textContent=summaryLine(p,null); return; }
  const day=recs[0].target_day, rows=recs.filter(r=>r.target_day===day), drawn=(validDraws().find(r=>r.day===day)||{}).numbers;
  const order=p.order||[]; rows.sort((a,b)=>order.indexOf(a.method)-order.indexOf(b.method));
  const best=rows.reduce((a,r)=>r.hits>a.hits?r:a,rows[0]), mean=rows.reduce((a,r)=>a+r.hits,0)/rows.length;
  $('predlastnote').textContent=longDate(day)+' çekilişi: yöntemler ortalama '+num(mean,2)+' sayı tutturdu (rastgele bir kolonda beklenen 2,75). En yüksek tekil isabet '+best.hits+' / 10 ile '+methodName(best.method)+'.';
  box.replaceChildren(...rows.map(r=>predCard(methodName(r.method),r.numbers,(r.matched&&r.matched.length?'Tutan: '+r.matched.join(', '):'Tutan sayı yok')+(r.prize_tier?' · ikramiye kademesi':''),drawn,r.hits+' / 10')));
  $('predsummary').textContent=summaryLine(p,{day,best,mean}); }
function summaryLine(p,last){ const pend=(p.pending||[]); let t='';
  if(last)t='Son tahminler ('+shortDate(last.day)+'): en yüksek tekil isabet '+last.best.hits+' / 10 ('+methodName(last.best.method)+'), ortalama '+num(last.mean,2)+'; rastgele kolonda beklenen 2,75. ';
  if(pend.length)t+=shortDate(pend[0].target_day)+' çekilişi için '+pend.filter(r=>r.target_day===pend[0].target_day).length+' kolon kayıtlı, sonuç bekleniyor.';
  else if(p.preview)t+=shortDate(p.preview.target_day)+' çekilişinin kolonları henüz kayda geçmedi (önizleme).';
  return t+' Ayrıntılar 10 Kolon bölümünde.'; }
function parseColumn(txt){ const parsed=parseNumberList(txt), nums=parsed.numbers; if(parsed.invalid)return [null,'Yalnızca tam sayıları boşluk, virgül veya noktalı virgülle ayır. Ondalık değer ve harf kullanma.']; if(nums.length!==10)return [null,'Tam olarak 10 sayı gir (şu an '+nums.length+' sayı var).']; if(nums.some(n=>!Number.isSafeInteger(n)||n<1||n>80))return [null,'Sayılar 1 ile 80 arasında olmalı.']; if(new Set(nums).size!==10)return [null,'Aynı sayıyı iki kez giremezsin.']; return [nums.sort((a,b)=>a-b),null]; }
function nextDrawDay(){ const p=state&&state.predictions; if(p&&p.next_target)return p.next_target; const last=(validDraws().at(-1)||{}).day||today(); return nextNominal(addDays(last>today()?last:today(),last>=today()?1:0)); }
function renderAdaptive(p){ const box=$('predadaptive'), a=p.adaptive; if(!a||!a.totals){ box.hidden=true; return; }
  const ranked=Object.entries(a.totals).sort((x,y)=>y[1]-x[1]); const t=a.draws||a.window;
  box.replaceChildren(el('b','Kendini güncelleyen yöntemin seçimi: '+methodName(a.chosen)),el('p','Site, '+longDate(a.target_day)+' çekilişinden önceki son '+nf.format(t)+' çekilişte diğer 9 yöntemi yeniden sınadı. En çok sayı tutturan '+methodName(a.chosen)+' oldu ('+nf.format(a.totals[a.chosen])+' sayı, çekiliş başına '+num(a.totals[a.chosen]/Math.max(1,t),2)+'). Sıradakiler: '+ranked.slice(1,3).map(([m,v])=>methodName(m)+' '+nf.format(v)).join(', ')+'. Bu seçim her çekilişten sonra yenilenir; kazanma şansını artırdığı anlamına gelmez. Son 30 çekilişten en yüksek görünen yöntemi seçmek seçim yanlılığı ve ortalamaya dönüş riski taşır; geçmiş pencere gelecek üstünlüğü kanıtlamaz.'));
  box.hidden=false; }
function renderMethodHelp(p){ const dl=$('methodhelp'); if(!dl||!p.plain)return; dl.replaceChildren(...(p.order||Object.keys(p.plain)).flatMap(m=>[el('dt',methodName(m)),el('dd',p.plain[m])])); }
function renderReport(){ const ul=$('reportlist'); if(!ul||!state)return; const items=[]; const add=(t,strong)=>{ const li=el('li'); if(strong){ li.append(el('b',strong),' '); } li.append(t); items.push(li); };
  const rows=validDraws(), last=rows.at(-1), p=state.predictions||{}, lo=(p.pool||[5,41])[0], hi=(p.pool||[5,41])[1];
  if(!last){ ul.replaceChildren(el('li','Arşivde geçerli çekiliş yok.')); return; }
  const inPool=last.numbers.filter(n=>n>=lo&&n<=hi);
  add('Çıkan 22 sayının '+inPool.length+' tanesi '+lo+'–'+hi+' aralığındaydı ('+inPool.join(', ')+'). Bu aralık için ortalama '+num(22*(hi-lo+1)/80,1)+' beklenir.',longDate(last.day)+':');
  const scored=(p.records||[]).filter(r=>r.status==='SCORED'&&r.target_day===last.day);
  if(scored.length){ const best=scored.reduce((a,r)=>r.hits>a.hits?r:a,scored[0]), mean=scored.reduce((a,r)=>a+r.hits,0)/scored.length, prize=scored.filter(r=>r.prize_tier).length;
    add('Kayıtlı '+scored.length+' kolon ortalama '+num(mean,2)+' sayı tutturdu (rastgele bir kolonda beklenen 2,75). En yüksek tekil isabet '+best.hits+' / 10 ile '+methodName(best.method)+'.'+(prize?' '+prize+' kolon ikramiye alan sonuca ulaştı.':' İkramiye alan sonuca ulaşan kolon olmadı.'),'Kayıtlı kolonlar:'); }
  else { const rt=p.retrospective, rec=rt&&(rt.recent||[]).find(r=>r.day===last.day);
    if(rec){ const ent=Object.entries(rec.columns); const best=ent.reduce((a,e)=>e[1].hits>a[1].hits?e:a,ent[0]); const mean=ent.reduce((a,e)=>a+e[1].hits,0)/ent.length;
      add('Bu çekiliş için kayda geçmiş kolon yoktu. Yöntemler yalnızca önceki çekilişleri görerek denendiğinde ortalama '+num(mean,2)+' sayı tutturdu; en yüksek tekil isabet '+best[1].hits+' / 10 ile '+methodName(best[0])+'.','Deneme:'); } }
  const recent=rows.slice(-30), cnt={}; for(let x=lo;x<=hi;x++)cnt[x]=0; recent.forEach(r=>r.numbers.forEach(n=>{ if(n in cnt)cnt[n]++; }));
  const byCnt=Object.entries(cnt).map(([n,c])=>[Number(n),c]).sort((a,b)=>b[1]-a[1]||a[0]-b[0]);
  add('En sık çıkanlar: '+byCnt.slice(0,5).map(([n,c])=>n+' ('+c+')').join(', ')+'. En az çıkanlar: '+byCnt.slice(-5).reverse().map(([n,c])=>n+' ('+c+')').join(', ')+'.','Son '+recent.length+' çekilişte '+lo+'–'+hi+':');
  const lastSeen={}; rows.forEach((r,i)=>r.numbers.forEach(n=>lastSeen[n]=i)); let late=null; for(let x=lo;x<=hi;x++){ const gap=rows.length-1-(x in lastSeen?lastSeen[x]:-1); if(!late||gap>late[1])late=[x,gap]; }
  if(late)add(late[0]+' numara '+nf.format(late[1])+' çekiliştir çıkmadı. Uzun süre çıkmamak, bir sonraki çekilişte çıkma olasılığını artırmaz.','En uzun bekleyen:');
  const live=(p.live_summary||[]).filter(s=>s.n>0).sort((a,b)=>b.mean_hits-a.mean_hits);
  if(live.length){ const n=live[0].n; add(methodName(live[0].method)+' çekiliş başına ortalama '+num(live[0].mean_hits,2)+' sayıyla önde ('+nf.format(n)+' çekiliş). '+(n<30?'Çekiliş sayısı az olduğu için bu fark büyük ihtimalle şanstır.':'Beklenen 2,75 ile karşılaştırarak değerlendir.'),'Canlı karne:'); }
  else add('Kayıtlı kolonların ilk sonucu gelince karne burada başlayacak.','Canlı karne:');
  const rt=p.retrospective; if(rt&&rt.summary&&rt.targets>0){ const top=rt.summary.slice().sort((a,b)=>(b.mean_hits||0)-(a.mean_hits||0))[0], beats=rt.summary.filter(s=>s.beats_expected);
    add('Son '+nf.format(rt.targets)+' çekilişte en yüksek ortalama '+num(top.mean_hits,2)+' ile '+methodName(top.method)+'. '+(beats.length?beats.map(s=>methodName(s.method)).join(', ')+' beklenenin anlamlı biçimde üstünde kaldı; yine de gelecek için garanti değildir.':'Hiçbir yöntem rastgele seçimden anlamlı biçimde iyi çıkmadı.'),'Yeniden test:'); }
  if(p.adaptive)add('Kendini güncelleyen yöntem '+shortDate(p.adaptive.target_day)+' çekilişi için '+methodName(p.adaptive.chosen)+' yöntemini izliyor.','Sıradaki çekiliş:');
  ul.replaceChildren(...items); }
function renderPredictions(){
  const p=state.predictions;
  if(!p){ $('prednext').textContent='Tahmin verisi bu yayında yok.'; return; }
  if(p.disclaimer)$('preddisclaimer').textContent=p.disclaimer;
  const pend=p.pending||[], box=$('predcols');
  if(pend.length){
    const day=pend[0].target_day, rows=pend.filter(r=>r.target_day===day);
    const fmt=x=>new Date(x).toLocaleString('tr-TR',{dateStyle:'short',timeStyle:'short',timeZone:'Europe/Istanbul'}), times=[...new Set(rows.map(r=>r.created_at))];
    $('prednext').textContent=longDate(day)+' çekilişi için '+rows.length+' kolon '+(times.length>1?times.map(fmt).join(' ve ')+' tarihlerinde (yeni yöntemler sonradan eklendi)':fmt(times[0])+' tarihinde')+', çekilişten önce kaydedildi. Yalnızca '+shortDate(rows[0].train_last_day)+' ve öncesindeki '+nf.format(rows[0].train_n)+' çekiliş kullanıldı.';
    box.replaceChildren(...rows.map(r=>predCard(methodName(r.method),r.numbers,(r.chosen?'Bu çekiliş için seçtiği yöntem: '+methodName(r.chosen)+' · ':'')+'Kayıt kimliği '+r.id.slice(0,12)+'…',null,null,(p.plain||{})[r.method])));
    renderConsensus(rows.map(r=>r.numbers));
  } else if(p.preview){
    $('prednext').textContent=longDate(p.preview.target_day)+' çekilişi için önizleme. Kolonlar bir sonraki otomatik güncellemede kayda alınır; o ana kadar arşive yeni çekiliş eklenirse değişebilir.';
    box.replaceChildren(...(p.order||Object.keys(p.preview.columns)).map(m=>predCard(methodName(m),p.preview.columns[m],'Önizleme, henüz kayıtlı değil',null,null,(p.plain||{})[m])));
    renderConsensus(Object.values(p.preview.columns));
  } else { $('prednext').textContent='Sıradaki çekiliş için kayıt saati ('+(p.cutoff||'18:00')+') geçti; kolonlar bir sonraki çekiliş için hazırlanacak.'; box.replaceChildren(); renderConsensus([]); }
  renderLastScored(p); renderAdaptive(p); renderMethodHelp(p);
  const miss=p.missed||[]; $('predmissed').textContent=p.ledger_start?(miss.length?'Kolonu çekilişten önce kaydedilemeyen çekilişler: '+miss.map(shortDate).join(', ')+'. Bu çekilişler karneye girmez.':'Kayıt defteri '+shortDate(p.ledger_start)+' tarihinde başladı; o günden beri kolonu kaydedilmeden geçen çekiliş yok.'):'Kayıt defteri ilk çekilişle başlayacak.';
  const by={}; validDraws().forEach(r=>by[r.day]=r);
  const recs=(p.records||[]).filter(r=>r.status!=='PENDING').slice(0,60);
  rowsOf($('predrows'),recs.length?recs.map(r=>[shortDate(r.target_day),methodName(r.method),colBalls(r.numbers,by[r.target_day]&&by[r.target_day].numbers),{v:r.hits==null?'—':r.hits+' / 10',c:'num'+(r.prize_tier?' good':'')},(PSTATUS[r.status]||r.status)+(r.prize_tier?' · ikramiye kademesi':'')]):[[ 'Henüz sonuçlanmış kayıt yok. İlk kayıtlı kolonlar çekiliş sonucu arşive girince burada değerlendirilir.','','','','' ]]);
  const live=p.live_summary||[];
  rowsOf($('predlive'),live.map(s=>[s.name||methodName(s.method),{v:nf.format(s.n),c:'num'},{v:num(s.mean_hits,2),c:'num'},{v:num(s.expected,2),c:'num'},{v:s.n?nf.format(s.prize_hits)+' / '+num(s.prize_expected,1):'—',c:'num'},{v:s.best==null?'—':s.best,c:'num'}]));
  const rt=p.retrospective;
  if(rt){
    $('predretronote').textContent='Son '+nf.format(rt.targets)+' çekiliş ('+shortDate(rt.first)+' – '+shortDate(rt.last)+'), '+rt.pool[0]+'–'+rt.pool[1]+' aralığı. Her hedefte yöntem yalnızca önceki çekilişleri gördü. Bu bir simülasyondur; canlı kayıt yukarıdadır. Beklenen ikramiye kademesi sıklığı kolon başına '+pct(p.prize_probability)+'.';
    rowsOf($('predretro'),rt.summary.map(s=>[s.name||methodName(s.method),{v:nf.format(s.n),c:'num'},{v:num(s.mean_hits,2),c:'num'},{v:num(s.expected,2),c:'num'},{v:nf.format(s.prize_hits)+' / '+num(s.prize_expected,1),c:'num'},{v:s.holm_p==null?'—':num(s.holm_p,3),c:'num adv'},s.beats_expected?'Beklenenin anlamlı üstünde':'Beklenenden anlamlı farkı yok']));
  }
  const sel=$('mymethod'); if(sel.options.length<2)(p.order||[]).forEach(m=>{ const o=el('option',methodName(m)); o.value=m; sel.append(o); });
  renderMyColumns();
}
function myColumns(){ try{ const a=JSON.parse(localStorage.getItem('on-numara-mycols')||'[]'); return Array.isArray(a)?a.filter(c=>c&&validDay(c.target)&&Array.isArray(c.numbers)&&c.numbers.length===10):[]; }catch(e){ return []; } }
function saveMyColumns(a){ try{ localStorage.setItem('on-numara-mycols',JSON.stringify(a.slice(-200))); return true; }catch(e){ return false; } }
function renderMyColumns(){
  const by={}; validDraws().forEach(r=>by[r.day]=r); const cols=myColumns().slice().reverse();
  rowsOf($('mycolrows'),cols.length?cols.map(c=>{ const d=by[c.target]; const h=d&&PR?PR.hits(c.numbers,d.numbers):null; const del=el('button','Sil','btn ghost'); del.type='button'; del.addEventListener('click',()=>{ saveMyColumns(myColumns().filter(x=>x.id!==c.id)); renderMyColumns(); });
    return [new Date(c.at).toLocaleString('tr-TR',{dateStyle:'short',timeStyle:'short'})+' · '+(c.label||''),shortDate(c.target),colBalls(c.numbers,d&&d.numbers),h==null?'Çekiliş bekleniyor':h+' / 10'+(PRIZE_TIERS.includes(h)?' · ikramiye kademesi':''),del]; }):[[ 'Kayıtlı kolonun yok.','','','','' ]]);
}
$('predcsv').addEventListener('click',()=>{ const p=state&&state.predictions; if(!p)return; const rows=[['hedef','yontem','kolon','durum','isabet','ikramiye_kademesi','kayit_zamani','egitim_son_cekilis','kayit_kimligi']]; (p.records||[]).forEach(r=>rows.push([r.target_day,methodName(r.method),r.numbers.join(' '),PSTATUS[r.status]||r.status,r.hits??'',r.prize_tier?'evet':(r.hits==null?'':'hayir'),r.created_at,r.train_last_day,r.id])); download('on-numara-tahmin-kayitlari.csv',csvText(rows),'text/csv;charset=utf-8'); });
$('mycsv').addEventListener('click',()=>{ const by={}; validDraws().forEach(r=>by[r.day]=r); const rows=[['kayit','hedef','yontem','kolon','isabet']]; myColumns().forEach(c=>{ const d=by[c.target]; rows.push([new Date(c.at).toISOString(),c.target,c.label||'',c.numbers.join(' '),d&&PR?PR.hits(c.numbers,d.numbers):'']); }); download('on-numara-kolonlarim.csv',csvText(rows),'text/csv;charset=utf-8'); });
function nextAutoUpdate(){ const now=new Date(); for(let d=0;d<8;d++){ const base=new Date(Date.UTC(now.getUTCFullYear(),now.getUTCMonth(),now.getUTCDate()+d)); const w=base.getUTCDay(), slots=[[1,17]]; if(w===1||w===5)slots.push([9,17],[19,37],[21,7]);
    for(const [h,m] of slots){ const t=new Date(base); t.setUTCHours(h,m); if(t>now)return t; } } return null; }
$('mypredform').addEventListener('submit',ev=>{ ev.preventDefault(); if(!state||!PR)return setMsg('mypredstatus','Tahmin modülü yüklenemedi.','error');
  let lo,hi; try{ lo=parseIntegerField('mylo','En küçük'); hi=parseIntegerField('myhi','En büyük'); [lo,hi]=PR.checkPool(lo,hi); }catch(e){ return setMsg('mypredstatus',e.message,'error'); }
  const target=nextDrawDay(); if(!target)return setMsg('mypredstatus','Sıradaki çekiliş günü bulunamadı.','error');
  const m=$('mymethod').value, methods=m==='hepsi'?PR.ORDER:[m], cols=PR.predict(validDraws(),target,lo,hi,methods);
  myDraft={target,lo,hi,cols}; myRange=[lo,hi];
  $('mypredcols').replaceChildren(...methods.map(x=>predCard(methodName(x),cols[x],lo+'–'+hi+' aralığı · '+shortDate(target)+' çekilişi için')));
  setMsg('mypredstatus',longDate(target)+' çekilişi için '+methods.length+' kolon üretildi. Yalnızca bu tarihten önceki çekilişler kullanıldı.','ok');
  $('mypredsave').disabled=false; $('myretro').disabled=false; $('myretrowrap').hidden=true;
});
$('mypredsave').addEventListener('click',()=>{ if(!myDraft)return; const list=myColumns(), at=Date.now();
  Object.entries(myDraft.cols).forEach(([m,nums],i)=>list.push({id:at+'-'+i,at,target:myDraft.target,label:methodName(m)+' · '+myDraft.lo+'–'+myDraft.hi,numbers:nums}));
  const ok=saveMyColumns(list); setMsg('mypredstatus',ok?'Kolonlar bu cihaza kaydedildi.':'Tarayıcı kaydetmeye izin vermedi.',ok?'ok':'error'); if(ok)$('mypredsave').disabled=true; renderMyColumns(); });
$('myretro').addEventListener('click',()=>{ if(!PR||!state)return; const [lo,hi]=myRange; setMsg('mypredstatus','Geçmiş çekilişlerde deneniyor…');
  setTimeout(()=>{ const res=PR.retrospective(validDraws(),200,lo,hi); const pz=p=>p.filter(h=>PRIZE_TIERS.includes(h)).length;
    rowsOf($('myretrorows'),PR.ORDER.map(m=>{ const h=res[m]; return [methodName(m),{v:nf.format(h.length),c:'num'},{v:h.length?num(h.reduce((a,b)=>a+b,0)/h.length,2):'—',c:'num'},{v:nf.format(pz(h)),c:'num'}]; }));
    $('myretrowrap').hidden=false; setMsg('mypredstatus',lo+'–'+hi+' aralığı son '+nf.format((res[PR.ORDER[0]]||[]).length)+' çekilişte denendi. Beklenen ortalama isabet 2,75.','ok'); },20); });
$('colform').addEventListener('submit',ev=>{ ev.preventDefault(); if(!state)return; const [nums,err]=parseColumn($('colnums').value); if(err){ $('colwrap').hidden=true; return setMsg('colstatus',err,'error'); }
  const w=Number($('colwindow').value), all=validDraws(), rows=w?all.slice(-w):all, s=new Set(nums), dist=Array(11).fill(0); let best=null;
  rows.forEach(r=>{ const k=r.numbers.filter(n=>s.has(n)).length; dist[k]++; if(!best||k>best.k)best={k,day:r.day}; });
  const mean=rows.length?dist.reduce((a,c,i)=>a+c*i,0)/rows.length:null, prize=PRIZE_TIERS.reduce((a,k)=>a+dist[k],0);
  rowsOf($('colrows'),dist.map((c,i)=>[{v:i,c:'num'},{v:nf.format(c),c:'num'},{v:rows.length?pct(c/rows.length):'—',c:'num'},{v:pct((state.prob||[])[i]),c:'num'}]).reverse());
  $('colwrap').hidden=false;
  setMsg('colstatus',nf.format(rows.length)+' çekilişte ortalama '+num(mean,2)+' isabet (beklenen 2,75); '+nf.format(prize)+' kez ikramiye kademesi'+(best?'; en yüksek tekil isabet '+best.k+' / 10 ('+shortDate(best.day)+')':'')+'. Geçmiş sonuçlar gelecek hakkında bilgi vermez.','ok'); });

/* ---------- back to top ---------- */
{ const top=$('totop'); let ticking=false; const upd=()=>{ top.hidden=window.scrollY<900; ticking=false; };
  window.addEventListener('scroll',()=>{ if(!ticking){ ticking=true; requestAnimationFrame(upd); } },{passive:true});
  top.addEventListener('click',()=>{ window.scrollTo({top:0,behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth'}); const h=document.querySelector('h1'); if(h){ h.setAttribute('tabindex','-1'); h.focus({preventScroll:true}); } }); upd(); }

/* ---------- offline support (static hosting only) ---------- */


/* ---------- statistics laboratory ---------- */
function cmpBar(o,t){ const w=el('div',null,'cmp'); const m=Math.max(o||0,t||0,1e-9); const a=el('i',null,'o'); a.style.width=Math.round((o||0)/m*60)+'px'; a.title='Gözlenen'; const b=el('i',null,'t'); b.style.width=Math.round((t||0)/m*60)+'px'; b.title='Teorik'; w.append(a,b); return w; }
function renderStats(){
  const S=state.stats; if(!S)return;
  const st=S.structure||{};
  $('statscope').textContent=nf.format(S.n||0)+' çelişkisiz ön kayıt'+(S.first?' ('+shortDate(S.first)+' – '+shortDate(S.last)+')':'')+'; doğrulanmış kayıt: '+nf.format(S.verified_n||0)+'. Keşifsel analizdir, resmî doğrulama değildir.';
  $('structuremetrics').replaceChildren(
    metric('Tek sayı ortalaması',num(st.odd_mean),'Teorik '+num(st.odd_expected)),
    metric('1–40 ortalaması',num(st.low_mean),'Teorik '+num(st.low_expected)),
    metric('Ardışık çift ortalaması',num(st.consecutive_mean),'Teorik '+num(st.consecutive_expected)),
    metric('Toplam ortalaması',num(st.sum_mean,1),'Teorik '+num(st.sum_expected,1)+' ± '+num(st.sum_expected_sd,1)),
    metric('Toplamda gecikme-1',num(st.sum_lag1,3),'Bağımsızlıkta 0 civarı'));
  const dist=(id,rows)=>rowsOf($(id),(rows||[]).map(r=>[{v:r.k,c:'num'},{v:nf.format(r.count),c:'num'},{v:pct(r.observed),c:'num'},{v:pct(r.theory),c:'num'},cmpBar(r.observed,r.theory)]));
  dist('oddrows',st.odd); dist('lowrows',st.low);
  const C=S.chi_square||{}, E=S.entropy||{};
  kv('testskv',[['Ki-kare (79 serbestlik)',C.statistic!=null?num(C.statistic,2):'Yetersiz örneklem'],['p değeri',C.p_value!=null?num(C.p_value,4):null],
    ['Yorum',C.p_value==null?'En az 5 kayıt gerekir.':C.p_value<0.05?'Sayı sıklıkları eşit dağılımdan beklenenden fazla sapıyor; arşiv eksikliği veya veri hatası da olabilir.':'Sayı sıklıkları eşit dağılımla uyumlu.'],
    ['Entropi',E.bits!=null?num(E.bits,4)+' / '+num(E.max_bits,4)+' bit':null],['Entropi oranı',E.ratio!=null?pct(E.ratio):null],['Not','Çekilişin yerine koymadan yapılması hesaba katıldı.']]);
  const A=S.anomalies||{};
  $('anomalytext').textContent=A.status==='INSUFFICIENT_SAMPLE'?'Anomali taraması için en az 20 kayıt gerekir.':(A.flagged||[]).length?((A.flagged.length)+' sayı, 80 test için Holm düzeltmesinden sonra da beklenen orandan sapıyor. Bu bir tahmin değildir.'):'Holm düzeltmesinden sonra hiçbir sayı beklenen orandan anlamlı biçimde sapmıyor (en küçük düzeltilmiş p: '+num(A.smallest_p_holm,3)+').';
  rowsOf($('anomalyrows'),(A.flagged||[]).map(r=>[{v:r.number,c:'num'},{v:r.count,c:'num'},{v:num(r.z,2),c:'num'},{v:num(r.p_holm,4),c:'num'}]));
  const B=S.bayes||{numbers:[]};
  $('bayesnote').textContent='Önsel dağılım %27,5 merkezli ve '+num(B.prior&&B.prior.strength,0)+' gözlem ağırlığındadır. Aralıkların çoğunun %27,5’i içermesi beklenir; dar aralık daha çok veri demektir, gelecekte daha sık çıkacağı anlamına gelmez.';
  rowsOf($('bayesrows'),B.numbers.map(r=>[{v:r.number,c:'num'},{v:r.count,c:'num'},{v:pct(r.posterior_mean),c:'num'},pct(r.credible_95[0])+' – '+pct(r.credible_95[1]),{v:pct(r.prob_above_reference),c:'num'}]));
  const O=S.co_occurrence||{pairs:[],triples:[]};
  $('pairnote').textContent='Bir çiftin beklenen adedi '+num(O.pair_expected,1)+'. 3.160 çift içinde en yükseklerin beklenenden fazla olması doğaldır.';
  $('triplenote').textContent='Bir üçlünün beklenen adedi '+num(O.triple_expected,2)+'. 82.160 üçlü arasından en sık olanlar seçilmiştir.';
  rowsOf($('pairrows'),O.pairs.map(r=>[r.numbers.join(' – '),{v:r.count,c:'num'},{v:num(O.pair_expected,1),c:'num'}]));
  rowsOf($('triplerows'),O.triples.map(r=>[r.numbers.join(' – '),{v:r.count,c:'num'},{v:num(O.triple_expected,2),c:'num'}]));
  rowsOf($('yearrows'),(S.yearly||[]).slice().reverse().map(r=>[r.year,{v:r.n,c:'num'},{v:num(r.odd_mean),c:'num'},{v:num(r.sum_mean,1),c:'num'},{v:pct(r.entropy_ratio),c:'num'}]));
}

/* ---------- AI laboratory ---------- */
const MSTATUS={GATE_CLOSED:'Kapı kapalı: doğrulanmış veri yetersiz',LIBRARY_NOT_INSTALLED:'Kütüphane kurulu değil; kullanılmıyor',NOT_IMPLEMENTED:'Henüz uygulanmadı',REVIEW_REQUIRED:'İnceleme bekliyor'};
function renderAI(){
  const L=state.ai_lab; if(!L)return; const G=L.gate||{};
  $('aimetrics').replaceChildren(metric('Doğrulanmış kayıt',nf.format(L.verified),'Eğitim için en az '+nf.format(G.minimum||200)),metric('Eğitilmiş model',nf.format(L.trained_models||0)),metric('Kayıtlı yöntem',nf.format((L.models||[]).length)));
  $('aigate').textContent=G.status==='BLOCKED_INSUFFICIENT_VERIFIED_DATA'?'Model eğitimi kapalı. Arşivde '+nf.format(L.verified)+' doğrulanmış çekiliş var; en az '+nf.format(G.minimum||200)+' gerekir. Doğrulanmamış verilerle model eğitilmez; bu yüzden aşağıdaki hiçbir model eğitilmedi.':'Eğitim kapısı inceleme bekliyor; hiçbir model henüz eğitilmedi.';
  rowsOf($('airows'),(L.models||[]).map(m=>[m.name,m.family,MSTATUS[m.status]||m.status,{v:[m.train,m.validation,m.final_test].join(' / '),c:'num'},(m.features||[]).join(', ')||'—']));
}

/* ---------- Monte Carlo ---------- */
let worker=null, mcStarted=0;
function mcHistory(){ try{ return JSON.parse(localStorage.getItem('on-numara-mc')||'[]'); }catch(e){ return []; } }
function renderMCHistory(){ rowsOf($('mchistory'),mcHistory().map(h=>[new Date(h.at).toLocaleString('tr-TR'),{v:nf.format(h.trials),c:'num'},String(h.seed),{v:nf.format(h.hits10),c:'num'},{v:num(h.elapsed/1000,1)+' sn',c:'num'},h.fit])); }
function setMC(running){ $('mcrun').disabled=running; $('mccancel').disabled=!running; }
$('mcform').addEventListener('submit',ev=>{ ev.preventDefault(); if(!state)return;
  const parsed=parseNumberList($('mccolumn').value), column=parsed.numbers;
  if(parsed.invalid||column.length!==10||new Set(column).size!==10||column.some(n=>!Number.isSafeInteger(n)||n<1||n>80))return setMsg('mcstatus','Kolon için 1–80 arasında 10 farklı tam sayıyı boşluk, virgül veya noktalı virgülle ayır.','error');
  const trials=Number($('mctrials').value), seed=String($('mcseed').value).trim()||'0';
  if(worker)worker.terminate();
  try{ worker=new Worker('mc-worker.js'); }catch(e){ return setMsg('mcstatus','Tarayıcın arka plan hesaplamasını desteklemiyor.','error'); }
  setMC(true); $('mcbar').style.width='0%'; mcStarted=Date.now(); setMsg('mcstatus','Simülasyon başladı…');
  worker.onmessage=e=>{ const m=e.data;
    if(m.type==='progress'){ $('mcbar').style.width=(m.done/m.trials*100).toFixed(1)+'%'; setMsg('mcstatus',nf.format(m.done)+' / '+nf.format(m.trials)+' deneme · '+num(m.elapsed/1000,1)+' sn'); }
    else if(m.type==='done'){ simResult=m; renderProb(); setMC(false); worker.terminate(); worker=null;
      const fits=(state.prob||[]).filter((p,k)=>{ const ci=wilson(m.hits[k],m.trials); return ci&&p>=ci[0]&&p<=ci[1]; }).length;
      setMsg('mcstatus',nf.format(m.trials)+' deneme '+num(m.elapsed/1000,1)+' saniyede tamamlandı. 11 kategorinin '+fits+' tanesinde teorik değer Wilson %95 aralığının içinde. Bu bir uygunluk testi değildir; özellikle 10/10 gibi nadir olayları az denemeyle doğrulamaz.','ok');
      const h=mcHistory(); h.unshift({at:Date.now(),trials:m.trials,seed:m.seed,hits10:m.hits[10],elapsed:m.elapsed,fit:fits+' / 11'}); try{ localStorage.setItem('on-numara-mc',JSON.stringify(h.slice(0,10))); }catch(e){} renderMCHistory(); }
    else if(m.type==='error'){ setMC(false); setMsg('mcstatus',m.message,'error'); } };
  worker.onerror=()=>{ setMC(false); setMsg('mcstatus','Simülasyon beklenmedik biçimde durdu.','error'); };
  worker.postMessage({trials,seed,column});
});
$('mccancel').addEventListener('click',()=>{ if(worker){ worker.terminate(); worker=null; } setMC(false); setMsg('mcstatus','Simülasyon durduruldu.'); });

/* ---------- combination engine ---------- */
const comb=(n,k)=>{ if(k<0||k>n)return 0; let r=1; for(let i=1;i<=k;i++)r=r*(n-k+i)/i; return Math.round(r); };
let sysColumns=[];
function renderCombos(){
  const C=state.combinations; if(!C)return; const n=Number($('sysn').value); const t=(C.systems||[]).find(x=>x.n===n); if(!t)return;
  $('sysmetrics').replaceChildren(metric('Kolon sayısı',nf.format(t.columns),n+' sayıdan 10’lu'),metric('Herhangi bir kategori',pct(t.prob_any_category),'Bir çekilişte en az bir kolon'),metric('10 bilen kolon olasılığı',pct(t.categories[0].prob_at_least_one),odds(t.categories[0].prob_at_least_one)));
  rowsOf($('sysrows'),t.categories.map(r=>[{v:r.category+' bilen',c:'num'},{v:num(r.expected_columns,4),c:'num'},{v:pct(r.prob_at_least_one),c:'num'},{v:pct(r.single_column),c:'num'}]));
  const sel=$('sysdraw'); if(!sel.options.length){ const rows=validDraws().slice().reverse(); sel.replaceChildren(...rows.map(r=>{ const o=el('option',shortDate(r.day)+' · No '+(r.number??'—')); o.value=r.day; return o; })); }
}
$('sysn').addEventListener('change',()=>state&&renderCombos());
function* kComb(arr,k,start=0,prefix=[]){ if(prefix.length===k){ yield prefix.slice(); return; } for(let i=start;i<=arr.length-(k-prefix.length);i++){ prefix.push(arr[i]); yield* kComb(arr,k,i+1,prefix); prefix.pop(); } }
$('sysform').addEventListener('submit',ev=>{ ev.preventDefault(); if(!state)return;
  const parsed=parseNumberList($('sysnums').value), nums=parsed.numbers, out=$('sysresult'); out.hidden=true; $('syscsv').disabled=true;
  if(parsed.invalid)return setMsg('syshelp','Yalnızca tam sayıları boşluk, virgül veya noktalı virgülle ayır. Ondalık değer ve harf kullanma.','error');
  if(nums.length<10||nums.length>15)return setMsg('syshelp','10 ile 15 arasında sayı gir (şu an '+nums.length+').','error');
  if(nums.some(n=>n<1||n>80))return setMsg('syshelp','Sayılar 1 ile 80 arasında olmalı.','error');
  if(new Set(nums).size!==nums.length)return setMsg('syshelp','Aynı sayıyı iki kez giremezsin.','error');
  const sorted=[...nums].sort((a,b)=>a-b); sysColumns=[...kComb(sorted,10)]; setMsg('syshelp',nf.format(sysColumns.length)+' kolon oluşturuldu.','ok'); $('syscsv').disabled=false;
  const target=validDraws().find(r=>r.day===$('sysdraw').value); const box=el('div',null,'result');
  if(target){ const drawn=new Set(target.numbers), h=sorted.filter(n=>drawn.has(n)).length; const n=sorted.length;
    box.append(el('div',h+' / '+n,'big'),el('p',longDate(target.day)+' çekilişinde sistemindeki '+h+' sayı çıktı.'));
    const tb=el('tbody'); rowsOf(tb,PRIZE_TIERS.slice().reverse().map(k=>[{v:k+' bilen',c:'num'},{v:nf.format(comb(h,k)*comb(n-h,10-k)),c:'num'}]));
    const tbl=el('table'); const th=el('thead'); const tr=el('tr'); ['Kategori','Kolon sayısı'].forEach(x=>{ const c=el('th',x,'num'); c.scope='col'; tr.append(c); }); th.append(tr); tbl.append(th,tb); const sc=el('div',null,'scroll x'); sc.append(tbl); box.append(sc);
    const balls=el('div',null,'balls'); sorted.forEach(x=>balls.append(ball(x,drawn.has(x)?'hit':''))); box.append(el('h3','Sistem sayıların'),balls); }
  const cover=new Set(sysColumns.flat()).size; box.append(el('p','Kolonlar '+cover+' farklı sayıyı kapsar; iki kolonun ortalama ortak sayısı '+num(sysColumns.length>1?(10*9/(sorted.length-1)):10,2)+'. Kolonlar bağımsız değildir.','note'));
  out.replaceChildren(box); out.hidden=false;
});
$('syscsv').addEventListener('click',()=>{ if(!sysColumns.length)return; download('on-numara-sistem-'+today()+'.csv',csvText([['kolon','sayilar'],...sysColumns.map((c,i)=>[i+1,c.join(' ')])]),'text/csv;charset=utf-8'); });

/* ---------- backtesting ---------- */
const MNAME={uniform:'Tekdüze referans',frequency:'Frekans',recency:'Yakınlık ağırlıklı',logistic:'Lojistik regresyon'};
function renderBacktest(){
  const W=state.walk_forward; if(!W)return;
  $('btconclusion').textContent=(W.beats_uniform&&W.beats_uniform.length?'Bazı yöntemler düzeltmeden sonra tekdüze referanstan iyi puan aldı; bu bağımsız tekrar gerektiren bir ipucudur, tahmin değildir.':'Holm düzeltmesinden sonra hiçbir yöntem tekdüze referansı geçemedi.')+' '+nf.format(W.n)+' keşifsel kayıt, '+nf.format(W.tests)+' test.'+(state.walk_forward_verified?'':' Doğrulanmış veriyle çalıştırılmadı: yeterli doğrulanmış kayıt yok.');
  const rows=[]; (W.runs||[]).forEach(r=>{ const win=r.config.window==='expanding'?'Genişleyen':'Kayan '+r.config.size; (r.methods||[]).forEach(m=>{ const d=m.brier_diff; rows.push([win,MNAME[m.method]||m.method,{v:nf.format(m.targets),c:'num'},{v:num(m.mean_brier,5),c:'num'},m.method==='uniform'?'Referans':d==null?'—':(d<0?'Daha iyi':'Daha kötü')+' ('+(d>0?'+':'')+num(d,6)+')',{v:m.p_brier_holm!=null?num(m.p_brier_holm,4):'—',c:'num'},{v:num(m.mean_hits,3)+' / '+num(m.expected_hits,2),c:'num'}]); }); });
  rowsOf($('btrows'),rows);
  $('btnote').textContent='Brier farkı negatifse yöntem referanstan iyi, pozitifse kötüdür. Küçük p değeri yalnızca farkın rastlantı olmadığını söyler; yön “Referansa göre” sütunundadır. Ortalama isabet, en yüksek olasılıklı 10 sayının çekilişte kaç tanesinin çıktığıdır; tekdüze beklenti 2,75’tir.';
}

/* ---------- research memory ---------- */
const KIND={stats:'İstatistik raporu',walk_forward:'Walk-forward backtest'};
function renderExperiments(){
  const X=state.experiments||[];
  rowsOf($('exprows'),X.map(e=>{ const r=e.result||{}; const summary=e.kind==='walk_forward'?(r.conclusion==='No method beat the uniform reference after correction.'?'Hiçbir yöntem referansı geçemedi':'Bağımsız tekrar gerektiren ipucu')+' · '+nf.format(r.tests||0)+' test':e.kind==='stats'?('n='+nf.format(r.n||0)+', ki-kare p='+num(r.chi_square&&r.chi_square.p_value,3)+', anomali '+(r.anomalies||0)):JSON.stringify(r).slice(0,80);
    return [KIND[e.kind]||e.kind,e.method_version,String(e.data_sha256).slice(0,12)+'…',summary,e.created?new Date(e.created).toLocaleString('tr-TR'):'—']; }));
  $('expnote').textContent=MODE==='static'?'Web sürümü, yayınlanan veri sürümünün deneylerini gösterir. Kalıcı ve değiştirilemez geçmiş yerel uygulamanın SQLite veritabanında tutulur.':'Kayıtlar yerel SQLite veritabanında değiştirilemez biçimde saklanır.';
}

/* ---------- system ---------- */
function chip(text,kind){ return el('span',text,'chip '+(kind||'')); }
function renderSystem(){
  const Q=state.quality||{}, age=Q.days_since_latest;
  const health=$('health'); health.replaceChildren(
    chip(age==null?'Son çekiliş bilinmiyor':age<=4?'Arşiv güncel ('+age+' gün önce)':'Son kayıt '+age+' gün önce',age!=null&&age<=4?'ok':'warn'),
    chip((Q.structural_invalid||[]).length?'Yapısal hata var':'Yapısal kontroller geçti',(Q.structural_invalid||[]).length?'bad':'ok'),
    chip(nf.format(state.verified||0)+' doğrulanmış kayıt',state.verified?'ok':'warn'),
    chip('Model: '+((state.ai_lab&&state.ai_lab.trained_models)?'eğitildi':'eğitilmedi (kapı kapalı)'),''),
    chip(nf.format((state.experiments||[]).length)+' araştırma kaydı',''));
  $('sysstatus').replaceChildren(
    metric('Sürüm','v'+(state.release_version||'—')),
    metric('Veri üretimi',state.generated_at?new Date(state.generated_at).toLocaleString('tr-TR',{dateStyle:'short',timeStyle:'short'}):'—'),
    metric('Bu yıl nominal eksik',nf.format((Q.current_year_nominal_missing||[]).length),'Pzt/Cuma takvimine göre'),
    metric('Çelişkili kayıt',nf.format((Q.conflicted||[]).length)));
  const swState=!('serviceWorker' in navigator)?'Tarayıcı desteklemiyor':MODE!=='static'?'Yerel uygulamada kapalı':navigator.serviceWorker.controller?'Etkin':'Kuruluyor veya kapalı';
  kv('systemkv',[['Bağlantı',navigator.onLine?'Çevrimiçi':'Çevrimdışı'],['Çevrimdışı destek',swState],['Veri seti özeti',state.dataset_sha256?String(state.dataset_sha256).slice(0,16)+'…':null],['Bu yıl eksik tarihler',(Q.current_year_nominal_missing||[]).slice(-6).map(shortDate).join(', ')||'Yok'],['Takvim notu','Nominal Pazartesi/Cuma takvimi; iptal ve resmî tatiller doğrulanmadı.'],
    ['Otomatik güncelleme','Her gece 04:17; Pazartesi ve Cuma 12:17, 22:37 ve 00:07 (İstanbul). GitHub zamanlaması birkaç dakika kayabilir.'],
    ['Sıradaki otomatik güncelleme',(()=>{ const t=nextAutoUpdate(); return t?t.toLocaleString('tr-TR',{dateStyle:'short',timeStyle:'short',timeZone:'Europe/Istanbul'}):null; })()],
    ['Tahmin kayıt defteri',state.predictions?nf.format(state.predictions.record_count||0)+' kolon · zincir '+(state.predictions.chain_verified?'doğrulandı':'doğrulanamadı')+' · son kayıt '+String(state.predictions.chain_head||'').slice(0,12)+'…':null]]);
}

/* ---------- offline support and updates (static hosting only) ---------- */
function showOffline(){ const offline=!navigator.onLine||offlineCopy; $('offlinebanner').classList.toggle('show',offline); if(state&&state.generated_at)$('offlinetext').textContent=(offlineCopy&&navigator.onLine?'Sunucuya ulaşılamadı; tarayıcı önbelleğindeki son arşiv kopyası gösteriliyor (':'Son kaydedilen arşiv kopyası gösteriliyor (')+new Date(state.generated_at).toLocaleString('tr-TR',{dateStyle:'short',timeStyle:'short'})+').'; if(state)try{renderSystem();}catch(e){} }
window.addEventListener('online',()=>{ load(); }); window.addEventListener('offline',showOffline); showOffline();
let swReg=null;
if(MODE==='static'&&'serviceWorker' in navigator&&(location.protocol==='https:'||location.hostname==='localhost')){
  window.addEventListener('load',()=>navigator.serviceWorker.register('sw.js').then(reg=>{ swReg=reg;
    const watch=w=>{ if(!w)return; w.addEventListener('statechange',()=>{ if(w.state==='installed'&&navigator.serviceWorker.controller)$('updatebanner').classList.add('show'); }); };
    if(reg.waiting&&navigator.serviceWorker.controller)$('updatebanner').classList.add('show');
    reg.addEventListener('updatefound',()=>watch(reg.installing));
  }).catch(()=>{}));
  let reloading=false; navigator.serviceWorker.addEventListener('controllerchange',()=>{ if(reloading)return; if($('updatebanner').classList.contains('show')){ reloading=true; location.reload(); } });
}
$('applyupdate').addEventListener('click',()=>{ if(swReg&&swReg.waiting)swReg.waiting.postMessage({type:'SKIP_WAITING'}); else location.reload(); });
$('checkupdate').addEventListener('click',async()=>{ if(!swReg){ setMsg('updatestatus',MODE==='static'?'Çevrimdışı destek henüz etkin değil.':'Yerel uygulamada güncelleme denetimi gerekmez.'); return; } setMsg('updatestatus','Denetleniyor…'); try{ await swReg.update(); await refresh(); setMsg('updatestatus',swReg.waiting?'Yeni sürüm hazır; yukarıdaki Yenile düğmesini kullan.':'En güncel sürümü kullanıyorsun.','ok'); }catch(e){ setMsg('updatestatus','Denetlenemedi: '+e.message,'error'); } });

})();
