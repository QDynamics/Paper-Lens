'use strict';
const {createInterface}=require('node:readline');
const {structure}=require('../../lib/structure');
if(!process.argv.includes('--live'))require('./context-claims/snapshot.cjs');
const {science}=require('../../lib/science');
const {createHash}=require('node:crypto');
const digest=s=>createHash('sha256').update(s).digest('hex');
const range=x=>[x.start,x.end];
const withContext=process.argv.includes('--context');
const rank={conflict:0,review:1,insufficient:2,supported:3};
async function run(){
  for await(const line of createInterface({input:process.stdin,crlfDelay:Infinity})){
    const {paper,text}=JSON.parse(line),doc=structure(text);
    const {findings}=science(doc);
    const abs=doc.sentences.filter(s=>s.kind==='abstract');
    const claims=abs.filter(s=>s.quantities.length);
    const links=findings.filter(x=>['abstract-value','abstract-unresolved','scope-count'].includes(x.rule)).map(x=>{
      const q=x.rule==='abstract-unresolved'?undefined:x.evidence.find(x=>x.label==='Body quantity');
      const sentence=x.evidence.find(x=>x.label==='Body statement');
      const abstract=doc.sentences[x.sentence];
      const record={paper,rule:x.rule,actual:x.scopeReview?.before||x.status,abstract:range(abstract),target:range(x.anchor),
        key:digest(paper+'-'+x.anchor.start),match:q&&range(q),passage:sentence&&range(sentence)};
      if(withContext){
        record.after=x.status;
        record.checks=x.scopeReview?.reasons||[];
        record.triggers=x.evidence.filter(e=>e.label.startsWith('Check context')).map(range);
      }
      const clip=x=>text.slice(x.start,x.end);
      if(q&&sentence){
        record.quote={a:clip(abstract),b:clip(sentence),q:clip(x.anchor),r:clip(q)};
        record.pairHash=digest(JSON.stringify(record.quote));
      }
      return record;
    });
    links.sort((a,b)=>rank[a.actual]-rank[b.actual]||a.target[0]-b.target[0]);
    console.log(JSON.stringify({paper,checksum:digest(text),abstract:abs.length,claims:claims.length,
      quantities:claims.reduce((n,s)=>n+s.quantities.length,0),links}));
  }
}
run().catch(e=>{console.error(e);process.exitCode=1;});
