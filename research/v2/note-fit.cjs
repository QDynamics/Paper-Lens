'use strict';
// Fixed pooled direction on the OLD 40 matched papers only. The assignment and
// outcomes of the new study are deliberately not inputs to this program.
const {readFileSync,existsSync,writeFileSync}=require('node:fs');
const {gunzipSync}=require('node:zlib');
const {createHash}=require('node:crypto');
const {join}=require('node:path');
const assert=require('node:assert/strict');
const {roles,fit,similarity}=require('./note-pattern.cjs');
const {bodyValue,reference}=require('../../lib/signals');
const args=process.argv.slice(2),root=args[0],check=args.includes('--check');
const sha=value=>createHash('sha256').update(value).digest('hex');
function rows(buf){return buf.toString('utf8').trimEnd().split(/\r?\n/).map(s=>JSON.parse(s));}
function restore(part){return rows(readFileSync(join(root,part,'windows.jsonl')));}
function freeze(name,value){
  const file=join(__dirname,'measurement',name);
  const out=JSON.stringify(value)+'\n';
  if(check||existsSync(file))assert.ok(sha(readFileSync(file))===sha(out),'Inconsistent output '+name);
  else writeFileSync(file,out,{flag:'wx'});
  return sha(out);
}
const temporal=new Map(restore('temporal').map(x=>[sha(x.text),x.text]));
const pilot=new Map(restore('matched-study').map(x=>[x.id,x.text]));
const source=join(__dirname,'results','temporal-scores.jsonl.gz');
const dataset=rows(gunzipSync(readFileSync(source)));
const old=JSON.parse(readFileSync(join(__dirname,'matched-drafts.json')));
assert.equal(new Set(old.map(x=>x.paper)).size,40);
const supports=roles.map(role=>{
  const path=role==='abstract'?'app':'equal';
  const pairs=old.map(p=>['original','generated'].map(origin=>{
    const text=pilot.get([p.paper,role,origin,path].join('-'));
    assert.ok(text);return text;
  }));
  const early=[],later=[];
  for(const p of dataset){
    if(!['early','later'].includes(p.part)||p.fitted||p.prior)continue;
    for(const v of p.views){
      if(role!==v.origin||!v.complete)continue;
      if(role==='abstract'?v.size!==0||v.n<80||v.n>360:v.size!==120||v.n!==120)continue;
      const t=temporal.get(v.hash);assert.ok(t);
      const values={...v.values};
      if(role!=='abstract'){
        delete values.rank;
        values.cross=bodyValue(t,values.contrast,0,'cross').raw;
      }
      (p.part==='early'?early:later).push({paper:p.paper,hash:v.hash,n:v.n,values});
    }
  }
  for(const set of [early,later])assert.equal(new Set(set.map(x=>x.paper)).size,set.length);
  return [role,{pairs,early,later}];
});
const data=Object.fromEntries(supports);
const spec=fit(Object.fromEntries(supports.map(([role,x])=>[role,{pairs:x.pairs,early:x.early.map(z=>temporal.get(z.hash))}])));
const meta={pilot:40,receipts:{},calibration:{}};
for(const src of ['note-pattern.cjs','note-fit.cjs','matched-drafts.json','matched-input.cjs','results/temporal-scores.jsonl.gz']){
  meta.receipts[src]=sha(readFileSync(join(__dirname,src)));
}
for(const role of roles){
  const {pairs,early,later}=data[role];
  const cfg=meta.calibration[role]={n:early.length,holdout:later.length,pilotHash:sha(JSON.stringify(pairs)),methods:{}};
  for(const r of [...early,...later]){
    r.values.note=similarity(temporal.get(r.hash),role,spec).raw;
    assert.ok(Object.values(r.values).every(Number.isFinite));
  }
  const key=role+(role==='abstract'?0:120),kind=role==='abstract'?'abstract':'body';
  for(const method of Object.keys(early[0].values)){
    const v=early.map(x=>x.values[method]).sort((a,b)=>b-a);
    const target=cfg.methods[method]={common:{},physics:{}};
    for(const [budget,tail] of [['p05',.05],['p01',.01]]){
      target.common[budget]=v[Math.floor(v.length*tail)];
      if(method!=='note')target.physics[budget]=reference(0,kind,method,budget,key).threshold;
      assert.ok(v.filter(x=>x>target.common[budget]).length<=Math.floor(v.length*tail));
    }
  }
  delete data[role].pairs;
  console.log(role,'pairs',pairs.length,'early',early.length,'later',later.length,'terms',spec[role].length);
}
meta.controlScores=freeze('control-scores.json',data);
meta.weights=freeze('direction.json',spec);
console.log('Receipt',freeze('calibration.json',meta));
