'use strict';
// The paper and mixed benchmarks were frozen before the proof restriction.
// Replay their original denominator, and explicitly record every affected ID.
const {reference}=require('../../lib/signals');
const {createHash}=require('node:crypto');
function originalWindow(b,id){
  const before=b.eligible&&b.ref&&reference(b.raw,b.ref,b.engine,'p05',b.role);
  if(!before){
    if(b.check)throw Error('Unexpected extra comparison '+id);
    return false;
  }
  if(!b.check){
    if(b.unmatched!=='proof')throw Error('Unexpected missing comparison '+id);
    const h=createHash('sha256').update(b.text).digest('hex');
    console.log(JSON.stringify({proof:{id,n:b.n,sha256:h,reason:b.unmatched}}));
  }
  return true;
}
module.exports={originalWindow};
