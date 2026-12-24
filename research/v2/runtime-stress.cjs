'use strict';
// Reconstruct the historical experiment and check today's actual parser separately.
const fs=require('node:fs');
const path=require('node:path');
const assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const {analyze}=require('../../lib/manuscript');
const {structure}=require('../../lib/structure');
const {sectionScope}=require('../../lib/section-scope');
const {score}=require('../../lib/signals');
const {inspect,layout}=require('../../lib/abstract-scan');
const {LocalProcess}=require('../../lib/deep');
const {validEnvelope}=require('../../lib/adapters');
const generated=require('../../test/fixtures/generated.json');
const notes=require('../../test/fixtures/physics-notes.json');
const results=path.join(__dirname,'results');
const source=path.join(results,'stress-local.json');
const summary=path.join(results,'stress-application.json');
const current=path.join(__dirname,'stress-current.json');
const examples=generated.map(x=>({id:x.id,group:x.genre,text:x.text,profile:'auto',cohort:'legacy'}));
for(const x of notes){
  for(const [group,text] of Object.entries({abstract:x.abstract,introduction:x.introduction,
    reordered:x.introduction.split('\n\n').reverse().join('\n\n'),caption:x.figure,interpretation:x.interpretation})){
    const profile=group==='reordered'?'introduction':group==='interpretation'?'results':group;
    examples.push({id:x.paper+'-'+group,text,group,profile,cohort:'notes'});
  }
}
const methods=['quick','phrasing','desklib','luca'];
const read=file=>JSON.parse(fs.readFileSync(file,'utf8'));
const plain=v=>JSON.parse(JSON.stringify(v));
const sha=data=>createHash('sha256').update(data).digest('hex');
function prepare(archive){
  const texts=[];
  const raw=examples.map(({text,group,profile,cohort,id})=>{
    const blocks=archive?score(sectionScope(structure(text,'auto',profile))):analyze(text,'auto',{profile}).blocks;
    const input=layout(blocks,false).texts;
    const index=texts.length;
    texts.push(...input);
    return {group,profile,cohort,id,index,count:input.length,blocks};
  });
  return {texts,raw,fingerprint:sha(JSON.stringify(texts))};
}
async function classify(texts){
  const scores={};
  for(const engine of ['desklib','luca']){
    const proc=new LocalProcess({engine});
    try{
      const {schema,revision,device,precision,fingerprint,rows}=await proc.score(texts);
      scores[engine]={engine,schema,revision,device,precision,fingerprint,rows};
    }finally{proc.dispose();}
  }
  return scores;
}
function calculate({raw,texts,fingerprint},scores){
  for(const [engine,out] of Object.entries(scores)){
    assert.equal(out.engine,engine);
    assert.equal(out.fingerprint,fingerprint);
    assert.ok(validEnvelope(out,texts.length));
  }
  for(const engine of methods.slice(2))assert.ok(scores[engine]);
  const results={fingerprint,n:raw.length,windows:texts.length,groups:{},items:[]};
  for(const x of raw){
    const {blocks,index,count,...rest}=x;
    const item={...rest};
    const names=x.cohort==='legacy'?[x.group,...(x.group==='研究概述'?[]:['non-overview'])]:[x.group];
    for(const budget of ['p05','p01']){
      const all=item[budget]={};
      for(const name of methods){
        const options={budget,domain:'physics'};
        if(name==='phrasing')Object.assign(options,{abstractMetric:'combined',bodyMetric:'edits'});
        const r=scores[name];
        const input=r?{...r,rows:r.rows.slice(index,index+count)}:null;
        const chosen=inspect(blocks,input,options);
        const valid=chosen.filter(b=>b.check);
        const hits=valid.filter(b=>b.check.above).length;
        const clipped=chosen.filter(b=>b.clipped).length;
        all[name]={n:valid.length,hits,words:valid.reduce((s,b)=>s+b.n,0),clipped,
          windows:chosen.map(b=>({n:b.n,engine:b.engine,kind:b.kind,ref:b.ref,raw:b.raw,t:b.check?.threshold,above:b.check?.above??null}))};
        for(const group of names){
          const g=results.groups[group]??={p05:{},p01:{}};
          const cell=g[budget][name]??={n:0,compared:0,hit:0,clipped:0};
          cell.n++;cell.compared+=Number(valid.length>0);cell.hit+=Number(hits>0);cell.clipped+=clipped;
        }
      }
    }
    results.items.push(item);
  }
  return plain(results);
}
async function main(){
  assert.equal(examples.length,50);
  const before=prepare(true),after=prepare(false);
  const historical=calculate(before,read(source));
  assert.deepEqual(historical,read(summary));
  const record=process.argv.includes('--score-current');
  if(record&&fs.existsSync(current))throw Error('Keep the existing record. Use --run to verify it in place.');
  const saved=record?null:read(current);
  const scores=record||process.argv.includes('--run')?await classify(after.texts):saved.scores;
  const results=calculate(after,scores);
  const changed=[];
  assert.equal(before.texts.length,after.texts.length);
  for(let i=0;i<before.texts.length;i++){
    if(before.texts[i]===after.texts[i])continue;
    const j=after.raw.findIndex(x=>x.index<=i&&i<x.index+x.count);
    assert.ok(j>=0&&before.raw[j].id===after.raw[j].id);
    changed.push({window:i+1,id:after.raw[j].id,old:sha(before.texts[i]),current:sha(after.texts[i])});
  }
  const binding={historicalInput:before.fingerprint,changed,scores,results};
  if(record)fs.writeFileSync(current,JSON.stringify(binding,null,2)+'\n',{flag:'wx'});
  else assert.deepEqual(binding,saved);
  console.log('Historical results verified. Current parser input differences',changed.map(x=>x.id));
  for(const [name,m] of Object.entries(results.groups)){
    console.log(name,'n =',m.p05.quick.n,...methods.map(a=>m.p05[a].hit+'/'+m.p05[a].compared));
  }
}
main().catch(e=>{console.error(e);process.exitCode=1;});
