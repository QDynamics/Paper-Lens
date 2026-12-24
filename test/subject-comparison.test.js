'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const {readFileSync}=require('node:fs');
const {analyze,compactReview}=require('../lib/manuscript');
const {compareSubject}=require('../lib/subject-comparison');
const subjects=require('../lib/references/subjects.json');
const {inspect}=require('../lib/abstract-scan');
const {createReport}=require('../lib/audit');
const {run,parse}=require('../scripts/analyze.cjs');
const sample=readFileSync(require.resolve('../examples/manuscript.md'),'utf8').replace(/\r\n?/g,'\n');
const r=compactReview(analyze(sample));
const comparison=(subject='quantum',extra={})=>compareSubject(r.doc,r.blocks,{subject,...extra});

test('only eligible abstract field groups are present and selection is explicit',()=>{
  assert.deepEqual(Object.keys(subjects.groups).sort(),['physics','quantum']);
  assert.equal(comparison('off'),null);
  assert.equal(compareSubject(r.doc,r.blocks),null);
  assert.equal(comparison('quantum',{rawOnly:true}),null);
  assert.equal(comparison('physics',{domain:'general'}),null);
  for(const subject of ['cs','constructor','__proto__'])assert.throws(()=>comparison(subject),/subject/);
  assert.throws(()=>comparison('quantum',{budget:'p50'}),/budget/);
  assert.equal(comparison().study.length,64);
  assert.equal(comparison().calibration.n,1193);
  assert.equal(comparison('physics').calibration.n,1361);
});

test('study rates, chronology and denominator agree with every selected reference',()=>{
  const f=JSON.parse(readFileSync(require.resolve('../research/v2/fields/comparison.json')));
  for(const [id,g] of Object.entries(f.groups)){
    assert.equal(Object.hasOwn(subjects.groups,id),g.decision.enabled);
    if(!g.decision.enabled)continue;
    for(const budget of ['p05','p01']){
      const item=comparison(id,{budget});
      const b=inspect(r.blocks,null,{budget,abstractMetric:'combined'})[0];
      assert.equal(item.raw,b.raw);
      assert.equal(item.physicsCutoff,b.check.threshold);
      assert.equal(item.physicsAbove,b.check.above);
      assert.equal(item.state,b.raw>item.cutoff?'above':'at-or-below');
      for(const split of ['test','later']){
        for(const role of ['original','write','complete','polish']){
          const paper=role==='original'?g[split].original:g[split].tasks[role].primary;
          for(const key of ['physics','field']){
            const v=paper.methods.combined[budget][key];
            const expected=role==='original'?v:v.variant;
            assert.deepEqual(item[split][role][key],expected.rate);
            assert.equal(expected.rate[1],paper.n);
          }
        }
      }
    }
  }
});

test('subject comparison does not mutate primary windows or leak text into the summary',()=>{
  const blocks=inspect(r.blocks);
  const review=options=>createReport({result:r,source:sample,blocks,options});
  const a=review({}),b=review({subject:'quantum'});
  for(const key of ['summary','windows','groups','adjacent','targets'])assert.deepEqual(a.research[key],b.research[key]);
  assert.equal(a.research.subjectComparison,null);
  assert.deepEqual(a.science,b.science);
  assert.deepEqual(a.archive,b.archive);
  const item=b.research.subjectComparison;
  assert.equal(item.anchor.line,3);
  assert.match(sample.slice(item.anchor.start,item.anchor.end),/^Can alternating/);
  assert.doesNotMatch(JSON.stringify(item),/temperature drift|Can alternating/);
});

test('one supported complete abstract is required, including in a full draft',()=>{
  const stem='The observer counts two photons arriving at each detector during a short pulse. ';
  const prose=n=>stem.repeat(40).split(/\s+/).slice(0,n).join(' ');
  const check=(s,profile='abstract')=>{
    const {blocks,doc}=analyze(s,'auto',{profile});
    return compareSubject(doc,blocks,{subject:'quantum'});
  };
  for(const n of [80,120,360])assert.equal(check(prose(n)).words,n);
  for(const n of [20,70,79,361,800])assert.equal(check(prose(n)).state,'unassessed');
  for(const kind of ['figure','caption','results','introduction'])assert.equal(check(prose(120),kind).state,'unassessed');
  const double=sample+'\n\n# Abstract\n\n'+prose(111);
  assert.equal(check(double,'auto').state,'unassessed');
  const cut={...r.doc,sections:r.doc.sections.map(x=>({...x,n:x.n+20}))};
  assert.equal(compareSubject(cut,r.blocks,{subject:'physics'}).state,'unassessed');
});

test('field score remains local with an optional classifier and follows raw-only policy',async()=>{
  const a=parse(['examples/manuscript.md','--subject','quantum','--budget','p01']);
  const report=await run(a);
  assert.equal(report.settings.subject,'quantum');
  assert.equal(report.research.subjectComparison.test.original.field[0],11);
  for(const opts of [['--raw-only'],['--domain','general']])
    assert.throws(()=>parse(['test','--subject','quantum',...opts]),/Physics/);
  assert.throws(()=>parse(['test','--subject','cs']),/subject/);
  assert.equal(parse(['a','--subject','physics','--engine','luca']).subject,'physics');
});
