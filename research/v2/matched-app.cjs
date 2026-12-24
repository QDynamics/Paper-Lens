'use strict';
// Sensitivity analysis: use exactly what opening a figure paragraph as Results
// would compare, including borrowed short and generic references.
const {readFileSync}=require('node:fs');
const {structure}=require('../../lib/structure');
const {score,selected,reference}=require('../../lib/signals');
const {adapters,validScore}=require('../../lib/adapters');
const assert=require('node:assert/strict');
const input=JSON.parse(readFileSync(0,'utf8'));
for(const group of input.scored||[])for(const cell of group.cells){
  if(cell.status!=='ok')continue;
  for(const k of Object.keys(adapters))assert.ok(validScore(cell[k],k));
}
for(const [role,values] of Object.entries(input.bounds||{})){
  const ref=role==='abstract'?'abstract':'body';
  for(const [key,expected] of Object.entries(values))for(const budget of ['p05','p01']){
    const z=reference(0,ref,key,budget,role+(role==='abstract'?'0':'120'));
    assert.equal(expected[budget],z.threshold);assert.equal(expected.n,z.n);
    assert.equal(expected[budget+'Base'],z.base);assert.equal(expected[budget+'Role'],z.roleCutoff);
  }
}
function run(row){
  let b=null;
  if(row.source){
    b=score(structure(row.source,'auto','results'))[0];
    assert.ok(b.eligible&&b.check);
    const a=selected([b],null,'p05','physics','combined','edits')[0];
    const {text,n,role,ref,raw,transferred}=b;
    const basics={text,n,role,ref,base:raw,phrase:a.raw,phraseEngine:a.engine,transferred};
    if(!row.hash)return {paper:row.paper,id:row.id,...basics};
  }
  const cuts={};
  for(const engine of new Set(['contrast',row.phraseEngine,'luca','desklib'])){
    if(adapters[engine])assert.ok(validScore(row[engine],engine));
    cuts[engine]={};
    for(const p of ['p05','p01']){
      const cfg=reference(0,row.ref,engine,p,row.role);
      cuts[engine][p]=cfg.threshold;
    }
  }
  return cuts;
}
process.stdout.write(JSON.stringify(input.rows.map(run)));
