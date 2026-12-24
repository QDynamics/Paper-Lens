'use strict';
const path=require('node:path');
const {readFileSync}=require('node:fs');
const {gunzipSync}=require('node:zlib');
const {deepEqual,equal,ok}=require('node:assert/strict');
const {grouped}=require('../../lib/aggregate');
const {reference}=require('../../lib/signals');
const store=require('./results/paper-runtime.json');
const joint=require('./results/paper-summary.json');
const load=f=>gunzipSync(readFileSync(path.join(__dirname,'results','paper-'+f+'.jsonl.gz'))).toString().trim().split('\n').map(l=>JSON.parse(l));
const views=load('views');
const forbidden=new Set(views.filter(v=>Object.values(v.overlap).some(Boolean)).map(v=>v.paper));
const key=r=>r.paper+'-'+r.origin;
const lookup=new Map(views.map(v=>[key(v),[]]));
const ledger=load('scores');
for(const row of ledger)lookup.get(key(row)).push(row);
equal(ledger.length,joint.n);
let verified=0,counts=0;
for(const method of ['quick','desklib','luca'])for(const domain of ['physics','general'])for(const budget of ['p05','p01']){
  const tag=method+'-'+domain;
  const results={};
  for(const v of views){
    if(forbidden.has(v.paper))continue;
    const group=v.part==='idm'?'idm-'+v.origin:v.part;
    const rows=lookup.get(key(v)).map(r=>{
      const raw=method==='quick'?r.raw:r[method],engine=method==='quick'?r.quick:method;
      const check=reference(raw,r.ref,engine,budget,domain==='physics'?r.role:null);
      return {id:r.id,n:r.n,kind:r.kind,engine,role:r.role,ref:r.ref,check,complete:r.complete,clipped:r[method+'_clip']};
    });
    for(const matched of [false,true]){
      const included=matched?rows.filter(x=>x.complete):rows;
      for(const r of grouped(included,{domain,budget})){
        if(v.part==='idm'&&r.role==='figure')continue;
        if(['too-short','no-windows'].includes(r.state))continue;
        ok(['experimental','limited-reference'].includes(r.state));
        const key=[r.role,group,String(matched)].join('|');
        const sample=results[key]??={n:0,any:0,aggregate:0,mean:0,upper:0};
        sample.n++;sample.any+=Number(r.hits>0);sample.aggregate+=Number(r.above);
        if(matched&&r.state==='experimental'){
          const cut=joint.cutoffs[r.role].estimates[tag][budget];
          sample.mean+=Number(r.mean>cut.mean);
          sample.upper+=Number(r.upper>cut.upper);
        }
        counts++;
      }
    }
  }
  for(const [k,sample] of Object.entries(results)){
    const [role,group,match]=k.split('|');
    const e=store[role][tag][budget];
    const m=match==='true'?joint.screened[role].sample[group].methods[tag][budget]:e.samples[group];
    if(match==='true'){
      deepEqual(m.any.slice(0,2),[sample.any,sample.n],k+' joint');
      if(m.fraction){
        deepEqual(m.fraction.slice(0,2),[sample.aggregate,sample.n]);
        for(const name of ['upper','mean'])deepEqual(m[name].slice(0,2),[sample[name],sample.n]);
      }
    }else{
      deepEqual(m.any.slice(0,2),[sample.any,sample.n],k+' direct');
      if(m.aggregate)deepEqual(m.aggregate.slice(0,2),[sample.aggregate,sample.n]);
    }
    verified++;
  }
}
console.log({verified,counts,windows:ledger.length,views:views.length});
