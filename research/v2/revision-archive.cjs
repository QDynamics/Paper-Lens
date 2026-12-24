'use strict';
// Reproduce the pre-typesetting version experiment through its original parser,
// score, alignment and threshold functions. The shipping analyzer runs separately
// in new-revision-application.cjs. Never emit source passages from either run.
const {structure}=require('../../lib/structure');
const {sectionScope}=require('../../lib/section-scope');
const {score}=require('../../lib/signals');
const {compareDrafts}=require('../../lib/revision');
const {prepareVersions,versionView}=require('../../lib/version-comparison');
const {createInterface}=require('node:readline');
const assert=require('node:assert/strict');
function evaluate(prior,source){
  const opts={prior,versionCheck:true,profile:'abstract',domain:'physics'};
  const doc=sectionScope(structure(source,'auto',opts.profile));
  const earlier=structure(prior,'auto');
  const pair=prepareVersions(earlier,doc,score(doc), 'auto',opts);
  const chosen=versionView(pair,opts);
  if(!chosen?.available)return {skip:(chosen?.side?chosen.side+'/':'')+(chosen?.skip||'missing')};
  for(const t of chosen.terms){
    for(const [pieces,text] of [[t.prior,prior],[t.current,source]]){
      if(pieces.length)assert.equal(pieces.map(p=>text.slice(p.start,p.end).toLowerCase()).join(' '),t.term);
    }
  }
  const aligned=compareDrafts(earlier,doc,'auto');
  const settings={};
  for(const budget of ['p05','p01']){
    const v=versionView(pair,{...opts,budget});
    settings[budget]=[v.paired.above,v.final.above];
  }
  return {amount:chosen.amount,half:chosen.paired.raw,final:chosen.final.raw,initial:chosen.prior.raw,
    a:chosen.prior.words,b:chosen.current.words,words:chosen.terms.length,alignment:aligned.counts,
    hints:[...new Set(aligned.events.flatMap(e=>e.checks))].sort(),settings};
}
(async()=>{
  for await(const line of createInterface({input:process.stdin,crlfDelay:Infinity})){
    const {prior,variants}=JSON.parse(line);
    console.log(JSON.stringify(Object.fromEntries(Object.entries(variants).map(([k,text])=>[k,evaluate(prior,text)]))));
  }
})().catch(err=>{console.error(err);process.exitCode=1;});
