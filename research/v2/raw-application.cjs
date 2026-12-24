'use strict';
const {analyze,createCache}=require('../../lib/manuscript');
const {structure,wordPattern}=require('../../lib/structure');
const {score}=require('../../lib/signals');
const compare=process.argv.includes('--compare-release');
const {inspect}=require('../../lib/abstract-scan');
const {createInterface}=require('node:readline');
const {createHash}=require('node:crypto');
const digest=s=>createHash('sha256').update(s).digest('hex');
const cache=createCache();
const preamble=/\b(?:please (?:provide|rewrite|rephrase|revise)|as an AI|here (?:is|are) (?:a|the|your) (?:rewritten|revised|updated|edited|polished|rephrased|improved|requested)|if you (?:need|want|would like)|let me know|changes made|explanation of (?:the )?(?:changes|edits)|the (?:revised|rewritten) (?:text|abstract|version) (?:is|below))\b|[\u3040-\u30ff\u3400-\u9fff]|\x60{3}|^~~~|^\s*(?:#+\s*)?(?:abstract|introduction)\s*[:—]/i;
function evaluate(id,text,a){
  const rows=inspect(a.blocks,null,{abstractMetric:'combined'});
  const [b]=rows;
  const result={id,rawHash:digest(text),artifact:preamble.test(text),units:rows.length,n:a.doc.tokens.length};
  if(rows.length===1&&b.check?.kind==='abstract'){
    Object.assign(result,{rank:b.rank,shift:b.phrasing.value,combined:b.raw,viewHash:digest(b.text)});
  }
  return {result,views:rows.map(row=>row.text)};
}
const lines=createInterface({input:process.stdin,crlfDelay:Infinity});
lines.on('line',line=>{
  const {id,text}=JSON.parse(line);
  // This archived experiment predates the second (typeset) language view.
  // Keep the original coordinate-preserving mask for its score ledger.
  const doc=structure(text,'auto','abstract');
  const previous=evaluate(id,text,{doc,blocks:score(doc,cache)});
  if(!compare)return console.log(JSON.stringify(previous.result));
  const latest=evaluate(id,text,analyze(text,'auto',{profile:'abstract'},cache));
  const strip=rows=>rows.map(t=>t.replace(/\s/g,''));
  const sameLetters=JSON.stringify(strip(previous.views))===JSON.stringify(strip(latest.views));
  const words=rows=>rows.map(t=>t.match(wordPattern)||[]);
  const sameWords=JSON.stringify(words(previous.views))===JSON.stringify(words(latest.views));
  console.log(JSON.stringify({previous:previous.result,latest:latest.result,sameLetters,sameWords}));
});
