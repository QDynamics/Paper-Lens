'use strict';
const {science}=require('../../lib/science');
const {structure}=require('../../lib/structure');
const fixtures=require('../../test/fixtures/quantity-checks.json');
const path=require('node:path'),fs=require('node:fs');
function check([key,a,b,word,expected,proof]){
  const text='Abstract\n'+a+'\n\nResults\n'+b;
  const doc=structure(text);
  const q=science(doc).findings.filter(f=>['abstract-value','abstract-unresolved'].includes(f.rule));
  const quote=r=>text.slice(r.start,r.end);
  const hits=q.filter(f=>quote(f.anchor)===word);
  const f=hits[0],actual=f?.status||'none';
  const anchor=hits.length===1;
  const linked=f?.evidence.some(r=>quote(r).includes(proof)&&r.start>text.indexOf('Results'))||false;
  const pass=actual===expected&&(expected==='none'||(anchor&&linked));
  return {key,expected,actual,anchor,linked,pass};
}
function report(){
  const rows=fixtures.map(check);
  const tested=rows.filter(x=>x.expected!=='none');
  const stats={};
  for(const status of ['supported','conflict','insufficient','none']){
    const a=rows.filter(r=>r.expected===status);
    stats[status]={n:a.length,pass:a.filter(r=>r.pass).length,emitted:rows.filter(r=>r.actual===status).length};
  }
  return {n:rows.length,passed:rows.filter(r=>r.pass).length,anchors:tested.filter(r=>r.anchor).length,
    links:tested.filter(r=>r.linked).length,stats,rows};
}
if(require.main===module){
  const initial=process.argv.includes('--initial');
  const file=path.join(__dirname,'results','quantities-'+(initial?'initial':'current')+'.json');
  const result=report(),out=JSON.stringify(result,null,2)+'\n';
  if(process.argv.includes('--check')){
    if(fs.readFileSync(file,'utf8').replace(/\r\n/g,'\n')!==out)throw Error('Quantitative outcomes changed');
  }else fs.writeFileSync(file,out,{flag:initial?'wx':'w'});
  const {rows,...summary}=result;
  console.log(summary);
  for(const r of rows)if(!r.pass)console.log(r.key,r.expected,r.actual,r.anchor,r.linked);
}
module.exports={check,report};
