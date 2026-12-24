'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const {Index}=require('../research/v2/field-overlap.cjs');
const seq=Array.from({length:80},(_,i)=>'item'+i);
test('Exact 18-word rule survives collisions and keeps derivatives together',()=>{
  const x=new Index(0);
  x.add(seq.slice(0,20),1);
  x.add(seq.slice(2,26),1);
  x.add(seq.slice(9,35),2);
  assert.equal(x.other.size,0);
  x.add(seq.slice(8,35),3);
  assert.deepEqual([...x.other].sort(),[1,2,3]);
  x.add([...seq.slice(0,17),'absent',...seq.slice(21,28)]);
  assert.equal(x.earlier.size,0);
  x.add(seq.slice(0,18));
  assert.deepEqual([...x.earlier],[1]);
});
test('Words on opposite sides of a paper boundary never form a shared run',()=>{
  const x=new Index(1);
  x.add(seq.slice(0,33),1);
  x.add(seq.slice(33),2);
  x.add(seq.slice(21,44));
  assert.equal(x.earlier.size,0);
  x.add(seq.slice(17,55));
  assert.deepEqual([...x.earlier],[2]);
});
test('Compressed index gives the same exclusions as literal matches',()=>{
  const x=new Index(3);
  const owners=new Map(),reused=new Set();
  function insert(p,arr){
    x.add(arr,p);
    for(let i=0;i+18<=arr.length;i++){
      const k=JSON.stringify(arr.slice(i,i+18));
      if(owners.has(k)&&owners.get(k)!==p){reused.add(p);reused.add(owners.get(k));}
      else owners.set(k,p);
    }
  }
  for(let i=0;i<55;i++)insert(i+1,[...seq.slice(i,i+18+(i%3)),...seq.slice(i%5,10)]);
  assert.deepEqual(x.other,reused);
});
