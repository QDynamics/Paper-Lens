'use strict';
const {createInterface}=require('node:readline');
const {createHash}=require('node:crypto');
const {analyze,compactReview}=require('../../lib/manuscript');
const {inspect}=require('../../lib/abstract-scan');
const {createReport}=require('../../lib/audit');
const {structure}=require('../../lib/structure');
const sha=t=>createHash('sha256').update(t,'utf8').digest('hex');
function trace(t){
  const head='Abstract\n\n';
  const source=head+t;
  const v=compactReview(analyze(source));
  const options={abstractMetric:'shift',sentenceEffects:true};
  const blocks=inspect(v.blocks,null,options);
  if(blocks.length!==1||blocks[0].engine!=='shift')return {reason:'unavailable'};
  const report=createReport({source,result:v,blocks,options});
  const w=report.research.windows[0],om=w.sentenceEffects;
  if(!om)return {reason:'unscored'};
  return {hash:sha(blocks[0].text),threshold:w.reference?.threshold,raw:w.raw,count:w.words,
    lines:om.rows.filter(r=>!r.reason).map(r=>[r.sentence,r.start-head.length,r.end-head.length,r.words,r.change])};
}
function brief(t){
  const options={profile:'abstract'};
  const parsed=analyze(t,'auto',options);
  const blocks=inspect(parsed.blocks,null,options),b=blocks[0];
  if(!b||blocks.length!==1||b.kind!=='abstract'||!b.eligible)return {reason:'unavailable'};
  return {hash:sha(b.text),count:b.n,raw:b.raw,check:!!b.check,engine:b.engine};
}
async function run(){
  for await(const line of createInterface({input:process.stdin,crlfDelay:Infinity})){
    const x=JSON.parse(line);
    if(x.main){console.log(JSON.stringify(trace(x.main)));continue;}
    const result={};
    for(let [k,t] of Object.entries(x.doc)){
      if(k==='complete'){
        const d=structure(x.original,'auto','abstract');
        const n=Math.floor(d.sentences.length/2);
        if(!n)throw Error('No prespecified sentence split');
        t=x.original.slice(0,d.sentences[n-1].end).trimEnd()+' '+t;
      }
      result[k]=brief(t);
    }
    console.log(JSON.stringify(result));
  }
}
run().catch(e=>{console.error(e);process.exitCode=1;});
