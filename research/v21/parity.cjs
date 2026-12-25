'use strict';
// Exercise the shipping code on exact stored window margins, not on papers.
const {compareSections}=require('../../lib/section-review');
const {reference}=require('../../lib/signals');
const assert=require('node:assert/strict');
const cases=JSON.parse(require('node:fs').readFileSync(0,'utf8'));
let checks=0;
for(const [engine,rows,score,old,decisions] of cases){
  for(const [i,budget] of ['p05','p01'].entries()){
    const blocks=rows.map(([n,raw],id)=>{
      const ref=n>=90?'body':'short',role=ref==='body'?'introduction120':'introduction60';
      return {id,n,engine,role,ref,kind:'introduction',section:0,raw,check:reference(raw,ref,engine,budget,role)};
    });
    const [r]=compareSections(blocks,{budget});
    assert.equal(r.mean.score,score);
    assert.equal(r.mean.above,decisions[i]);
    assert.equal(r.coverage.above,old[i]);
    checks++;
  }
}
assert.equal(checks,30600);
console.log('Verified 30600 section comparisons');
