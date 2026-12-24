'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const {structure}=require('../lib/structure');
const {compareDrafts}=require('../lib/revision');
const {revisionScope}=require('../lib/revision-scope');

const s1='The detector operates only under weak illumination at a fixed temperature.';
const s2='The two pulses interrogate opposite sides of the same mechanical resonance.';
const s3='We record the phase before changing the bias.';
function pair(before,after){
  const d=structure(after),r=compareDrafts(before,d);
  const result=revisionScope(d,r);
  const covered=new Set();
  for(const item of result.items){
    const s=d.sentences[item.sentence];
    for(let i=s.first;i<s.first+s.n;i++){
      assert.ok(!covered.has(i));
      covered.add(i);
    }
    assert.ok(item.marked<=item.words);
  }
  assert.equal(result.review,covered.size);
  assert.ok(result.review<=result.words);
  return {d,r,result};
}
test('deleting only a scientific qualifier is visible in context despite adding zero new words',()=>{
  const before=s1+' '+s2;
  const {result,r}=pair(before,before.replace(' only',''));
  assert.equal(result.items.length,1);
  assert.ok(result.review>8);
  assert.equal(result.changed,0);
  assert.equal(result.unaligned,0);
  assert.ok(r.events[0].checks.includes('Scope or interpretation'));
});
test('pure moves, rewrapping and deletions leave current unchanged prose outside the region',()=>{
  const before=[s1,s2,s3].join(' ');
  for(const v of [[s2,s1,s3].join(' '),before.replace('fixed temperature','fixed\n temperature'),s1+' '+s3]){
    assert.equal(pair(before,v).result.review,0);
  }
});
test('an unmatched newly inserted sentence is distinguished from linked rewrites',()=>{
  const after=s1+' '+s3+' '+s2.replace('opposite sides','the two sides');
  const {result,d}=pair(s1+' '+s2,after);
  assert.equal(result.items.length,2);
  assert.equal(result.unaligned,d.sentences[1].n);
  assert.ok(result.items[1].paired);
  assert.ok(result.changed<result.review);
});
test('refuse a previous version offset if the live sentence has moved',()=>{
  const {r}=pair(s1,s1.replace('only ',''));
  assert.throws(()=>revisionScope(structure(s2+' '+s1),r),/Stale/);
  assert.equal(revisionScope(structure(s1),null),null);
});
