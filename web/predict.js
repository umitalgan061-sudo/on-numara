/* On Numara prediction methods: exact mirror of prediction_engine.py (tahmin-v1).
   Each method sees only draws dated strictly before the target and returns 10 sorted numbers
   from the chosen range. Same tie rules and random stream as the Python ledger. */
(function(g){
'use strict';
const N=80,K=22,PICK=10,DECAY=0.9659363289248456,PRIOR=5.5;
const ORDER=['sicak','egilim','gecikme','dengeli','ortak','rastgele'];
const NAMES={sicak:'Sıcak sayılar (son 100 çekiliş frekansı)',egilim:'Eğilim (yakın çekilişlere ağırlık)',gecikme:'Gecikme (en uzun süredir çıkmayanlar)',dengeli:'Dengeli karma (her bantta 2 sayı)',ortak:'Ortak kolon (dört yöntemin en çok seçtiği sayılar)',rastgele:'Rastgele kontrol kolonu'};
function fnv1a(text){ let h=0x811c9dc5; for(const b of new TextEncoder().encode(text)){ h^=b; h=Math.imul(h,0x01000193)>>>0; } return h>>>0; }
function mulberry32(a){ return function(){ a|=0; a=a+0x6D2B79F5|0; let t=Math.imul(a^a>>>15,1|a); t=t+Math.imul(t^t>>>7,61|t)^t; return ((t^t>>>14)>>>0)/4294967296; }; }
function top(scores,pool,k=PICK){ return pool.slice().sort((a,b)=>(scores[b]-scores[a])||(a-b)).slice(0,k).sort((a,b)=>a-b); }
function counts(train){ const c=new Array(N+1).fill(0); for(const r of train)for(const x of r.numbers)c[x]++; return c; }
const M={
  sicak(train,pool){ const rec=train.slice(-100), c=counts(rec), n=rec.length, s={}; for(const x of pool)s[x]=(c[x]+PRIOR)/(n+20); return top(s,pool); },
  egilim(train,pool){ const w=new Array(N+1).fill(0); let tot=0, f=1; const rec=train.slice(-300); for(let age=0;age<rec.length;age++){ const r=rec[rec.length-1-age]; tot+=f; for(const x of r.numbers)w[x]+=f; f*=DECAY; } const s={}; for(const x of pool)s[x]=(w[x]+PRIOR)/(tot+20); return top(s,pool); },
  gecikme(train,pool){ const last={}; train.forEach((r,i)=>r.numbers.forEach(x=>last[x]=i)); const n=train.length, s={}; for(const x of pool)s[x]=n-(x in last?last[x]:-1); return top(s,pool); },
  dengeli(train,pool){ const c=counts(train), n=train.length, s={}; for(const x of pool)s[x]=(c[x]+PRIOR)/(n+20); const p=pool.slice().sort((a,b)=>a-b), size=p.length; let out=[]; for(let b=0;b<5;b++){ out=out.concat(top(s,p.slice(Math.floor(b*size/5),Math.floor((b+1)*size/5)),2)); } return out.sort((a,b)=>a-b); },
  ortak(train,pool,target){ const votes={}; for(const x of pool)votes[x]=0; for(const m of ['sicak','egilim','gecikme','dengeli'])for(const x of M[m](train,pool,target))votes[x]++; const rec=train.slice(-100), c=counts(rec), n=rec.length, heat={}; for(const x of pool)heat[x]=(c[x]+PRIOR)/(n+20); return pool.slice().sort((a,b)=>(votes[b]-votes[a])||(heat[b]-heat[a])||(a-b)).slice(0,PICK).sort((a,b)=>a-b); },
  rastgele(train,pool,target){ const p=pool.slice().sort((a,b)=>a-b), rnd=mulberry32(fnv1a(target+'|rastgele|'+p[0]+'-'+p[p.length-1])), arr=p.slice(); for(let i=arr.length-1;i>0;i--){ const j=Math.floor(rnd()*(i+1)); [arr[i],arr[j]]=[arr[j],arr[i]]; } return arr.slice(0,PICK).sort((a,b)=>a-b); }
};
function checkPool(lo,hi){ lo=Number(lo); hi=Number(hi); if(!Number.isInteger(lo)||!Number.isInteger(hi)||lo<1||hi>N||lo>=hi||hi-lo+1<PICK)throw new Error('Sayı aralığı 1–80 içinde olmalı ve en az 10 sayı içermeli.'); return [lo,hi]; }
function clean(rows){ return rows.filter(r=>Array.isArray(r.numbers)&&r.numbers.length===K&&new Set(r.numbers).size===K&&r.numbers.every(x=>Number.isInteger(x)&&x>=1&&x<=N)).slice().sort((a,b)=>a.day<b.day?-1:a.day>b.day?1:0); }
function predict(rows,target,lo=5,hi=41,methods=ORDER){ [lo,hi]=checkPool(lo,hi); const train=clean(rows).filter(r=>r.day<target), pool=[]; for(let x=lo;x<=hi;x++)pool.push(x); const out={}; for(const m of methods)out[m]=M[m](train,pool,target); return out; }
function hits(col,nums){ const s=new Set(nums); return col.filter(x=>s.has(x)).length; }
function retrospective(rows,last=200,lo=5,hi=41,minTrain=100){ [lo,hi]=checkPool(lo,hi); const r=clean(rows), pool=[]; for(let x=lo;x<=hi;x++)pool.push(x); const res={}; ORDER.forEach(m=>res[m]=[]); for(let i=Math.max(minTrain,r.length-last);i<r.length;i++){ const train=r.slice(0,i); for(const m of ORDER)res[m].push(hits(M[m](train,pool,r[i].day),r[i].numbers)); } return res; }
const api={ORDER,NAMES,PICK,predict,hits,retrospective,checkPool,fnv1a,mulberry32};
if(typeof module!=='undefined'&&module.exports)module.exports=api; else g.OnNumaraPredict=api;
})(typeof self!=='undefined'?self:this);
