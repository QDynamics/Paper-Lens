'use strict';
// Replay every production choice from its retained numbers, including nulls.
const assert=require('node:assert/strict');
const {createInterface}=require('node:readline');
const {inspect}=require('../../lib/abstract-scan');
const {reference}=require('../../lib/signals');
function replay({s,v,scores}) {
  const blocks=v.spans.map((b,i)=>({...b,id:i,section:0,eligible:true,kind:s,
    ref:s==='abstract'?(b.role?'abstract':null):b.n<90?'short':'body',
    engine:s==='abstract'?'rank':'contrast'}));
  const out={};
  for(const key of ['quick','desklib','luca']){
    const extra=key==='quick'?null:scores[key];
    out[key]=['p05','p01'].map(budget=>{
      const rows=inspect(blocks,extra,{domain:'physics',budget});
      const codes=rows.map(b=>b.check?Number(b.check.above):null);
      if(s==='abstract'||(v.n!==89&&v.n!==90)||rows[0].clipped)return {codes};
      const b=rows[0];
      const grid=[60,120].map((width,i)=>{
        const raw=key==='quick'?v.spans[0].both[i]:b.raw;
        const ref=reference(raw,width===60?'short':'body',b.engine,budget,s+width);
        return Number(ref.above);
      });
      assert.deepEqual(codes,[grid[v.n-89]]);
      return {codes,grid};
    });
  }
  return out;
}
(async()=>{
  for await(const line of createInterface({input:process.stdin,crlfDelay:Infinity}))
    process.stdout.write(JSON.stringify(replay(JSON.parse(line)))+'\n');
})().catch(e=>{console.error(e.stack);process.exitCode=1;});
