'use strict';
const test=require('node:test');
const assert=require('node:assert/strict');
const {analyze}=require('../lib/manuscript');
const {reference,summarize}=require('../lib/signals');
const {inspect}=require('../lib/abstract-scan');
const {createReport,inputDigests}=require('../lib/audit');
const settings=require('../lib/figure-reference.json');
const measured=require('../research/v2/results/fig-study.json').screened['all120-paired'];
function para(words,lead='As Fig. 2 shows,'){
  const phrase='An increase in pulse time raises the mean electric field. ';
  return '## Results\n\n'+(lead+' '+phrase.repeat(20)).split(/\s+/).slice(0,words).join(' ');
}
test('every displayed figure-prose estimate uses frozen 120-word paired outcomes at the shipped cutoff',()=>{
  assert.equal(measured.n,600);
  assert.equal(measured.n,measured.rewrites);
  assert.equal(measured.n,measured.originals);
  assert.deepEqual(Object.keys(settings).sort(),['contrast','desklib','edits','luca']);
  for(const [method,byBudget] of Object.entries(settings)){
    for(const budget of ['p05','p01']){
      const item=byBudget[budget];
      const row=measured.methods[method];
      const key='physics-'+budget;
      assert.equal(item.threshold,reference(0,'body',method,budget,'figure120').threshold);
      assert.equal(item.threshold,row.raw[key].threshold);
      assert.equal(item.threshold,row.spaced[key].threshold);
      assert.deepEqual(item.original,row.raw[key].fpr);
      assert.deepEqual(item.revised,row.raw[key].tpr);
      assert.deepEqual(item.normalizedOriginal,row.spaced[key].fpr);
      assert.deepEqual(item.normalizedRevised,row.spaced[key].tpr);
      assert.equal(item.changedOriginal,row.spaced[key].origFlips);
      assert.equal(item.changedRevised,row.spaced[key].editedFlips);
    }
  }
});
test('figure history is read-only, shipped in the export, and cleared on a domain change',async()=>{
  const source=para(120);
  const result=analyze(source);
  for(const budget of ['p05','p01'])for(const bodyMetric of ['contrast','edits']){
    const options={budget,bodyMetric};
    const blocks=inspect(result.blocks,null,options);
    const b=blocks[0];
    assert.equal(b.numberedFigure,true);
    assert.equal(b.figureStudy.method,bodyMetric);
    assert.equal(b.figureStudy.budget,budget);
    const prev=JSON.stringify(summarize(blocks,120));
    const report=createReport({source,result,blocks,options,fingerprints:await inputDigests(source)});
    assert.deepEqual(report.research.windows[0].figureStudy,b.figureStudy);
    assert.equal(inspect(blocks,null,{domain:'general'})[0].figureStudy,undefined);
    assert.equal(prev,JSON.stringify(summarize(blocks,120)));
    assert.equal(result.blocks[0].figureStudy,undefined);
  }
});
test('role or sentence alone is insufficient for a measured figure comparison',()=>{
  for(const text of [para(60),para(101),para(120,'Figure 2.'),para(120,'The figure shows,'),
    para(120).replace('## Results','## Introduction')]){
    const result=analyze(text,'auto',{profile:'figure'});
    assert.ok(!inspect(result.blocks).some(b=>b.figureStudy));
  }
  const d=analyze('## Results\n\n'+'control '.repeat(120)+'as seen in Fig. 4 '+('onset '.repeat(115))+'.');
  assert.equal(d.blocks[0].role,'figure120');
  const out=inspect(d.blocks);
  assert.equal(out[0].figureStudy,undefined);
  assert.equal(out[1].figureStudy.original[1],600);
});
