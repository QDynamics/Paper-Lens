'use strict';
const test=require('node:test');
const assert=require('node:assert/strict');
const {analyze}=require('../lib/manuscript');
const {inspect}=require('../lib/abstract-scan');
const {reference,summarize}=require('../lib/signals');
const {inputDigests,createReport}=require('../lib/audit');
const {adapters}=require('../lib/adapters');
const control=require('../lib/matched-reference.json');
const fixed=require('../research/v2/results/matched-evaluation.json');
const fixtures=require('../research/v2/matched-drafts.json');
const {structure}=require('../lib/structure');
function testPaper(kind,n=120){
  const mention=kind==='figure'?'We see in Fig. 6 that ':'';
  const text=(mention+'the two paths receive different pulse sequences within the stated time interval. '.repeat(50)).split(/\s+/).slice(0,n).join(' ');
  return '## '+(kind==='figure'?'Results':kind)+'\n\n'+text;
}

test('all 40 paired drafting challenges have three independently addressable source passages',()=>{
  assert.equal(fixtures.length,40);
  const source=require('../research/v2/results/matched-selection.json');
  const locked=require('../research/v2/results/matched-lock.json');
  assert.deepEqual(fixtures.map(f=>f.paper),source.reserved);
  assert.deepEqual(fixtures.map(f=>f.paper),locked.items.map(x=>x.paper));
  for(const group of fixtures)for(const role of ['abstract','introduction','figure']){
    const d=structure(group[role],'plain',role);
    assert.ok(d.tokens.length>=120);
    if(role==='figure')assert.ok(d.refs.some(r=>r.kind==='figure'&&r.number));
  }
});
test('same-topic outcomes match the current cutoffs, budget, role, method and report',async()=>{
  for(const [role,by] of Object.entries(control)){
    const key=role.replace(/\d+$/,'');
    const mode=key==='abstract'?'app':'equal';
    const source=testPaper(key);
    const result=analyze(source);
    const fingerprints=await inputDigests(source);
    const base=JSON.stringify(summarize(result.blocks,120));
    for(const [method,data] of Object.entries(by))for(const budget of ['p01','p05']){
      const row=data[budget];
      const ref=reference(0,key==='abstract'?'abstract':'body',method,budget,role);
      const frozen=fixed.all[mode].roles[key].methods[method][budget];
      assert.equal(row.threshold,ref.threshold);
      assert.deepEqual(row.original,frozen.fpr);
      assert.deepEqual(row.draft,frozen.tpr);
      const options={budget,bodyMetric:method==='edits'?'edits':'contrast',abstractMetric:method==='combined'?'combined':'rank'};
      const extra=adapters[method]?{schema:'paper-lens-scores/2',engine:method,device:'cpu',precision:'fp32',
        revision:adapters[method].revision,rows:[{margin:0,raw:adapters[method].offsets.slice(),clipped:false}]}:null;
      const blocks=inspect(result.blocks,extra,options);
      const b=blocks[0].matchedStudy;
      assert.equal(b.role,role);assert.equal(b.method,method);assert.equal(b.budget,budget);
      assert.equal(b.independent,false);
      assert.equal(b.generator,'gpt-6.3-astra');
      assert.deepEqual(b.original,row.original);
      assert.deepEqual(b.draft,row.draft);
      const report=createReport({source,result,blocks,options,fingerprints});
      assert.deepEqual(report.research.windows[0].matchedStudy,b);
      assert.equal(inspect(blocks,null,{domain:'general'})[0].matchedStudy,undefined);
      assert.equal(result.blocks[0].matchedStudy,undefined);
      if(extra){
        extra.rows[0].clipped=true;
        assert.equal(inspect(result.blocks,extra,options)[0].matchedStudy,undefined);
      }
    }
    assert.equal(JSON.stringify(summarize(result.blocks,120)),base);
  }
});
test('a short target, a later introduction chunk or a missing figure number is out of scope',()=>{
  for(const s of [testPaper('figure',119),testPaper('introduction',70),testPaper('abstract',75),
    testPaper('methods'),testPaper('figure').replace('Fig. 6','these measurements')]){
    assert.equal(inspect(analyze(s).blocks)[0].matchedStudy,undefined);
  }
  const rows=inspect(analyze(testPaper('introduction',240)).blocks);
  assert.ok(rows[0].matchedStudy);assert.equal(rows[1].matchedStudy,undefined);
  assert.equal(inspect(analyze(testPaper('abstract')).blocks,null,{abstractMetric:'shift'})[0].matchedStudy,undefined);
});
