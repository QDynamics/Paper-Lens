'use strict';
const {createInterface}=require('node:readline');
const {analyze,compactReview}=require('../../lib/manuscript');
const {inspect}=require('../../lib/abstract-scan');
const {createReport}=require('../../lib/audit');
const assert=require('node:assert/strict');
function audit(source,format){
  const v=analyze(source,format),blocks=inspect(v.blocks);
  const a=createReport({source,blocks,result:v}).science.panelMentions;
  const worker=compactReview(v);
  const b=createReport({source,blocks,result:worker}).science.panelMentions;
  assert.deepEqual(a,b);
  const rows=v.doc.sentences.map(s=>({start:s.start,end:s.end,tags:[]}));
  let named=0;
  for(const r of a.entries){
    const s=rows[r.sentence];
    assert(s.start===r.start&&s.end===r.end);
    assert(r.reference.start>=s.start&&r.reference.end<=s.end);
    const text=source.slice(r.reference.start,r.reference.end);
    assert(text.match(/\b(?:panels?|fig(?:ure)?s?|ref|[a-z]*ref)/i));
    assert(!r.numberSource||r.origin==='named');
    if(r.numberSource)named++;
    assert(worker.figureExcerpts[r.sentence]);
    s.tags.push(r.number+r.panel);
  }
  return {rows,named};
}
async function run(){
  for await(const line of createInterface({input:process.stdin,crlfDelay:Infinity})){
    const {source,format}=JSON.parse(line);
    console.log(JSON.stringify(audit(source,format)));
  }
}
run().catch(e=>{console.error(e);process.exitCode=1;});
