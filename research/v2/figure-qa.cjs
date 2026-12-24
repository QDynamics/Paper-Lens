'use strict';
const path=require('node:path'),fs=require('node:fs');
const {structure}=require('../../lib/structure');
const {science}=require('../../lib/science');
const {parseData}=require('../../lib/datasets');
const fixtures=require('../../test/fixtures/figure-pairs.json');
function check(t,panel=fixtures){
  const data=parseData(JSON.stringify(panel.data.map((r,i)=>({...r,...[t.left,t.right][i]}))));
  const text='Results\n'+t.claim;
  const f=science(structure(text),data).findings;
  const hits=f.filter(r=>['figure-link','figure-comparison'].includes(r.rule));
  const hit=hits[0],actual=hit?.status||'none';
  const correct=hits.length===1&&t.status===actual&&hit.panel===t.claim.match(/Fig(?:ure)?\.?\s*\d+\s*\(?([a-z])\b/i)?.[1];
  const located=t.anchor?!!hit&&text.slice(hit.anchor.start,hit.anchor.end)===t.anchor:undefined;
  const rows=hit?.evidence.filter(r=>r.external!=null).map(r=>[r.external,r.point])||[];
  const linked=t.links?JSON.stringify(rows)===JSON.stringify(t.links):undefined;
  const extras=f.filter(x=>x!==hit&&x.status==='conflict').map(x=>x.rule);
  return {key:t.key,expected:t.status,actual,correct,located,linked,extras,pass:correct&&located!==false&&linked!==false&&!extras.length};
}
function report(panel){
  const rows=panel.tests.map(t=>check(t,panel));
  const count=k=>[rows.filter(r=>r[k]===true).length,rows.filter(r=>typeof r[k]==='boolean').length];
  return {passed:count('pass'),statusAndPanel:count('correct'),anchor:count('located'),pointLinks:count('linked'),
    abstention:[rows.filter(r=>r.expected==='insufficient'&&r.correct).length,rows.filter(r=>r.expected==='insufficient').length],rows};
}
if(require.main===module){
  const fresh=process.argv.includes('--fresh'),initial=process.argv.includes('--initial');
  const summary=report(fresh?require('../../test/fixtures/figure-transfer.json'):fixtures);
  const filename=path.join(__dirname,'results','figure-'+(fresh?(initial?'transfer-initial':'transfer'):initial?'initial':'current')+'.json');
  const out=JSON.stringify(summary,null,2)+'\n';
  if(process.argv.includes('--check')){
    if(fs.readFileSync(filename,'utf8').replace(/\r\n/g,'\n')!==out)throw Error('Review output changed.');
  }else fs.writeFileSync(filename,out,{flag:initial?'wx':'w'});
  const {rows,...counts}=summary;
  console.log(counts);
  for(const r of rows)if(!r.pass)console.log(r.key,r.expected,r.actual,r.located,r.linked);
}
module.exports={check,report};
