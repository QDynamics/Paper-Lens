'use strict';

const fs=require('node:fs'),path=require('node:path');
const {science}=require('../../lib/science');
const {structure}=require('../../lib/structure');
const {parseData}=require('../../lib/datasets');
const dev=require('../../test/fixtures/extrema.json');
function check(item,data=dev.data){
  const paper='Results\n'+item.claim;
  const findings=science(structure(paper),parseData(JSON.stringify([{...data,...item.data}]))).findings;
  const hits=findings.filter(f=>f.rule==='figure-comparison'||f.rule==='figure-link');
  const hit=hits[0];
  const actual=hit?.status||'none',panel=item.claim.match(/Fig(?:ure)?\.?\s*\d+\s*\(?([a-z])\b/i)?.[1];
  const correct=hits.length===1&&item.status===actual&&panel===hit?.panel;
  const indices=hit?.evidence.filter(v=>v.external!=null).map(v=>v.external===0?v.point:-1)||[];
  const located=item.anchor?!!hit&&paper.slice(hit.anchor.start,hit.anchor.end)===item.anchor:undefined;
  const linked=item.links?JSON.stringify(indices)===JSON.stringify(item.links):undefined;
  const extras=findings.filter(f=>f!==hit&&f.status==='conflict').map(f=>f.rule);
  const additional=item.also?findings.some(f=>f.rule===item.also&&f.status==='insufficient'):undefined;
  const pass=correct&&linked!==false&&located!==false&&additional!==false&&!extras.length;
  return {key:item.key,expected:item.status,actual,correct,located,linked,indices,additional,extras,pass};
}
function report(rows){
  const count=k=>[rows.filter(r=>r[k]===true).length,rows.filter(r=>typeof r[k]==='boolean').length];
  return {passed:count('pass'),statusAndPanel:count('correct'),anchor:count('located'),pointLinks:count('linked'),
    abstention:[rows.filter(r=>r.expected==='insufficient'&&r.correct).length,rows.filter(r=>r.expected==='insufficient').length],rows};
}
if(require.main===module){
  if(process.argv.includes('--stdin')){
    const input=JSON.parse(fs.readFileSync(0,'utf8'));
    process.stdout.write(JSON.stringify(report(input.flatMap(d=>d.tests.map(t=>check(t,d.data))))));
  }else{
    const r=report(dev.tests.map(t=>check(t)));
    const initial=process.argv.includes('--initial'),filename=path.join(__dirname,'results','extrema-'+(initial?'initial':'current')+'.json');
    const out=JSON.stringify(r,null,2)+'\n';
    if(process.argv.includes('--check')){
      if(fs.readFileSync(filename,'utf8').replace(/\r\n/g,'\n')!==out)throw Error('Extrema output changed.');
    }else fs.writeFileSync(filename,out,{flag:initial?'wx':'w'});
    const {rows,...summary}=r;
    console.log(summary);
    for(const x of rows)if(!x.pass)console.log(x.key,x.expected,x.actual,x.located,x.linked);
  }
}
module.exports={check,report};
