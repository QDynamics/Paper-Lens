'use strict';
// Use the same optional comparison, sentence alignment and cautions as the application.
// Do not save either draft or quoted passages from the participants.
const {analyze,compactReview}=require('../../lib/manuscript');
const {versionView}=require('../../lib/version-comparison');
const {createInterface}=require('node:readline');
function evaluate(prior,source){
  const opts={prior,versionCheck:true,profile:'abstract',domain:'physics'};
  const r=compactReview(analyze(source,'auto',opts));
  const cmp=versionView(r.versionPair,opts);
  if(!cmp?.available)return {skip:(cmp?.side?cmp.side+'/':'')+(cmp?.skip||'missing')};
  if(cmp.terms.some(t=>[
    [t.prior,prior],[t.current,source]
  ].some(([pieces,input])=>pieces.length&&pieces.map(p=>input.slice(p.start,p.end).toLowerCase()).join(' ')!==t.term)))
    throw Error('Mismatched term');
  const clues=r.revisions?.events.flatMap(e=>e.checks)||[];
  return {amount:cmp.amount,half:cmp.paired.raw,final:cmp.final.raw,initial:cmp.prior.raw,
    a:cmp.prior.words,b:cmp.current.words,words:cmp.terms.length,
    alignment:r.revisions?.counts,hints:[...new Set(clues)].sort(),
    settings:Object.fromEntries(['p05','p01'].map(b=>{
      const z=versionView(r.versionPair,{...opts,budget:b});
      return [b,[z.paired.above,z.final.above]];
    }))};
}
(async()=>{
  for await(const line of createInterface({input:process.stdin,crlfDelay:Infinity})){
    const {prior,variants}=JSON.parse(line);
    console.log(JSON.stringify(Object.fromEntries(Object.entries(variants).map(([k,text])=>[k,evaluate(prior,text)]))));
  }
})().catch(err=>{console.error(err);process.exitCode=1;});
