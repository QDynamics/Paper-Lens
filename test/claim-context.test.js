'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const {analyze}=require('../lib/manuscript');
const {createReport}=require('../lib/audit');
const {report}=require('../research/v2/claim-qa.cjs');
function compare(a,b){
  const source='# 🧪 Test\n## Abstract\n'+a+'\n\n## Results\n'+b;
  const result=analyze(source);
  const entries=createReport({source,result,blocks:result.blocks}).science.findings;
  return {value:entries.find(f=>f.rule==='abstract-value'),excerpt:r=>source.slice(r.start,r.end)};
}
test('all 34 local context checks include an exact link to the body quantity and the expected contextual cues',()=>{
  const {n,pass,markers,located,linked}=report();
  assert.deepEqual([n,pass,markers,located,linked],[34,34,19,19,34]);
});
test('different measurement stages withdraw the arithmetic decision and offer both positions for review',()=>{
  const {value:f,excerpt}=compare('The overall collection efficiency is 67%.','The fiber coupling stage has a collection efficiency of 81%.');
  assert.equal(f.status,'insufficient');
  assert.equal(f.scopeReview.before,'conflict');
  assert.ok(f.scopeReview.reasons.includes('stage'));
  assert.equal(excerpt(f.anchor),'67%');
  assert.equal(excerpt(f.evidence.find(e=>e.label==='Body quantity')),'81%');
  assert.equal(excerpt(f.evidence.find(e=>e.label==='Check context · stage')),'overall');
  assert.match(f.why,/stage may differ/);
  assert.ok(f.action);
});
test('identical numbers on different sides of the device cannot establish agreement',()=>{
  const {value:f}=compare('The internal efficiency was 34%.','Our external efficiency was 34%.');
  assert.equal(f.scopeReview.before,'insufficient'); // the previous subject check already abstained
  assert.ok(f.scopeReview.reasons.includes('stage'));
  assert.equal(f.status,'insufficient');
  const same=compare('The internal efficiency was 34%.','Our internal efficiency was 34%.').value;
  assert.equal(same.status,'supported');
  const conflict=compare('The internal efficiency was 34%.','Our internal efficiency was 29%.').value;
  assert.equal(conflict.status,'conflict');
});

test('a change in normalization withdraws an apparent numerical agreement',()=>{
  const {value:f}=compare('The measured loss was 5 percent per cycle.','The measured loss was 5 percent per pulse.');
  assert.equal(f.scopeReview.before,'supported');
  assert.equal(f.status,'insufficient');
  assert.ok(f.scopeReview.reasons.includes('basis'));
});
