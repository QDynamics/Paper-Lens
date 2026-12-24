'use strict';
// Build a minimal projection of two actual reports on one fictional manuscript.
const fs=require('node:fs');
const path=require('node:path');
const assert=require('node:assert/strict');
const {run,parse,readText}=require('./analyze.cjs');
const {read,combine,matchSource}=require('../ui/pair-core');
const file=name=>path.join(__dirname,'..','examples',name);
const draft=file('coincidence.md'),dest=file('compare-demo.json');
async function report(domain){
  const r=await run(parse([draft,'--domain',domain]));
  return {schema:r.schema,version:r.version,inputs:{sha256:r.inputs.sha256,characters:r.inputs.characters},
    settings:r.settings,research:{summary:r.research.summary,windows:r.research.windows.map(w=>{
      const {id,start,end,line,column,kind,section,words,role,firstSentence,lastSentence,firstParagraph,
        lastParagraph,state,engine,raw,reference}=w;
      return {id,start,end,line,column,kind,section,words,role,firstSentence,lastSentence,firstParagraph,
        lastParagraph,state,engine,raw,reference};
    })}};
}
(async()=>{
  const sample={source:await readText(draft),a:await report('general'),b:await report('physics')};
  const a=read(sample.a),b=read(sample.b);
  await matchSource(a,sample.source);
  const pair=combine(a,b);
  assert.equal(pair.shared,256);
  assert.deepEqual(pair.counts.a,{windows:1,words:69});
  assert.equal(pair.counts.none.words,187);
  assert.ok(pair.rows.every(w=>w.left.raw===w.right.raw));
  const text=JSON.stringify(sample,null,2)+'\n';
  if(process.argv[2]==='--record')fs.writeFileSync(dest,text,{encoding:'utf8',flag:'wx'});
  assert.equal(fs.readFileSync(dest,'utf8'),text);
  console.log('Verified compare demo, 69/256 words vs 0/256 words, unchanged raw scores.');
})().catch(e=>{console.error(e);process.exitCode=1;});
