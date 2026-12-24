'use strict';
const fs=require('node:fs'),path=require('node:path');
const {structure}=require('../../lib/structure');
const {science}=require('../../lib/science');
const {parseData}=require('../../lib/datasets');
const fixtures=require('../../test/fixtures/role-checks.json');
function check(r){
  const doc=structure(r.text);
  const data=r.data?parseData(JSON.stringify(r.data)):[];
  const {findings}=science(doc,data);
  const hit=findings.find(f=>f.rule===r.rule);
  const value=hit?.status||'none';
  const quote=q=>r.text.slice(q.start,q.end);
  const extras=findings.filter(f=>f.rule!==r.rule&&f.status==='conflict').map(f=>f.rule);
  return {key:r.key,rule:r.rule,expected:r.status,actual:value,
    anchor:r.anchor?!!hit&&quote(hit.anchor).toLowerCase().includes(r.anchor.toLowerCase()):undefined,
    linked:r.evidence?!!hit&&hit.evidence.some(x=>quote(x).includes(r.evidence)):undefined,
    panel:r.panel?hit?.panel===r.panel:undefined,
    otherConflicts:extras,pass:r.status===value&&!extras.length&&(!r.panel||hit?.panel===r.panel)&&
      (!r.anchor||!!hit&&quote(hit.anchor).toLowerCase().includes(r.anchor.toLowerCase()))&&
      (!r.evidence||!!hit&&hit.evidence.some(x=>quote(x).includes(r.evidence)))};
}
function report(cases){
  const rows=cases.map(check);
  const subset=label=>rows.filter(x=>x.expected===label);
  const stats={};
  for(const label of ['conflict','supported','insufficient','review','none']){
    const group=subset(label);
    stats[label]={n:group.length,matched:group.filter(x=>x.actual===label).length,
      emitted:rows.filter(x=>x.actual===label).length};
  }
  return {n:rows.length,passed:rows.filter(x=>x.pass).length,
    unrequestedConflicts:rows.reduce((a,x)=>a+x.otherConflicts.length,0),stats,rows};
}
if(require.main===module){
  const result=report(fixtures);
  const initial=process.argv.includes('--initial');
  const file=path.join(__dirname,'results','role-'+(initial?'initial':'current')+'.json');
  if(process.argv.includes('--check'))require('node:assert/strict').deepEqual(
    JSON.parse(fs.readFileSync(file,'utf8')),JSON.parse(JSON.stringify(result)));
  else fs.writeFileSync(file,JSON.stringify(result,null,2)+'\n',{flag:initial?'wx':'w'});
  console.log(result.passed,'/',result.n,result.stats);
  for(const r of result.rows)if(!r.pass)console.log(r.key,r.expected,r.actual,r.otherConflicts.join(','));
}
module.exports={report,check};
