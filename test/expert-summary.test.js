'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const {inspect,layout}=require('../lib/abstract-scan');
const {analyze}=require('../lib/manuscript');
const {parse}=require('../scripts/analyze.cjs');
const {createReport}=require('../lib/audit');
const {adapters}=require('../lib/adapters');
const refs=require('../lib/references/figure-summary.json');
function body(n){return 'In Figure 5 the flux declines. '+'count '.repeat(n-6).trim()+'.';}
function probe(d,m){
  if(!(m in adapters))return null;
  const {offsets,revision}=adapters[m];
  return {engine:m,schema:'paper-lens-scores/2',revision,device:'cpu',precision:'fp32',
    rows:layout(d.blocks,false).texts.map(()=>({margin:0,raw:offsets,clipped:false}))};
}
test('every expert warning uses the shipped threshold at the exact figure length and selected setting',()=>{
  let tested=0;
  for(const n of [60,120]){
    const source=body(n),d=analyze(source);
    for(const [m,ref] of Object.entries(refs['figure'+n])){
      const extra=probe(d,m);
      for(const [choice,r] of Object.entries(ref)){
        const [domain,budget]=choice.split('-');
        const options={domain,budget,bodyMetric:extra?'contrast':m};
        const blocks=inspect(d.blocks,extra,options);
        const study=blocks[0].expertStudy;
        assert.ok(study,n+' '+choice+' '+m);
        assert.deepEqual(study.rate,r.rate);
        assert.equal(study.threshold,blocks[0].check.threshold);
        assert.equal(study.words,n);
        const report=createReport({result:d,source,blocks,options,extra});
        assert.deepEqual(report.research.windows[0].expertStudy,study);tested++;
      }
    }
  }
  assert.equal(tested,32);
});
test('expert summaries do not inherit a body cutoff or target highlights, and science stays available',()=>{
  const source=body(120),d=analyze(source,'auto',{profile:'figure-summary',targets:true});
  assert.equal(d.doc.paragraphs[0].kind,'figure');
  assert.equal(d.legacy.withheld,'raw-only');
  assert.equal(d.summary.checked,0);
  assert.equal(d.targetStudy,null);
  assert.ok(d.doc.refs.some(f=>f.kind==='figure'));
  assert.ok(d.checks);
  for(const m of [null,'luca','desklib']){
    const extra=m&&probe(d,m);
    const blocks=inspect(d.blocks,extra);
    assert.ok(Number.isFinite(blocks[0].raw));
    assert.equal(blocks[0].check,null);
    assert.equal(blocks[0].expertStudy,undefined);
    const report=createReport({result:d,source,blocks,extra});
    assert.ok(report.settings.rawOnly);
    assert.equal(report.settings.profile,'figure-summary');
  }
  assert.equal(parse(['test','--profile','figure-summary'])['raw-only'],true);
  assert.throws(()=>parse(['test','--profile','figure-summary','--targets']),/Raw/);
});
test('withhold expert summary numbers for approximate lengths and clipped or non-figure prose',()=>{
  for(const n of [59,61,119,121])assert.equal(inspect(analyze(body(n)).blocks)[0].expertStudy,undefined);
  const d=analyze(body(120));
  const z=probe(d,'desklib');z.rows[0].clipped=true;
  assert.equal(inspect(d.blocks,z)[0].expertStudy,undefined);
  assert.equal(inspect(analyze('flux '.repeat(120)).blocks)[0].expertStudy,undefined);
});
