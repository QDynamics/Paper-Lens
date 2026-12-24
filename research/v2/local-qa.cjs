'use strict';
const {LocalProcess}=require('../../lib/deep');
const {performance}=require('node:perf_hooks');
const {analyze}=require('../../lib/manuscript');
const {selected}=require('../../lib/signals');
const assert=require('node:assert/strict');
const cases=require('../../test/fixtures/generated.json');
const fs=require('node:fs');
const path=require('node:path');
const OUT=path.resolve(__dirname,'../../test-output/benchmark');

async function run(engine,cpu){
  const detector=new LocalProcess({engine,cpu});
  const blocks=cases.slice(0,6).flatMap(c=>analyze(c.text).blocks);
  const texts=blocks.map(x=>x.text);
  const times=[];
  const tic=performance.now();
  try{
    const r=await detector.score(texts);
    const cold=performance.now()-tic;
    assert.equal(r.evaluated,texts.length);
    const scores=selected(blocks,r).map(s=>s.raw);
    for(let i=0;i<10;i++){
      const start=performance.now();
      const t=await detector.score(texts);
      times.push(performance.now()-start);
      assert.equal(t.evaluated,0);
      assert.deepEqual(t.rows,r.rows);
    }
    const ss=performance.now();
    const third=await detector.score([...texts.slice(0,-1),texts.at(-1)+' Additional checks are in progress.']);
    const ms=performance.now()-ss;
    assert.equal(third.evaluated,1);
    times.sort((a,b)=>a-b);
    console.log(engine,r.device,'cold',cold,'cache max',times.at(-1),'one edit',ms);
    return {device:r.device,precision:r.precision,coldMs:cold,setupSec:r.setup,firstSec:r.seconds,cachedMs:times,singleEditMs:ms,scores};
  }finally{detector.dispose();}
}
(async()=>{
  const report={};
  for(const engine of ['luca','desklib']){
    const auto=await run(engine,false), cpu=await run(engine,true);
    const diffs=auto.scores.map((x,i)=>Math.abs(x-cpu.scores[i]));
    console.log(engine,'Maximum margin delta',Math.max(...diffs));
    report[engine]={auto,cpu,diffs};
  }
  fs.mkdirSync(OUT,{recursive:true});
  fs.writeFileSync(path.join(OUT,'local-qa.json'),JSON.stringify(report,null,2)+'\n');
})().catch(e=>{console.error(e);process.exitCode=1;});
