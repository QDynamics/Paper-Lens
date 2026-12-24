'use strict';
// Replay the shipping JS against all stored, eligible mixed and historical
// article windows. The Python experiment was written separately from the UI.
const {createReadStream}=require('node:fs');
const {createGunzip}=require('node:zlib');
const {join}=require('node:path');
const {createHash}=require('node:crypto');
const {createInterface}=require('node:readline');
const assert=require('node:assert/strict');
const {locality}=require('../../lib/locality');
async function rows(name,fn){
  const stream=createReadStream(join(__dirname,'results',name+'.jsonl.gz')).pipe(createGunzip());
  for await(const s of createInterface({input:stream,crlfDelay:Infinity}))fn(JSON.parse(s));
}
async function run(){
  const mixed=new Map(),historical=new Map(),ids=new Set();
  const hash=x=>createHash('sha256').update(x).digest('hex');
  const add=(panel,r)=>{
    if(!panel.has(r.paper))panel.set(r.paper,[]);
    panel.get(r.paper).push({id:Number(r.id.split('-').at(-1)),engine:'desklib',ref:r.ref,eligible:true,clipped:r.desklib_clip,
      kind:r.kind,section:r.section,n:r.n,raw:r.desklib,origin:r.origin});
  };
  await rows('mixed-scores',r=>{if(r.part==='test'&&!r.fitted&&!r.seen&&!r.reused)add(mixed,r);});
  await rows('paper-views',r=>{if(r.part==='strict'&&!Object.values(r.overlap).some(Boolean))ids.add(r.paper);});
  await rows('paper-scores',r=>{if(ids.has(r.paper))add(historical,r);});
  const target=require('./results/mixed-summary.json').screened.candidates.methods.desklib.local;
  for(const p of ['p05','p01']){
    for(const panel of [mixed,historical]){
      const token=[0,0,0,0],flagged=[0,0,0,0];
      let fp=0,count=0,any=0,hits=0,total=0;
      for(const [paper,blocks] of panel){
        const table=locality(blocks,p);
        if(table.state!=='experimental')continue;
        const by=new Map(blocks.map(x=>[x.id,x]));
        const eligible=table.rows.filter(r=>panel===historical||by.get(r.id).origin[0]===r.n);
        const first=eligible.map(r=>[hash('control:'+paper+'-'+r.id),r]).sort((a,b)=>a[0].localeCompare(b[0]))[0]?.[1];
        if(first){fp+=Number(first.above);count++;}
        any+=Number(table.above>0);hits+=table.above;total+=table.total;
        if(panel===historical)continue;
        const sums=[0,0,0,0];
        for(const row of blocks)row.origin.forEach((x,i)=>sums[i]+=x);
        if(!sums[0]||!sums[2]&&!sums[3])continue;
        for(const row of table.rows){
          by.get(row.id).origin.forEach((x,i)=>{token[i]+=x;if(row.above)flagged[i]+=x;});
        }
      }
      if(panel===historical){
        const obs=require('./results/locality.json').transfer.strict.local[p];
        assert.deepEqual([fp,count],obs.control.slice(0,2));assert.equal(hits,obs.hit);assert.equal(obs.any[0],any);
      }else{
        assert.deepEqual([fp,count],target[p].fp.slice(0,2));
        assert.deepEqual(flagged,target[p].mixed.counts.flagged);
        assert.deepEqual(token,target[p].mixed.counts.words);
      }
      console.log(p,panel===historical?'historical':'mixed',count,fp,hits,total);
    }
  }
}
run().catch(e=>{console.error(e);process.exitCode=1;});
