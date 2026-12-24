'use strict';
const assert=require('node:assert/strict');
const test=require('node:test');
const {temporal}=require('../lib/temporal');
const settings=require('../lib/temporal-reference.json');
const fixed=require('../research/v2/results/temporal-frozen.json');
const stats=require('../research/v2/results/temporal.json');
const {reference,summarize}=require('../lib/signals');
const {analyze}=require('../lib/manuscript');
const {inspect}=require('../lib/abstract-scan');
const {createReport,inputDigests}=require('../lib/audit');
const cases=require('./fixtures/generated.json');

test('frozen cutoffs, later outcomes and application agree at every measured setting',()=>{
  let n=0;
  for(const [role,ms] of Object.entries(settings)){
    const kind=role==='abstract0'?'abstract':role.endsWith('120')?'body':'short';
    for(const [engine,spec] of Object.entries(ms)){
      for(const [budget,c] of Object.entries(spec)){
        const cfg=fixed[role].options[engine][budget];
        const out=stats.roles[role].methods[engine][budget];
        assert.equal(c.n,fixed[role].n);
        assert.ok(cfg.confidence>=.95);
        assert.equal(c.threshold,Math.max(c.bound,c.baseline));
        assert.equal(c.threshold,cfg.threshold);
        assert.deepEqual(c.current,out.current.later.rate);
        assert.deepEqual(c.augmented,out.augmented.later.rate);
        assert.ok(c.current[0]>=c.augmented[0]);
        if(role.startsWith('figure'))assert.equal(c.stressOriginal,undefined);
        else assert.deepEqual(c.stressAugmented,out.augmented.reworded.rate);
        const make=raw=>({engine,role,raw,eligible:true,check:reference(raw,kind,engine,budget,role)});
        assert.equal(temporal(make(c.baseline),'physics'),null);
        const b=make(c.threshold+.001),r=temporal(b,'physics');
        assert.ok(r?.above,role+' '+engine+' '+budget);
        assert.equal(r.state,c.threshold===c.baseline?'unchanged':'above-both');
        if(c.threshold>c.baseline){
          assert.equal(temporal(make(c.threshold),'physics').state,'only-primary');
          assert.equal(temporal(make(c.threshold),'physics').above,false);
        }
        for(const bad of [{eligible:false},{clipped:true},{transferred:true},{role:null},{raw:NaN},{check:null}]){
          assert.equal(temporal({...b,...bad},'physics'),null);
        }
        assert.equal(temporal(b,'general'),null);
        n++;
      }
    }
  }
  assert.equal(n,38);
});
test('secondary check never changes primary alert totals or survives a reference change',async()=>{
  const sample=cases.find(x=>x.id==='C1').text;
  const source='## Introduction\n\n'+(sample+' ').repeat(4).split(/\s+/).slice(0,120).join(' ');
  const result=analyze(source);
  const blocks=inspect(result.blocks);
  assert.equal(blocks[0].temporal.state,'only-primary');
  assert.equal(blocks[0].temporal.above,false);
  assert.equal(blocks[0].check.above,true);
  assert.deepEqual(blocks[0].temporal.current.slice(0,2),[45,422]);
  assert.equal(result.blocks[0].temporal,undefined);
  assert.deepEqual(summarize(blocks,result.doc.tokens.length),result.summary);
  const report=createReport({source,result,blocks,fingerprints:await inputDigests(source)});
  assert.equal(report.research.windows[0].temporal.above,false);
  assert.equal(report.research.windows[0].state,'above');
  const [changed]=inspect(blocks,null,{domain:'general'});
  assert.equal(changed.temporal,undefined);
  assert.equal(blocks[0].temporal.state,'only-primary');
});
