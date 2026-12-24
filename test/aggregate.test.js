'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const {grouped}=require('../lib/aggregate');
const {reference}=require('../lib/signals');
function row(id,n=120,kind='body',above=false,centile=50){
  const abstract=kind==='abstract',role=kind==='figure'?'figure120':kind==='introduction'?'introduction120':abstract?'abstract0':null;
  const engine=abstract?'rank':'contrast';
  return {id,n,role,kind,ref:abstract?'abstract':'body',engine,check:{centile,above,budget:'p05'}};
}
test('Groups count disjoint words within roles. Highest quarter uses part of the boundary window',()=>{
  const a=[row(0,110,'introduction',true,100),row(1,100,'introduction'),row(2,130,'figure'),row(3,120,'figure'),row(4,140)];
  const [p,i,f]=grouped(a);
  assert.equal(p.words,600);
  assert.equal(i.words,210);
  assert.equal(f.words,250);
  assert.equal(p.upper,(110*100+40*50)/150);
  assert.equal(p.mean,(110*100+490*50)/600);
  assert.equal(p.fraction,110/600);
  assert.equal(i.hits,1);
  assert.equal(f.hits,0);
  assert.equal(p.focus,0);
  assert.equal(p.state,'experimental');
  assert.equal(p.above,true);
  assert.equal(f.above,false);
  assert.deepEqual(p.historical.any.slice(0,2),[273,905]);
  assert.deepEqual(p.historical.aggregate.slice(0,2),[25,905]);
});
test('Absent, short, clipped and unconstrained abstract selections never get paper alarms',()=>{
  const a=Array.from({length:5},(_,id)=>row(id));
  assert.equal(grouped(a)[1].state,'no-windows');
  assert.equal(grouped(a)[0].above,false);
  for(const upd of [{clipped:true},{n:119},{check:null},{engine:'combined',kind:'abstract',ref:'abstract'}]){
    const b=[{...a[0],...upd},...a.slice(1)];
    assert.equal(grouped(b)[0].above,null);
  }
});
test('Only one selected operating point can generate an aggregate, with its own held-out rate',()=>{
  for(const engine of ['luca','desklib'])for(const domain of ['physics','general'])for(const budget of ['p05','p01']){
    const w=Array.from({length:5},(_,i)=>({...row(i),engine,check:reference(1000,'body',engine,budget)}));
    const v=grouped(w,{domain,budget})[0];
    assert.equal(v.above,true);
    assert.equal(v.method,engine);
    assert.ok(v.historical.aggregate[1]>=100);
    assert.equal(v.calibration,212);
    w[4].engine='contrast';
    assert.equal(grouped(w,{domain,budget})[0].state,'different-method');
  }
});
