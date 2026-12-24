'use strict';
const test=require('node:test');
const assert=require('node:assert/strict');
const {distance,changes}=require('../lib/version-words');

test('The amount of change is symmetric, case independent and bounded',()=>{
  const a='The baseline is stable.',b='The baseline remains stable in air.';
  assert.deepEqual(distance(a,b),{removed:1,added:3,retained:3,amount:0.4});
  assert.deepEqual(distance(b,a),{removed:3,added:1,retained:3,amount:0.4});
  assert.equal(distance(a,'THE baseline \n is stable!').amount,0);
  assert.equal(distance('spins','photons').amount,1);
  assert.equal(distance('red red blue','red blue red').retained,2);
  assert.equal(distance(' ',b),null);
  assert.equal(distance('spins '.repeat(361),b),null);
  assert.equal(distance('spins '.repeat(360),b).removed,360);
});

test('Signed edit links account for every score term and point into the correct draft',()=>{
  const prior='📐 previous fit uses the cold probe twice, twice.';
  const current='📐 Updated fit uses the hot \nprobe twice.';
  const weights={fit:0.3,'cold probe':-1.5,'hot probe':1,twice:1,updated:-.2,previous:.7};
  const d=changes(prior,current,weights,true);
  assert.equal(d.links.length,4);
  assert.ok(d.links.every(x=>['prior','current'].includes(x.side)));
  for(const x of d.links){
    const t=(x.side==='prior'?prior:current).slice(x.start,x.end);
    assert.equal(t.toLowerCase().replace(/\s+/g,' '),x.term);
    assert.equal(x.weight,weights[x.term]*(x.side==='prior'?-1:1));
  }
  assert.ok(Math.abs(d.edit-d.links.reduce((n,x)=>n+x.effect,0))<1e-12);
  assert.equal(d.half,d.final-d.prior/2);
  assert.equal(d.delta,d.final-d.prior);
  assert.equal(changes(current,prior,weights).edit,-d.edit);
  assert.equal(changes(current,prior,weights).delta,-d.delta);
  assert.deepEqual(changes(prior,current,weights).links,[]);
});

test('Only presence changes contribute to the edit term, including after order changes',()=>{
  const before='The flux increased. The flux increased.',after='The flux increased.';
  const d=changes(before,after,{flux:2,'flux increased':-1},true);
  assert.ok(d.removed===3&&d.added===0);
  assert.equal(d.edit,0);
  assert.equal(d.links.length,0);
  assert.notEqual(d.delta,0);
  const swapped=changes('Probe flux.','Flux probe.',{'probe flux':1,'flux probe':-1},true);
  assert.ok(swapped.amount>0);
  assert.equal(swapped.links.length,2);
  assert.equal(changes('probe','',{}),null);
});
