'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const {locality}=require('../lib/locality');
const {summarize}=require('../lib/signals');
const one=(id,raw,overrides={})=>({id,raw,eligible:true,n:120,ref:'body',kind:'results',section:3,engine:'desklib',check:{above:true},...overrides});
const demo=()=>[one(0,2),one(1,6),one(2,-1),one(3,3),one(4,8)];

test('adjacent scores have weights 1,2,1 and leave the primary estimate unchanged',()=>{
  const xs=demo();
  const before=summarize(xs,600);
  const profile=locality(xs);
  assert.equal(profile.total,600);
  assert.equal(profile.rows[1].raw,3.25);
  assert.equal(profile.rows[0].raw,10/3);
  assert.deepEqual(profile.rows[1].neighbors,[0,2]);
  assert.equal(profile.aboveWords,120);
  assert.equal(profile.rows[1].solo,true);
  assert.equal(profile.rows[1].above,false);
  assert.equal(profile.observed.articles,933);
  assert.deepEqual(before,summarize(xs,600));
});
test('clipped or different-size blocks never supply neighbor evidence',()=>{
  const xs=demo();
  xs[1].clipped=true;xs.push(one(5,0,{kind:'discussion'}));
  const profile=locality(xs);
  assert.equal(profile.size,5);
  assert.deepEqual(profile.rows.map(x=>x.neighbors),[[],[3],[2,4],[3],[]]);
  xs[0].n=89;
  assert.equal(locality(xs).state,'too-short');
  xs[0].n=90;
  assert.equal(locality(xs).state,'experimental');
  xs[2].ref='abstract';
  assert.equal(locality(xs).state,'too-short');
});
test('no cross-section smoothing or extrapolation to other detection components',()=>{
  const xs=demo();
  xs[2].section=4;
  assert.deepEqual(locality(xs).rows[2].neighbors,[]);
  assert.ok(locality(xs,'p01').cutoff>locality(xs).cutoff);
  assert.equal(locality(xs.map(x=>({...x,engine:'luca'}))),null);
  assert.throws(()=>locality(xs,'none'),/budget/);
  const cutoff=locality(xs).cutoff;
  const ties=locality(xs.map((x,i)=>({...x,raw:cutoff,section:i})));
  assert.equal(ties.above,0);
  assert.ok(ties.rows.every(r=>r.near));
});
