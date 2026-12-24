'use strict';
// Recreate the prospective token and section totals with deployed modules.
const {createInterface}=require('node:readline');
const {createReadStream}=require('node:fs');
const {join}=require('node:path');
const assert=require('node:assert/strict');
const {contrast}=require('../../lib/contrast');
const stats=require('../../lib/body-statistics.json')['120'];
const {bodyValue,reference}=require('../../lib/signals');
const target=require('./results/ledger-final.json');
function check(text,role){
  const original=contrast(text,stats);
  const result=bodyValue(text,original);
  const p=result.phrasing;
  assert.ok(Math.abs(p.contrastPart+p.intercept+p.items.reduce((n,k)=>n+k.contribution,0)-result.raw)<1e-9);
  return ['p05','p01'].map(b=>reference(result.raw,'body','edits',b,role).above);
}
async function run(){
  const root=join(process.argv[2],'body-study');
  const total=['p05','p01'].map(p=>({p,flagged:[0,0,0,0],hits:[0,0],generated:[0,0]}));
  let all=0;
  for(const name of ['prospective','unseen']){
    const path=join(root,name+'.jsonl');
    for await(const line of createInterface({input:createReadStream(path),crlfDelay:Infinity})){
      const a=JSON.parse(line);
      if(a.fitted||a.seen)continue;
      if(a.cells){
        for(const cell of a.cells){
          const flags=check(cell.text,null);all++;
          if(!a.labels[0]||!(a.labels[2]+a.labels[3]))continue;
          for(const [j,hit] of flags.entries())if(hit)cell.origin.forEach((n,i)=>total[j].flagged[i]+=n);
        }
      }else{
        for(const [j,name] of ['introduction','conclusion'].entries()){
          const text=a.sections[name].text;
          if(!text)continue;
          const flags=check(text,name==='introduction'?'introduction120':null);
          all++;
          flags.forEach((hit,i)=>{if(hit)total[i][a.origin==='generated'?'generated':'hits'][j]++;});
        }
      }
    }
  }
  for(const {p,flagged,hits,generated} of total){
    assert.deepEqual(flagged,target.primary.methods.edits[p].mixed.counts.flagged);
    ['introduction','conclusion'].forEach((name,i)=>{
      const entry=target.secondary.unseen[name].methods.edits['physics-'+p];
      assert.equal(hits[i],entry.fp[0]);assert.equal(generated[i],entry.tp[0]);
    });
  }
  console.log('Reconstructed',all,'windows from the original text and both sets of decisions.',JSON.stringify(total));
}
run().catch(e=>{console.error(e);process.exitCode=1;});
