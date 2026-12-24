'use strict';
const test=require('node:test');
const assert=require('node:assert/strict');
const {inspect}=require('../lib/abstract-scan');
const {analyze}=require('../lib/manuscript');
const {reference,bodyValue}=require('../lib/signals');
const {without}=require('../lib/context');
const {grouped}=require('../lib/aggregate');
const {createReport,inputDigests}=require('../lib/audit');
const {parse}=require('../scripts/analyze.cjs');
const config=require('../lib/body-language.json');
const counts=require('../research/v2/results/ledger-counts.json');
const sentence='We measured the optical visibility at four delays, spanning the coherence time of a spin in a weak magnetic field. ';
const sample=(n=6)=>'## Introduction\n\n'+sentence.repeat(n);
test('raw body frequency tables and operating points are fixed, word positions reconstruct the selected statistic',()=>{
  const result=require('../research/v2/results/ledger-final.json');
  assert.equal(result.decision.passGate,true);
  for(const group of ['summary','paraphrase']){
    assert.deepEqual(config.weights[group],counts[group].weights);
    for(const [word,v] of Object.entries(config.weights[group])){
      const [a,d]=counts[group].counts[word];
      assert.ok(a+d>=counts[group].minimum);
      assert.ok(Math.abs(v-Math.min(1.6,Math.max(-1.6,Math.log((a+8)/(d+8)))))<1e-12);
    }
  }
  const source=sample();
  const x=analyze(source);
  const b=inspect(x.blocks,null,{bodyMetric:'edits'})[0];
  assert.equal(b.engine,'edits');
  assert.equal(x.blocks[0].engine,'contrast');
  assert.equal(b.phrasing.baseline,x.blocks[0].raw);
  assert.equal(b.check.role,'introduction120');
  assert.equal(b.validation.alerts,55);
  assert.equal(b.validation.n,668);
  const p=b.phrasing;
  assert.ok(Math.abs(b.raw-(p.contrastPart+p.intercept+p.items.reduce((n,r)=>n+r.contribution,0)))<1e-10);
  assert.ok(p.items.length>5);
  assert.equal(new Set(p.items.map(v=>v.term)).size,p.items.length);
  for(const t of p.items){
    assert.equal(source.slice(t.start,t.end).toLowerCase().replace(/\s+/g,' '),t.term);
    assert.ok(Math.abs(t.contribution-(t.paraphrase||0)-(t.summary||0))<1e-10);
  }
  assert.ok(Number.isFinite(without(b,p.items[0]).delta));
  assert.equal(without(b,{start:-1,end:5}),null);
  assert.equal(bodyValue('x',NaN),null);
});
test('short, abstract and paper-level references cannot inherit adjusted body thresholds',()=>{
  for(const kind of ['abstract','short',null])assert.equal(reference(0,kind,'edits'),null);
  const docs=analyze('# Abstract\n\n'+sentence.repeat(6)+'\n\n## Introduction\n\n'+sentence.repeat(3)+'\n\n## Results\n\n'+sentence.repeat(39));
  const b=inspect(docs.blocks,null,{bodyMetric:'edits'});
  assert.equal(b[0].engine,'rank');assert.equal(b[1].engine,'contrast');
  assert.equal(b[2].engine,'edits');
  assert.equal(grouped(b)[0].state,'different-method');
  assert.throws(()=>inspect(docs.blocks,null,{bodyMetric:'unstudied'}),/Unknown/);
  assert.throws(()=>parse(['input.tex','--body','edits','--engine','luca']),/separate/);
});
test('role warnings change with the budget and signed contributions survive export',async()=>{
  const source=sample(),result=analyze(source);
  for(const [domain,budget,n] of [['physics','p01',15],['general','p05',124],['general','p01',43]]){
    const opts={bodyMetric:'edits',domain,budget};
    const blocks=inspect(result.blocks,null,opts);
    assert.equal(blocks[0].validation.alerts,n);
    assert.equal(blocks[0].check.budget,budget);
    const audit=createReport({source,result,blocks,options:opts,fingerprints:await inputDigests(source)});
    assert.equal(audit.settings.bodyMetric,'edits');
    const b=audit.research.windows[0];
    assert.equal(b.engine,'edits');
    assert.equal(b.phrasing.items[0].line,3);
    assert.equal(audit.research.adjacent,null);
  }
});
