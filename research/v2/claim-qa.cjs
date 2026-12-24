'use strict';
const {structure}=require('../../lib/structure');
const {science}=require('../../lib/science');
const fixtures=require('../../test/fixtures/claim-context.json');
const path=require('node:path'),fs=require('node:fs');
const assert=require('node:assert/strict');
function check([id,a,b,target,expected,cue]){
  const text='## Abstract\n'+a+'\n\n## Results\n'+b;
  const doc=structure(text);
  const clip=v=>text.slice(v.start,v.end);
  const hits=science(doc).findings.filter(r=>['abstract-value','abstract-unresolved'].includes(r.rule)&&
    r.evidence.some(e=>e.label==='Body quantity')&&clip(r.anchor)===target);
  const finding=hits[0],actual=finding?.status||'none';
  const linked=!!finding?.evidence.some(e=>e.label==='Body quantity'&&e.start>text.indexOf('## Results'));
  const markers=finding?.evidence.filter(e=>e.label.startsWith('Check context'))||[];
  const exact=cue?markers.some(e=>clip(e).includes(cue)):null;
  const pass=hits.length===1&&linked&&expected===actual&&exact!==false;
  return {id,expected,actual,linked,exact,pass};
}
function report(){
  const rows=fixtures.map(check);
  return {n:rows.length,pass:rows.filter(r=>r.pass).length,markers:rows.filter(r=>r.exact!=null).length,
      located:rows.filter(r=>r.exact).length,linked:rows.filter(r=>r.linked).length,rows};
}
if(require.main===module){
  const z=report(),{rows,...stats}=z;
  const name=process.argv.includes('--initial')?'initial':'current';
  const dest=path.join(__dirname,'context-claims',name+'.json');
  if(process.argv.includes('--check')||fs.existsSync(dest))assert.deepEqual(JSON.parse(fs.readFileSync(dest)),z);
  else if(!process.argv.includes('--trial'))fs.writeFileSync(dest,JSON.stringify(z,null,1)+'\n',{flag:'wx'});
  console.log(stats);
  for(const r of rows.filter(r=>!r.pass))console.log(r.id,r.expected,r.actual,r.exact);
}
module.exports={check,report};
