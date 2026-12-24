'use strict';
const {createInterface}=require('node:readline');
const {structure}=require('../../lib/structure');
const {science}=require('../../lib/science');
const {reviseObservations}=require('../../lib/observation');
const assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const digest=s=>createHash('sha256').update(s).digest('hex');
const slice=(text,range)=>text.slice(...range);
const inside=(r,x)=>x[0]<=r.start&&r.start<r.end&&r.end<=x[1];
function judge(text){
  const doc=structure(text),raw=science(doc),next=reviseObservations(doc,raw);
  return {doc,raw:raw.findings,next:next.findings};
}
function modified(text,p){
  const a=slice(text,p.target);
  if(a!==slice(text,p.match))return {skip:'notation'};
  const z=/^((?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+))\s*([^\d±()[\]{}]*)$/u.exec(a);
  if(!z||!Number.isFinite(Number(z[1]))||Number(z[1])<=0)return {skip:'form'};
  for(const [lo,hi] of [p.target,p.match]){
    const left=text.slice(Math.max(0,lo-54),lo);
    const right=text.slice(hi,hi+24);
    if(/(?:[~≈≤≥<>∼±−]|\d\s*[-–—]|\\(?:sim|approx)|\b(?:from|up to|around|approximately|about|near|nearly|almost|roughly|on the order of|at most|at least|beyond|above|below|over|under|less than|more than|as high as|as low as|exceed(?:s|ing|ed)?|approach(?:es|ing|ed)?|greater than|larger than|smaller than|between))\s*[$\s]*$/i.test(left)||
       /^\s*(?:±|[–−—-]\s*\d|\bto\s+\d|\(\d+\)|×)/u.test(right))return {skip:'qualifier'};
  }
  const replacement=a.replace(/[1-9]/,c=>c==='1'?'2':String(Number(c)-1));
  const x=text.slice(0,p.target[0])+replacement+text.slice(p.target[1]);
  assert.equal(x.length,text.length);
  assert.notEqual(digest(x),digest(text));
  return {x};
}
function getResult(t,p){
  const {raw,next}=judge(t);
  const hits=raw.filter(v=>v.rule==='abstract-value'&&v.anchor.start===p.target[0]&&v.anchor.end===p.target[1]);
  if(hits.length!==1)return {before:'missing',after:'missing',same:false,bad:0};
  const f=hits[0],z=next.find(r=>r.id===f.id);
  const body=z.evidence.find(r=>r.label==='Body statement'),r=z.evidence.find(r=>r.label==='Body quantity');
  assert.deepEqual(z.anchor,f.anchor);
  assert.deepEqual(z.evidence.slice(0,f.evidence.length),f.evidence);
  assert.equal(z.arithmetic,f.arithmetic);
  const same=r&&body&&p.match[0]===r.start&&p.match[1]===r.end&&body.start===p.passage[0]&&body.end===p.passage[1];
  const bounds=[body.start,body.end];
  const links=z.evidence.slice(f.evidence.length),common=z.contextReview?.shared||[];
  const bad=links.filter(v=>!(inside(v,p.abstract)||inside(v,bounds))||!t.slice(v.start,v.end).trim()).length+
    common.filter(v=>!inside(v.abstract,p.abstract)||!inside(v.body,bounds)).length;
  assert.ok(z.status===f.status||z.status==='insufficient'&&f.status==='conflict'&&z.contextReview);
  return {before:f.status,after:z.status,same,reason:z.contextReview?.code,positions:links.map(x=>[x.start,x.end]),bad};
}
function one({text,paper,pair}){
  assert.equal(paper,pair.paper);
  const t=k=>slice(text,pair[k]);
  assert.equal(digest(JSON.stringify({a:t('abstract'),b:t('passage'),q:t('target'),r:t('match')})),pair.pairHash);
  const v=getResult(text,pair);
  assert.equal(v.same,true);
  const m=v.before==='supported'&&pair.label==='supported'?modified(text,pair):{skip:'support'};
  const trial=m.skip?m:{hash:digest(m.x),...getResult(m.x,pair)};
  return {key:pair.key,i:pair.i,label:pair.label,...v,trial};
}
function controls(){
  const out=[];
  for(const file of ['quantity-checks','claim-context']){
    for(const [id,a,b,w,target] of require('../../test/fixtures/'+file+'.json')){
      const text='## Abstract\n'+a+'\n\n## Results\n'+b;
      const {raw,next}=judge(text);
      const match=v=>v.rule==='abstract-value'&&text.slice(v.anchor.start,v.anchor.end)===w;
      const get=arr=>arr.find(match)?.status;
      if(get(raw)!=='conflict'||target!=='conflict')continue;
      out.push({file,id,before:get(raw),after:get(next)});
    }
  }
  return out;
}
if(process.argv.includes('--controls'))console.log(JSON.stringify(controls()));
else (async()=>{
  for await(const raw of createInterface({input:process.stdin,crlfDelay:Infinity}))
    console.log(JSON.stringify(one(JSON.parse(raw))));
})().catch(e=>{console.error(e);process.exitCode=1;});
