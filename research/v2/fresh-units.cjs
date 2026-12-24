'use strict';
const {structure,compact,wordPattern}=require('../../lib/structure');
const {windows}=require('../../lib/signals');
const {createInterface}=require('node:readline');
const assert=require('node:assert/strict');

function normalize(t){
  // Diagnostic pass only. Never use its lengths as editor offsets.
  return compact(t.normalize('NFKC').replace(/[\u00ad\u200b]/g,'')
    .replace(/([A-Za-z])[-‐‑]\s+([a-z])/g,'$1$2')
    .replace(/[\u2010-\u2015\u2212]/g,'-').replace(/[’‘]/g,"'").replace(/[“”]/g,'"')
    .replace(/\[\s*\d+(?:[,; \d-]*)\]/g,' ')
    .replace(/\s+([,.;:)!?])/g,'$1').replace(/([(])\s+/g,'$1')
    .replace(/([a-z]),([a-z])/gi,'$1, $2'));
}
function unit(text){
  const doc=structure(text,'auto','auto');
  const n=doc.tokens.length;
  const base={n,length:text.length,figure:doc.sentences.some(s=>s.refs.some(x=>x.kind==='figure'&&x.number)),
    math:doc.tex};
  const skip=reason=>({...base,skip:reason});
  if(doc.sections.length!==1||doc.sections[0].heading?.end)return skip('section');
  if(doc.paragraphs.length!==1)return skip('paragraph');
  const p=doc.paragraphs[0];
  if(['caption','abstract'].includes(p.kind))return skip('role');
  if(n<45||n>360||p.n!==n)return skip('length');
  const items=windows(doc);
  if(!items.length||items.some(x=>!x.eligible))return skip('language');
  if(items.some(x=>x.unmatched||!['body','short'].includes(x.ref))||items.reduce((k,x)=>k+x.n,0)!==n)return skip('other');
  const raw=compact(doc.masked.slice(p.start,p.end));
  const tidy=normalize(raw);
  assert.equal(Array.from(raw.matchAll(wordPattern)).length,n);
  assert.ok(tidy&&p.start>=0&&p.end<=text.length);
  return {...base,start:p.start,end:p.end,raw,tidy};
}
async function run(){
  for await(const line of createInterface({input:process.stdin,crlfDelay:Infinity})){
    const text=JSON.parse(line);
    console.log(JSON.stringify(unit(text)));
  }
}
if(require.main===module)run().catch(e=>{console.error(e);process.exitCode=1;});
module.exports={unit,normalize};
