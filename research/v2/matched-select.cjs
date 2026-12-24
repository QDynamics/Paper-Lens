'use strict';
const {createInterface}=require('node:readline');
const {norm}=require('./ledger-input.cjs');
const {protect}=require('../../lib/prose');
const {structure,compact,wordPattern}=require('../../lib/structure');
const refs=new Map(),previous=new Set(),rows=[];
const N=18;
const instrument=process.argv.includes('--instrument');
function track(t,store){
  const words=norm(protect(t,'plain').text);
  for(let i=N-1;i<words.length;i++){
    const fragment=words.slice(i+1-N,i+1).join(' ');
    previous.add(words[i]);
    if(!refs.has(fragment))refs.set(fragment,new Set());
    refs.get(fragment).add(store);
  }
}
function inspect(item){
  const d=structure(item,'plain');
  const txt=d.masked,words=Array.from(txt.matchAll(wordPattern));
  const head=words.length>=120?compact(txt.slice(words[0].index,words[119].index+words[119][0].length)):'';
  return {n:words.length,head};
}
function prepare(r){
  const result={paper:r.paper};
  if(instrument)for(const v of r.controls)track(v,r.paper);
  const a=inspect(r.abstract),b=inspect(r.introduction);
  if(a.n<(instrument?120:90)||a.n>260||!b.head)return {...result,status:'role length'};
  const idx=r.figures.findIndex(x=>{
    const c=inspect(x);
    return c.head&&/\b(?:Fig(?:ure)?)\.?[\s~]*[0-9]+/i.test(c.head);
  });
  if(idx<0)return {...result,status:'no complete linked figure paragraph'};
  const targets=[r.abstract,r.introduction,r.figures[idx]];
  for(const t of targets)track(t,r.paper);
  return {...result,status:'ok',idx};
}
async function run(){
  let n=0;
  for await(const line of createInterface({input:process.stdin,crlfDelay:Infinity})){
    const r=JSON.parse(line);
    if(r.reference){
      const words=norm(protect(r.text,r.reference==='historical'?'plain':'auto').text);
      if(r.reference==='dev'){
        const m=Math.floor((words.length-120)/2);words.splice(m+120);words.splice(0,m);
      }
      for(let i=N-1;i<words.length;i++){
        if(!previous.has(words[i]))continue;
        const set=refs.get(words.slice(i+1-N,i+1).join(' '));
        if(set)for(const id of set)matched.add(id);
      }
      if(++n%10000===0)console.error(n,'reference texts');
      continue;
    }
    if(n)throw Error('Candidate after reference');
    rows.push(prepare(r));
  }
  for(const r of rows)if(r.status==='ok'&&matched.has(r.paper))r.status='prior overlap';
  for(const set of refs.values())if(set.size>1)for(const id of set)related.add(id);
  for(const r of rows)if(r.status==='ok'&&related.has(r.paper))r.status='candidate overlap';
  if(instrument)for(const r of rows)r.reused=matched.has(r.paper)||related.has(r.paper);
  if(!n||!rows.length)throw Error('Missing reference or candidates');
  console.log(JSON.stringify(rows));
}
const matched=new Set(),related=new Set();
run().catch(e=>{console.error(e);process.exitCode=1;});
