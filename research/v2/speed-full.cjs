'use strict';
// Paired engine timing on previously selected articles. No paper text on stdout.
const {createInterface}=require('node:readline');
const {createHash}=require('node:crypto');
const {readFileSync}=require('node:fs');
const {resolve}=require('node:path');
const {isDeepStrictEqual}=require('node:util');
const {performance}=require('node:perf_hooks');
const os=require('node:os');
const baseline=require('./baseline/files.json');
for(const [name,digest] of Object.entries(baseline)){
  const actual=createHash('sha256').update(readFileSync(resolve(__dirname,'baseline/lib/',name))).digest('hex');
  if(digest!==actual)throw Error('Baseline file mismatch');
}
const old=require('./baseline/lib/detect');
const oldReview=require('./baseline/lib/review');
const {analyze,compactReview,createCache}=require('../../lib/manuscript');
const fictional=require('../../test/fixtures/generated.json').map(r=>r.text).join('\n\n');
const ms=t=>Number((performance.now()-t).toFixed(5));
const body=new Set(['introduction','body','methods','discussion','results','figure']);
function differences(a,b){
  return [...new Set([...Object.keys(a),...Object.keys(b)])].filter(k=>!isDeepStrictEqual(a[k],b[k]));
}
function measure({owner,text}){
  const cache=createCache();
  const rec={id:owner,originalFirst:parseInt(owner[0],16)<8,characters:text.length};
  function earlier(){
    const t=performance.now();
    const x=old.local(text);
    const middle=performance.now();
    const y=oldReview.review(text);
    rec.oldBoth=ms(t);rec.oldDetector=Number((middle-t).toFixed(5));
    rec.oldWords=x.words;rec.oldNotes=y.notes.length;
  }
  function current(){
    const t=performance.now();
    const x=analyze(text,'auto',{},cache);
    rec.full=ms(t);
    const transfer=performance.now();
    const view=structuredClone(compactReview(x));
    rec.clone=ms(transfer);
    rec.words=view.doc.words;
    rec.windows=view.blocks.length;
    rec.eligible=x.summary.assessed;
    rec.compared=x.summary.checked;
    rec.findings=view.checks.findings.length;
    const main=x.doc.sentences.find(v=>body.has(v.kind)&&v.n>=6);
    const s=main||x.doc.sentences.find(v=>v.n>=6);
    rec.edit=main?'body':s?'fallback':'missing';
    if(!s)return;
    rec.at=s.start;
    const revised=text.slice(0,s.start)+'Specifically, '+text.slice(s.start);
    const start=performance.now();
    const reused=analyze(revised,'auto',{},cache);
    rec.warm=ms(start);
    const reset=performance.now();
    const fresh=analyze(revised);
    rec.recomputed=ms(reset);
    delete reused.elapsed;delete fresh.elapsed;
    rec.differences=differences(reused,fresh);
    rec.changedWords=fresh.doc.tokens.length-rec.words;
  }
  if(rec.originalFirst){earlier();current();}else{current();earlier();}
  return rec;
}
async function run(){
  for(let i=0;i<3;i++)measure({owner:i%2?'8':'1',text:fictional});
  console.log(JSON.stringify({node:process.version,cpu:os.cpus()[0]?.model,platform:process.platform,arch:process.arch}));
  let n=0;
  for await(const line of createInterface({input:process.stdin,crlfDelay:Infinity})){
    const row=JSON.parse(line);
    try{console.log(JSON.stringify(measure(row)));}
    catch(e){console.log(JSON.stringify({id:row.owner,failed:e.name}));}
    if(++n%100===0)console.error('Completed',n);
  }
}
run().catch(e=>{console.error(e.name);process.exitCode=1;});
