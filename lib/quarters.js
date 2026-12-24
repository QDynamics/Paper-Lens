'use strict';

const {bodyValue}=require('./signals');
const {contrast}=require('./contrast');
const profile=require('./body-statistics.json')['120'];
const reference=require('./quarter-reference.json');
const {plan,read}=require('./quarter-plan');

// Only the portable phrasing estimator passed the finer-target experiment.
// Cache text-derived values, never offsets or neighboring relationships.
function prepareTargets(blocks,cache){
  const started=performance.now();
  blocks=blocks.filter(b=>!b.unmatched);
  const body=blocks.reduce((n,b)=>n+(b.eligible&&b.ref==='body'?b.n:0),0);
  const whole=blocks.filter(b=>b.eligible&&b.ref==='body'&&b.n===120).length;
  const base={method:reference.method,body,windows:whole,minimum:reference.minimum,calibration:reference.calibration};
  if(whole<base.minimum)return {...base,state:'too-short',targets:[],contexts:[],evaluated:0,elapsed:performance.now()-started};
  const batch=plan(blocks);
  const used=new Set(batch.targets.flatMap(t=>t.contexts.map(([i])=>i)));
  const ids=new Map(),contexts=[],raw=[];
  let evaluated=0;
  for(const [i,r] of batch.inputs.entries()){
    if(!used.has(i))continue;
    let value=cache?.get(r.text);
    if(value==null){
      value=bodyValue(r.text,contrast(r.text,profile))?.raw;
      if(!Number.isFinite(value))throw Error('Missing offline input for the 30-word view.');
      if(cache&&r.text.length<12000){
        if(cache.size>=4096)cache.delete(cache.keys().next().value);
        cache.set(r.text,value);
      }
      evaluated++;
    }
    raw[i]=value;
    ids.set(i,contexts.length);
    contexts.push({slot:r.slot,offset:r.offset,start:r.start,end:r.end,raw:value});
  }
  const targets=batch.targets.map(t=>{
    const {single,rolling}=read({...t,neighbors:[]},raw);
    return {slot:t.slot,quarter:t.quarter,start:t.start,end:t.end,single,raw:rolling,
      contexts:t.contexts.map(([id,weight])=>[ids.get(id),weight])};
  });
  return {...base,state:'experimental',contexts,targets,evaluated,elapsed:performance.now()-started};
}

function targetsView(study,budget='p05',locate=null){
  if(!study)return null;
  if(!['p05','p01'].includes(budget))throw Error('Unknown target setting.');
  const {cutoff,single,...validation}=reference.measured[budget];
  const notes='Optional portable comparison. Targets partition complete body windows. Sentences can cross targets. This reference is independent of the main scores and the Physics setting. No introduction-specific localization estimate.';
  const base={...study,budget,notes};
  if(study.state==='too-short')return {...base,total:0,above:null,aboveWords:null};
  const targets=study.targets.map(t=>({...t,...locate?.(t),above:t.raw>cutoff,
    singleAbove:t.single>single,near:Math.abs(t.raw-cutoff)<.1}));
  const above=targets.reduce((n,t)=>n+Number(t.above),0);
  const contexts=locate?study.contexts.map(r=>({...r,...locate(r)})):study.contexts;
  return {...base,cutoff,single,validation,targets,contexts,total:30*targets.length,above,
    aboveWords:30*above,fraction:above/targets.length};
}
module.exports={prepareTargets,targetsView};
