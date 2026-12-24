'use strict';
// Send scores and ephemeral detector inputs to the parent on stdin / stdout only.
// The archived output never stores source, captions, sentences or words.
const {createInterface}=require('node:readline');
const {createHash}=require('node:crypto');
const assert=require('node:assert/strict');
const {analyze}=require('../../lib/manuscript');
const {inspect}=require('../../lib/abstract-scan');
const {prepareLocal,localPayload,readLocal}=require('../../lib/local-sentences');
const {summarize}=require('../../lib/signals');
const {summarizeGroup}=require('../../lib/aggregate');
const hash=s=>createHash('sha256').update(s).digest('hex');
const budgets=['p05','p01'];
function request(source,result){
  const plan=prepareLocal(result,source);
  return {plan,texts:plan.texts.length?localPayload(plan).texts:[]};
}
function decision(blocks,total,extra,profile,budget){
  const options={budget,domain:'physics'};
  const measured=inspect(blocks,extra,options);
  const s=summarize(measured,total);
  const codes=measured.map(b=>!b.check?null:b.check.above?1:0);
  for(const b of measured)if(b.check){
    assert.equal(b.check.budget,budget);
    assert.equal(b.check.above,b.raw>b.check.threshold);
    assert(b.eligible&&!b.clipped);
  }
  const row={codes,checked:s.checked,above:s.above,alertWords:s.alertWords};
  if(profile==='introduction'){
    const g=summarizeGroup(measured,'introduction',options);
    row.intro={state:g.state,n:g.words,count:g.blocks,above:g.above,
      threshold:g.threshold??null,hit:g.hits??0,highlighted:g.aboveWords??0};
  }
  return row;
}
function evaluate({spec,text,scores}){
  const source=text.replace(/^\ufeff/,'').replace(/\r\n?/g,'\n');
  assert(!source.includes('\0')&&Buffer.byteLength(source)<=2000000);
  const profile=spec.section;
  const result=analyze(source,'auto',{profile});
  const {doc,blocks}=result;
  const {plan,texts}=request(source,result);
  let last=0,first=0;
  const wins=blocks.map((b,i)=>{
    assert(b.first>=first&&b.start>=last&&b.end>b.start&&b.end<=source.length);
    first=b.first+b.n;
    last=b.end;
    assert.equal(b.id,i);
    assert(first<=doc.tokens.length);
    return {id:i,start:b.start,end:b.end,first:b.first,n:b.n,kind:b.kind,
      eligible:!!b.eligible,ref:b.ref,role:b.role,transferred:!!b.transferred,
      hash:hash(b.text),unmatched:b.unmatched||null,engine:b.engine??null,raw:b.raw??null};
  });
  const report={...spec,digest:hash(source),characters:source.length,tokens:doc.tokens.length,
    tex:!!doc.tex,fingerprint:hash(JSON.stringify(texts)),count:texts.length,blocks:wins};
  const quick=budgets.map(p=>decision(blocks,report.tokens,null,profile,p));
  report.quick=quick;
  if(!scores)return {report,texts};
  const both={};
  for(const name of ['desklib','luca']){
    if(!texts.length){assert.equal(scores[name],null);both[name]=null;continue;}
    assert.equal(scores[name].fingerprint,report.fingerprint);
    const extra=readLocal(plan,scores[name],name);
    both[name]=budgets.map(p=>decision(blocks,report.tokens,extra,profile,p));
  }
  return {report,both};
}
function replay({report,scores}){
  const {blocks,tokens,section,quick}=report;
  // Only values, thresholds and section types are needed in inspect when every
  // optional neighbourhood, wording and paragraph check is off.
  assert.deepEqual(budgets.map(p=>decision(blocks,tokens,null,section,p)),quick);
  const both={};
  for(const name of ['desklib','luca']){
    if(!report.count){assert.equal(scores[name],null);both[name]=null;continue;}
    assert.equal(scores[name].fingerprint,report.fingerprint);
    const extra=readLocal({texts:new Array(report.count),original:report.count,paragraphs:false},scores[name],name);
    both[name]=budgets.map(p=>decision(blocks,tokens,extra,section,p));
  }
  return {both};
}
(async()=>{
  let n=0;
  for await(const line of createInterface({input:process.stdin,crlfDelay:Infinity})){
    const q=JSON.parse(line);
    const result=q.report?replay(q):evaluate(q);
    process.stdout.write(JSON.stringify(result)+'\n');
    if(++n%2000===0)console.error('Sections',n);
  }
})().catch(e=>{console.error(e.stack);process.exitCode=1;});
