'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const {analyze}=require('../lib/manuscript');
const {inspect}=require('../lib/abstract-scan');
const {createReport}=require('../lib/audit');
const {stability}=require('../lib/stability');
const [a,b]=['-before',''].map(k=>fs.readFileSync(path.join(__dirname,'../examples/coincidence'+k+'.md'),'utf8'));
const slice=(raw,p)=>raw.slice(p.start,p.end);
function run(prior=a,source=b,config={}){
  const options={domain:'general',prior,...config},result=analyze(source,'auto',options);
  const blocks=inspect(result.blocks,null,options);
  return {result,blocks,source,options,panel:stability(result.sameContext,blocks)};
}
test('unchanged sentences can gain or lose a window alert without editing those words',()=>{
  const {panel:x,blocks}=run(),y=run(b,a).panel;
  assert.deepEqual([x.sameSentences,x.sameWords,x.compared,x.paired,x.entered,x.left],[14,243,243,14,56,0]);
  assert.deepEqual([y.entered,y.left],[0,x.entered]);
  assert.deepEqual(x.items.map(i=>i.changes[0].words),[15,12,29]);
  for(const [i,s] of x.items.entries()){
    const c=s.changes[0],d=y.items[i].changes[0];
    assert.equal(slice(a,s.earlier),slice(b,s.current));
    assert.ok(slice(b,s.current).startsWith(slice(b,c.at)));
    assert.equal(c.current.raw,blocks[0].raw);
    assert.equal(c.direction,'entered');
    assert.equal(d.direction,'left');
    assert.deepEqual(d.old,c.current);assert.deepEqual(d.current,c.old);
    assert.ok(c.old.raw<=c.cutoff&&c.cutoff<c.current.raw);
    assert.equal(c.windowWords,69);
  }
});
test('use the actual settings and fallback method for each window',()=>{
  const {blocks,result}=run();
  for(const config of [{domain:'physics'},{domain:'general',budget:'p01'}]){
    const checked=stability(result.sameContext,inspect(result.blocks,null,config));
    assert.equal(checked.entered,0);assert.equal(checked.compared,243);
  }
  const alternate=run(a,b,{bodyMetric:'cross'}).panel.items[0].changes[0];
  assert.equal(alternate.method,'contrast');
  assert.equal(alternate.cutoff,blocks[0].check.threshold);
  assert.equal(run(b,b).panel.items.length,0);
});
test('unequal windows, duplicate text, changed roles and clipped comparisons are not transferred',()=>{
  const plus=run(a,b.replace('Photon ','Delayed photon ')).panel;
  assert.equal(plus.skipped,56);assert.equal(plus.entered,0);
  const moved=run(a,b.replace('## Introduction','## Results')).panel;
  assert.ok(moved.skipped>=56);assert.equal(moved.entered,0);
  const duplicate=run(a,b+'\n\n'+slice(a,run().panel.items[0].earlier)).panel;
  assert.ok(duplicate.ambiguous>0);
  assert.ok(!duplicate.items.some(s=>s.oldId===1));
  const {result,blocks}=run();
  const clipped=stability(result.sameContext,blocks.map(x=>x.id===0?{...x,clipped:true}:x));
  assert.deepEqual([clipped.compared,clipped.skipped,clipped.items.length],[187,56,0]);
});
test('named classifier, raw scores or missing prior never borrow a comparison from another method',()=>{
  assert.equal(run(null).panel,null);
  assert.equal(run(a,b,{rawOnly:true}).panel.disabled,'raw-only');
  const {result,blocks}=run();
  for(const engine of ['desklib','luca']){
    assert.equal(stability(result.sameContext,blocks.map(x=>({...x,engine}))).disabled,'missing-scores');
  }
  assert.equal(stability(result.sameContext,blocks,{extra:true}).disabled,'missing-scores');
});
test('the comparison report exports UTF-16 locations for both drafts and no passage text',()=>{
  const prefix='# \u{1F50D} Draft\r\n\r\n';
  const m=run(prefix+a.replace(/\r?\n/g,'\r\n'),prefix+b);
  const r=createReport(m).revisions.sameText;
  assert.equal(r.items.length,3);
  assert.doesNotMatch(JSON.stringify(r),/coincidence|stray light|two detectors|Photon/);
  for(const s of r.items){
    assert.equal(slice(m.options.prior,s.earlier),slice(m.source,s.current));
    for(const p of [s.current,s.earlier,s.changes[0].at])assert.ok(p.column>0&&p.line===7);
    assert.ok(slice(m.options.prior,s.changes[0].old.at).startsWith('Our two detectors'));
    assert.ok(slice(m.source,s.changes[0].current.at).startsWith('Photon coincidence'));
  }
});
