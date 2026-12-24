'use strict';
// Compare the exact same characters in different entry routes. Output only digests and counts.
const {createInterface}=require('node:readline');
const {createHash}=require('node:crypto');
const assert=require('node:assert/strict');
const {analyze}=require('../../lib/manuscript');
const {inspect}=require('../../lib/abstract-scan');
const sha=s=>createHash('sha256').update(s).digest('hex');
const stamp=x=>sha(JSON.stringify(x));
const heading={abstract:'# Abstract\n\n',introduction:'# Introduction\n\n',figure:'# Results\n\n'};
function measure(result,start,end,section,abstractMetric='rank'){
  const options={budget:'p05',domain:'physics',abstractMetric};
  const windows=inspect(result.blocks,null,options).filter(b=>section===null||b.section===section);
  const eligible=windows.filter(b=>b.check);
  const tokens=result.doc.tokens;
  const covered=eligible.flatMap(b=>tokens.slice(b.first,b.first+b.n).map(t=>[t.start-start,t.end-start]));
  let prev=0;
  for(const [a,b] of covered){assert.ok(a>=prev&&b>a&&b<=end-start);prev=b;}
  assert.equal(covered.length,eligible.reduce((n,b)=>n+b.n,0));
  const bases=eligible.map(b=>[b.n,b.engine,b.role,b.check.threshold]);
  const lengths=eligible.map(b=>b.n);
  const above=eligible.filter(b=>b.check.above);
  const state={windows:windows.length,evaluable:eligible.length,hit:above.length,
    tokens:covered.length,highlighted:above.reduce((n,b)=>n+b.n,0),
    words:stamp(covered),partition:stamp(lengths),references:stamp(bases),
    scored:stamp(eligible.map(b=>[sha(b.text),b.raw,b.check.above])),
    abstract:eligible.length===1&&eligible[0].ref==='abstract',
    roles:[...new Set(windows.map(b=>b.kind))].sort()};
  if(result.standalone)assert.equal(covered.length,0);
  return state;
}
function read(text,role){
  const labeled=heading[role]+text;
  const profile=analyze(text,'auto',{profile:role});
  const modes={
    auto:measure(analyze(text,'auto'),0,text.length,null),
    manual:measure(profile,0,text.length,null),
    heading:measure(analyze(labeled,'auto'),heading[role].length,labeled.length,null)
  };
  if(role==='abstract')modes.combined=measure(profile,0,text.length,null,'combined');
  if(role==='figure')modes.standalone=measure(analyze(text,'auto',{profile:'figure-summary'}),0,text.length,null);
  return modes;
}
function evaluate({key,role,text}){
  const value=text.replace(/\r\n?/g,'\n');
  if(role!=='paper'){
    return {key,role,source:sha(text),normalized:sha(value),modes:read(value,role)};
  }
  const all=analyze(value,'auto');
  const sections={};
  for(const kind of ['abstract','introduction']){
    const sec=all.doc.sections.find(s=>s.kind===kind&&s.n>0);
    if(!sec)continue;
    const part=value.slice(sec.start,sec.end);
    const modes=read(part,kind);
    modes.full=measure(all,sec.start,sec.end,sec.id);
    sections[kind]={digest:sha(part),start:sec.start,end:sec.end,modes};
  }
  return {key,role,source:sha(text),normalized:sha(value),sections};
}
(async()=>{
  for await(const s of createInterface({input:process.stdin,crlfDelay:Infinity})){
    const input=JSON.parse(s);
    try{process.stdout.write(JSON.stringify(evaluate(input))+'\n');}
    catch(e){console.error('Failure',input.key,input.role);throw e;}
  }
})().catch(e=>{console.error(e.message,e.stack);process.exitCode=1;});
