'use strict';
// Evaluate the actual deployed reference rules for existing fixed scores.
const {reference}=require('../../lib/signals');
const {createInterface}=require('node:readline');
const assert=require('node:assert/strict');
function apply({engine,role,readings}){
  const ref=role==='abstract0'?'abstract':role.endsWith('60')?'short':'body';
  const out={};
  for(const [key,v] of Object.entries(readings)){
    if(v.clipped){out[key]=null;continue;}
    const scores={};
    for(const domain of ['physics','general']){
      for(const budget of ['p05','p01']){
        const q=reference(v.margin,ref,engine,budget,domain==='physics'?role:null);
        assert.ok(q&&q.above===(v.margin>q.threshold));
        scores[domain+'/'+budget]=[q.threshold,q.above,q.centile];
      }
    }
    out[key]=scores;
  }
  return out;
}
(async()=>{
  for await(const s of createInterface({input:process.stdin,crlfDelay:Infinity})){
    const x=JSON.parse(s);
    process.stdout.write(JSON.stringify({hash:x.hash,judgments:apply(x)})+'\n');
  }
})().catch(e=>{console.error(e.message,e.stack);process.exitCode=1;});
