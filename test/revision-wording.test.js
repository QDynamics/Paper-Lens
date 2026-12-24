'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const {analyze,createCache}=require('../lib/manuscript');
const {inspect,layout}=require('../lib/abstract-scan');
const {createReport,inputDigests}=require('../lib/audit');
const {reference,summarize}=require('../lib/signals');
const {without}=require('../lib/context');
const {adapters}=require('../lib/adapters');
const {locality}=require('../lib/locality');
const {parse}=require('../scripts/analyze.cjs');
const history=require('../research/v2/results/snap-results.json');
const release=require('../lib/cross-reference.json');
const paper=require('../research/v2/matched-drafts.json')[0];
const strip=(n,prefix='')=>(prefix+('The two fields in the cavity oscillate at different rates. '+
    'We measured the response and compared it with the observed value. ').repeat(60)).split(/\s+/).slice(0,n).join(' ');
const processText=(s,options={})=>{
  const a=analyze(s,'auto',options);
  return inspect(a.blocks,null,{bodyMetric:'cross',...options});
};
test('only the 120-word candidate meets the locked gain and false-alert checks',()=>{
  assert.equal(history.gate['60'].ready,false);
  assert.equal(history.gate['60'].perTask.polished.controlledFP,false);
  assert.equal(history.gate['120'].ready,true);
  assert.equal(release.words,120);
  const controls=require('../research/v2/results/snap-reference.json')['120'];
  assert.deepEqual(release.normal,controls.normal);
  assert.deepEqual(release.bounds.archive,controls.archive.cross);
  for(const name of ['introduction','figure']){
    const role=name+'120';
    assert.deepEqual(release.bounds[role],controls.physics[name].early);
    for(const p of ['p05','p01']){
      const t=controls.physics[name].cross[p];
      const r=reference(t,'body','cross',p,role);
      assert.equal(r.threshold,t);assert.equal(r.above,false);
      assert.equal(reference(t+1e-6,'body','cross',p,role).above,true);
      assert.equal(reference(t,'short','cross',p),null);
      assert.equal(reference(t,'abstract','cross',p),null);
    }
  }
});
test('exact windows alone receive revision wording. Other sizes keep their original method',()=>{
  for(const n of [60,70,90,119,120,121,149,150,180,239,240]){
    const source='## Methods\n'+strip(n);
    const plain=analyze(source).blocks;
    const rows=processText(source);
    assert.equal(rows.reduce((s,b)=>s+b.n,0),n);
    for(const [j,b] of rows.entries()){
      assert.equal(b.engine,b.n===120?'cross':'contrast');
      if(b.n!==120)assert.equal(b.raw,plain[j].raw);
    }
  }
  assert.equal(processText('## Abstract\n'+strip(120))[0].engine,'rank');
  assert.equal(processText('## Introduction\n'+strip(120))[0].matchedStudy.draft[0],0);
});
test('signed term decomposition, UTF-16 navigation, reference checks and conditional omission',async()=>{
  const source='## Results\nThe phase 🧪 is $a+b$. '+paper.figure+' '+paper.introduction;
  const opts={bodyMetric:'cross'};
  const result=analyze(source,'auto',opts);
  const blocks=inspect(result.blocks,null,opts);
  const b=blocks[0];
  assert.equal(b.engine,'cross');
  assert.equal(b.n,120);
  assert.ok(b.phrasing.items.length>3);
  const sum=b.phrasing.items.reduce((v,t)=>{
    const span=source.slice(t.start,t.end);
    // An excluded math span can sit between two linked terms.
    assert.equal(b.view.slice(t.start-b.start,t.end-b.start).replace(/\s+/g,' ').toLowerCase(),t.term);
    assert.ok(span.length>=t.term.length);
    assert.ok(Math.abs(t.contribution-(t.abstract||0)-(t.summary||0)-(t.paraphrase||0))<1e-10);
    return v+t.contribution;
  },b.phrasing.intercept);
  assert.ok(Math.abs(sum-b.raw)<1e-10);
  assert.ok(Number.isFinite(without(b,b.phrasing.items[0]).delta));
  const report=createReport({source,result,blocks,options:opts,fingerprints:await inputDigests(source)});
  assert.equal(report.settings.bodyMetric,'cross');
  assert.equal(report.research.windows[0].engine,'cross');
  assert.equal(report.research.windows[0].phrasing.items.length,b.phrasing.items.length);
  assert.deepEqual(report.research.windows[0].figureStudy?.original,release.figure.p05.original);
  assert.deepEqual(b.matchedStudy?.draft,release.matched.figure120.p05.draft);
  assert.equal(inspect(result.blocks,null,{...opts,domain:'general'})[0].figureStudy,undefined);
});
test('explicit proof with ordinary surrounding sections withholds only affected windows and whole archive flags',()=>{
  const source='\\section{Results}\n'+strip(120)+'\n\\begin{proof}\n'+strip(120)+'\n\\end{proof}\n'+strip(120);
  const a=analyze(source,'latex');
  assert.deepEqual(a.blocks.map(b=>b.unmatched||null),[null,'proof',null]);
  const rows=inspect(a.blocks,null,{bodyMetric:'cross'});
  assert.equal(summarize(rows,360).checked,240);
  assert.equal(a.legacy.withheld,'proof');
  assert.ok(a.legacy.chunks.every(c=>!c.level));
  assert.equal(rows[1].check,null);
  assert.equal(rows[1].engine,'cross');
  assert.equal(processText('## Proof of Lemma 3\n'+strip(120))[0].unmatched,'proof');
  assert.equal(processText('## Results\n'+strip(120,'Proof of principle. '))[0].unmatched,undefined);
  assert.equal(processText('## Results\n'+strip(120)+'\n% \\begin{proof}')[0].unmatched,undefined);
  assert.equal(processText('## Proof-of-principle measurement\n'+strip(120))[0].unmatched,undefined);
  assert.equal(processText('## Proof of concept\n'+strip(120))[0].unmatched,undefined);
  const inner='\\begin{proof*}\n'+strip(120)+'\n\\end{proof*}';
  const open='\\section{Results}\n\\begin{proof}\n'+inner+'\n'+strip(120);
  assert.deepEqual(analyze(open,'latex').blocks.map(b=>b.unmatched),['proof','proof']);
  const complete=analyze(open+'\n\\end{proof}\n'+strip(120),'latex');
  assert.deepEqual(complete.blocks.map(b=>b.unmatched),['proof','proof',undefined]);
});
test('CLI accepts exact-window and raw settings, rejects comparisons in raw mode',()=>{
  const path='examples/revision-wording.md';
  const args=parse([path,'--body','cross','--raw-only']);
  assert.equal(args.body,'cross');
  assert.equal(args.input,path);
  assert.equal(args['raw-only'],true);
  for(const option of ['--contexts','--targets']){
    assert.throws(()=>parse([path,option,'--raw-only']),/no target or context thresholds/i);
  }
  assert.throws(()=>parse([path,'--engine','luca','--body','cross']),/one detector/);
  const s=require('node:fs').readFileSync(require.resolve('../'+path),'utf8');
  const rows=processText(s);
  assert.equal(rows.length,1);assert.equal(rows[0].role,'figure120');
  assert.equal(rows[0].engine,'cross');assert.equal(rows[0].n,120);
});
test('raw-only review suppresses both primary and auxiliary alerts without changing raw scores or science',async()=>{
  const source='## Abstract\n'+strip(142)+'\n## Results\n'+strip(820,'See Fig. 83. ');
  const cache=createCache();
  const opts={rawOnly:true,bodyMetric:'cross',targets:true,neighborhood:true};
  const result=analyze(source,'auto',opts,cache);
  const direct=analyze(source,'auto',{},cache);
  assert.deepEqual(result.checks,direct.checks);
  assert.deepEqual(result.blocks.map(b=>b.raw),direct.blocks.map(b=>b.raw));
  assert.ok(direct.blocks.some(b=>b.check));
  assert.equal(layout(result.blocks,true).groups.length,0);
  const deep={schema:'paper-lens-scores/2',engine:'desklib',device:'cpu',precision:'fp32',revision:adapters.desklib.revision,
    rows:result.blocks.map(()=>({margin:42,raw:[42],clipped:false}))};
  const fingerprints=await inputDigests(source);
  for(const extra of [null,deep]){
    const rows=inspect(result.blocks,extra,opts);
    assert.ok(rows.every(b=>Number.isFinite(b.raw)&&!b.check&&!b.validation&&!b.neighborhood));
    assert.equal(locality(rows)?.aboveWords??null,null);
    assert.equal(result.targetStudy.state,'too-short');
    const r=createReport({source,result,blocks:rows,options:opts,fingerprints,extra});
    assert.equal(r.settings.rawOnly,true);assert.equal(r.archive.coverage,null);
    assert.equal(r.research.summary.checked,0);assert.equal(r.research.summary.coverage,null);
    assert.ok(r.research.windows.every(b=>b.withheld==='raw-only'));
    assert.ok(r.research.groups.every(g=>g.state==='no-windows'));
  }
});
