'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const {structure,wordPattern}=require('../lib/structure');
const {candidates}=require('../lib/scan-windows');
const {measure}=require('../research/v2/scan-windows.cjs');
const words=(n,x='count')=>Array.from({length:n},(_,i)=>x+i).join(' ');

test('overlapping windows add one visit at the end, with no duplicate start',()=>{
  for(const n of [29,90,119,120,121,155,180,239,240,241,684]){
    const doc=structure(words(n),'plain','body');
    const {sliding}=candidates(doc);
    assert.equal(sliding.length,n<120?0:1+Math.ceil((n-120)/60));
    if(!sliding.length)continue;
    assert.equal(sliding.at(-1).first,n-120);
    assert.equal(new Set(sliding.map(s=>s.first)).size,sliding.length);
    for(const x of sliding)assert.equal([...x.text.matchAll(wordPattern)].length,120);
  }
});
test('never form a candidate across headers or inside abstracts',()=>{
  const text='## Abstract\n\n'+words(156,'term')+'\n\n## Methods\n\n'+words(113,'before')+
    '\n\n## Results\n\n'+words(132,'after');
  const {base,sliding}=candidates(structure(text,'auto'));
  assert.equal(sliding.length,2);
  assert.ok(sliding.every(w=>!w.text.includes('before')&&w.text.includes('after')));
  assert.ok(base.every(w=>!w.text.includes('term')));
});
test('labels cannot change candidates, paired Unicode offsets use the original text',()=>{
  const a='🧪 '+words(67,'start')+' ',b=words(65,'middle'),t=a+b+' '+words(54,'last');
  const one=measure(t,[]),two=measure(t,[[a.length,a.length+b.length]]);
  assert.deepEqual(two.truth,[[67,132]]);
  assert.deepEqual(two.sliding,one.sliding);
  assert.deepEqual(two.base,one.base);
  for(const x of two.sliding)assert.equal(x.text,t.slice(x.start,x.end));
});
