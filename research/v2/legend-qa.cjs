'use strict';
const panel=require('../../test/fixtures/figure-keys.json');
const {science}=require('../../lib/science');
const {structure}=require('../../lib/structure');
const {parseData}=require('../../lib/datasets');
const {createHash}=require('node:crypto');
const fs=require('node:fs'),path=require('node:path');
function check(t,old=false){
  const input=panel.data.slice(0,t.single?1:2).map((r,i)=>({...r,...[t.left,t.right][i]}));
  const data=parseData(JSON.stringify(input)); // 1st pass adds new legend fields after the original parser
  if(old)for(const [i,r] of data.entries())for(const k of ['yAxis','color','marker','lineStyle'])r[k]=input[i][k];
  const text='Results\nAt 20 °C the drive was held fixed. '+t.claim;
  const lines=science(structure(text),data).findings;
  const hits=lines.filter(r=>['figure-link','figure-comparison'].includes(r.rule));
  const actual=hits.map(r=>[r.status,text.slice(r.anchor.start,r.anchor.end),
     ...r.evidence.filter(e=>e.external!=null).map(e=>[e.external,...(e.point==null?[]:[e.point])])]);
  const right=hits.length===t.expect.length;
  const status=right&&t.expect.every(([s],i)=>s===actual[i][0]&&hits[i].panel===t.claim.match(/Fig(?:ure)?\.?\s*\d+\s*\(?([a-z])\b/i)?.[1]);
  const located=t.expect.some(r=>r[1])?right&&t.expect.every((r,i)=>!r[1]||r[1]===actual[i][1]&&
      hits[i].anchor.start>=text.indexOf(t.claim)&&(!i||hits[i].anchor.start>=hits[i-1].anchor.end)):undefined;
  const linked=t.expect.some(r=>r[2])?right&&t.expect.every((r,i)=>!r[2]||JSON.stringify(r.slice(2))===JSON.stringify(actual[i].slice(2))):undefined;
  const extra=lines.filter(r=>!hits.includes(r)&&r.status==='conflict').map(r=>r.rule);
  return {key:t.key,actual,status,located,linked,extra,passed:status&&located!==false&&linked!==false&&!extra.length};
}
function run(old=false){
  const rows=panel.tests.map(t=>check(t,old));
  const count=k=>[rows.filter(r=>r[k]===true).length,rows.filter(r=>typeof r[k]==='boolean').length];
  return {fixture:createHash('sha256').update(JSON.stringify(panel)).digest('hex'),
    passed:count('passed'),status:count('status'),located:count('located'),linked:count('linked'),rows};
}
if(require.main===module){
  const old=process.argv.includes('--initial'),report=run(old);
  const output=path.join(__dirname,'results',old?'legend-initial.json':'legend-current.json');
  const payload=JSON.stringify(report,null,2)+'\n';
  if(process.argv.includes('--check'))require('node:assert/strict').equal(fs.readFileSync(output,'utf8').replace(/\r\n/g,'\n'),payload);
  else if(!process.argv.includes('--view'))fs.writeFileSync(output,payload,{flag:'wx'});
  const {rows,...stats}=report;
  console.log(stats);
  for(const r of rows)if(!r.passed)console.log(r.key,JSON.stringify(r.actual));
}
module.exports={check,run};
