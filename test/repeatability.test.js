'use strict';
const test=require('node:test');
const assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const {readFileSync}=require('node:fs');
const path=require('node:path');
const {parse,run}=require('../scripts/analyze.cjs');
const {inspectBatch}=require('../scripts/repeatability.cjs');
const {adapters}=require('../lib/adapters');
const {analyze}=require('../lib/manuscript');
const {inspect}=require('../lib/abstract-scan');
const {reference}=require('../lib/signals');
const {createReport}=require('../lib/audit');

const sample=path.join(__dirname,'..','examples','coincidence.md');
const source=readFileSync(sample,'utf8').replace(/\r\n/g,'\n');
const digest=v=>createHash('sha256').update(JSON.stringify(v)).digest('hex');
// Deterministic fixtures for the process boundary. No classifier or author labels.
const row=(x,clipped=false)=>({margin:x,raw:[x],clipped});
function reply(texts,rows){
  return {schema:'paper-lens-scores/2',engine:'desklib',revision:adapters.desklib.revision,device:'cpu',
    precision:'fp32',evaluated:texts.length,fingerprint:digest(texts),rows};
}
function sampleRun(options={}){
  const result=analyze(source,'auto',options);
  const cuts=result.blocks.map(b=>reference(0,b.ref,'desklib',options.budget,options.domain==='general'?null:b.role).threshold);
  const extra=reply(result.blocks.map(b=>b.text),[row(cuts[0]),row(cuts[1]+.0001),row(cuts[2]),row(cuts[3],true)]);
  const blocks=inspect(result.blocks,extra,options);
  const report=createReport({source,result,blocks,options,extra,fingerprints:{draft:'0'.repeat(64)}});
  return {blocks,report,cuts};
}
test('batch check is opt-in and only available for local JSON results',async()=>{
  assert.throws(()=>parse([sample,'--check-batches']),/--engine/);
  assert.throws(()=>parse([sample,'--engine','luca','--check-batches','--text-report']),/JSON/);
  for(const engine of ['luca','desklib']){
    const v=parse([sample,'--engine',engine,'--cpu','--check-batches','--sentence-effects']);
    assert.equal(v['check-batches'],true);
    assert.equal(v.cpu,true);
  }
  const normal=await run(parse([sample]));
  assert.equal(Object.hasOwn(normal.research,'batchReview'),false);
});
test('paired scores preserve the original, report both directions, and keep threshold ties below',async()=>{
  for(const options of [{},{domain:'general',budget:'p01'}]){
    const {blocks,report,cuts}=sampleRun(options);
    const before=structuredClone(report);
    const answers=[row(cuts[0]+.001),row(cuts[1]),row(cuts[2]),row(cuts[3]+5,true)];
    const t=await inspectBatch(report,blocks,{score:async texts=>reply(texts,[answers.shift()])});
    assert.deepEqual(report,before);
    assert.deepEqual(t.rows.map(x=>x.state),['added','lost','same','clipped']);
    assert.deepEqual([t.added,t.lost,t.same,t.compared,t.rawChanged,t.uniqueInputs],[1,1,1,3,3,4]);
    assert.deepEqual(t.rows.map(x=>x.grouped.above),[false,true,false,null]);
    assert.deepEqual(t.rows.map(x=>x.single.above),[true,false,false,null]);
    for(const [i,w] of report.research.windows.entries()){
      for(const key of ['id','start','end','line','column'])assert.equal(t.rows[i][key],w[key]);
      assert.equal(t.rows[i].threshold,w.reference?.threshold??null);
      assert.equal(JSON.stringify(t).includes(blocks[i].text.slice(0,50)),false);
    }
  }
});
test('unmatched, repeated, unsupported and clipped text cannot acquire a cutoff from this test',async()=>{
  const {blocks,report}=sampleRun({rawOnly:true});
  const duplicate={...blocks[0],id:4,start:2000,end:2521};
  blocks.push(duplicate);
  report.research.windows.push({...report.research.windows[0],id:4,start:2000,end:2521});
  blocks.push({id:5,start:2522,end:2590,eligible:false});
  report.research.windows.push({id:5,start:2522,end:2590,state:'unsupported-language'});
  const calls=[];
  const t=await inspectBatch(report,blocks,{score:async texts=>{
    assert.equal(texts.length,1);
    calls.push(texts[0]);
    return reply(texts,[row(20,calls.length===3)]);
  }});
  assert.equal(calls.length,4);
  assert.deepEqual([t.windows,t.uniqueInputs,t.unsupported,t.withoutReference,t.clipped,t.compared],[5,4,1,3,2,0]);
  assert.ok(t.rows.every(w=>w.threshold==null&&w.single.above==null));
  assert.equal(t.rows.at(-1).id,4);
});
test('rechecking rejects a stale result, cached first score, changed device, revision or source anchor',async()=>{
  const {blocks,report}=sampleRun();
  for(const overrides of [{fingerprint:'f'.repeat(64)},{evaluated:0},{revision:'bad'},{device:'cuda',precision:'fp16'},{rows:[row(NaN)]}]){
    await assert.rejects(inspectBatch(report,blocks,{score:async texts=>({...reply(texts,[row(3)]),...overrides})}),
      /fresh single|stale/);
  }
  const runner={score:async texts=>reply(texts,[row(3)])};
  blocks[0].check.threshold+=.5;
  await assert.rejects(inspectBatch(report,blocks,runner),/reference/);
  blocks[0].start++;
  await assert.rejects(inspectBatch(report,blocks,runner),/location/);
});
