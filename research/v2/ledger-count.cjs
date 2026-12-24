'use strict';
const {createHash}=require('node:crypto');
const {createInterface}=require('node:readline');
const {vocabulary}=require('../../lib/phrasing');
const hash=x=>createHash('sha256').update(x).digest('hex');

async function run(){
  const parts=['paraphrase','summary'];
  const tallies=parts.map(()=>new Map()),n=[0,0];
  const pairs=[];
  for await(const line of createInterface({input:process.stdin,crlfDelay:Infinity})){
    const r=JSON.parse(line);
    if(r.part!=='derive')throw Error('Only designated derivation articles may supply counts');
    const audit={paper:r.paper,fitted:r.fitted,digest:r.digest,rows:r.cells.map(c=>[c.slot,c.origin.indexOf(120),hash(c.text)])};
    pairs.push(audit);
    if(r.fitted||r.seen)continue;
    const ref=r.cells.find(c=>c.origin[0]===120);
    if(!ref)continue;
    const original=vocabulary(ref.text).keep;
    for(const j of [0,1]){
      const v=r.cells.find(c=>c.origin[j+2]===120);
      if(!v)continue;
      n[j]++;
      const edited=vocabulary(v.text).keep;
      for(const term of new Set([...original.keys(),...edited.keys()])){
        if(original.has(term)===edited.has(term))continue;
        if(!tallies[j].has(term))tallies[j].set(term,[0,0]);
        tallies[j].get(term)[Number(original.has(term))]++;
      }
    }
  }
  const out={pairs};
  for(const j of [0,1]){
    const minimum=Math.max(15,Math.ceil(.01*n[j]));
    const counts=Object.create(null),weights=Object.create(null);
    for(const term of [...tallies[j].keys()].sort()){
      const [a,d]=tallies[j].get(term);
      if(a+d<minimum)continue;
      counts[term]=[a,d];
      const delta=Math.log((a+8)/(d+8));
      if(Math.abs(delta)<.12)continue;
      weights[term]=Math.min(1.6,Math.max(-1.6,delta));
    }
    out[parts[j]]={n:n[j],minimum,counts,weights};
  }
  console.log(JSON.stringify(out));
}
run().catch(e=>{console.error(e);process.exitCode=1;});
