'use strict';
// No confidential text or per-document score is written to the log.
const {createInterface}=require('node:readline');
const {createHash}=require('node:crypto');
const {analyze,compactReview}=require('../../lib/manuscript');
const {inspect}=require('../../lib/abstract-scan');
const {prepareLocal,localPayload,readLocal}=require('../../lib/local-sentences');
const {createReport}=require('../../lib/audit');
const {adapters}=require('../../lib/adapters');
const sha=t=>createHash('sha256').update(t,'utf8').digest('hex');
const engines=process.argv.slice(2);
const numbers={documents:0,sentences:0,rows:0,outputs:0,requests:0};
const digest=createHash('sha256');
function ensure(ok,name){
  if(!ok)throw new Error(name+' at abstract '+numbers.documents);
}
function one(x){
  const head='Abstract\n\n';
  const source=head+x.text;
  const result=compactReview(analyze(source));
  const options={sentenceEffects:true};
  const plan=prepareLocal(result,source,options);
  const batch=localPayload(plan);
  ensure(plan.tables.length===1&&plan.original===1,'base request');
  const lines=plan.tables[0].rows.filter(r=>!r.reason);
  ensure(lines.length===x.lines.length,'line count');
  const pairs=[x.base];
  for(const [i,row] of lines.entries()){
    const [sentence,a,b,n,scores]=x.lines[i];
    ensure(row.start===a+head.length&&row.end===b+head.length&&sentence===row.sentence&&row.words===n,'input range');
    ensure(!pairs[row.slot]||pairs[row.slot][0]===scores[0],'deduplicated input');
    pairs[row.slot]=scores;
  }
  ensure(pairs.length===batch.texts.length,'batch length');
  for(const [i,t] of batch.texts.entries())ensure(sha(t)===pairs[i][0],'detector input');
  const fingerprint=sha(JSON.stringify(batch.texts));
  numbers.requests+=batch.texts.length;
  for(const [j,engine] of engines.entries()){
    // Reconstitute the ancillary message fields. All channels, margins
    // and truncation states are from the actual saved GPU measurements.
    const rows=pairs.map(r=>r[j+1]);
    const extra=readLocal(plan,{rows,engine,primary:batch.primary,schema:'paper-lens-scores/2',
      revision:adapters[engine].revision,device:'cuda',precision:'fp16',fingerprint},engine);
    const blocks=inspect(result.blocks,extra,options);
    const report=createReport({source,result,options,extra,blocks,imported:true});
    const w=report.research.windows[0],a=w.sentenceEffects.rows.filter(r=>!r.reason);
    ensure(w.raw===x.base[j+1].margin&&w.sentenceEffects.evaluated===lines.length&&a.length===lines.length,'report count');
    for(const [i,row] of a.entries()){
      const [sentence,start,end,n,scores]=x.lines[i];
      const target=scores[j+1];
      ensure(row.start===start+head.length&&row.end===end+head.length&&row.sentence===sentence&&row.words===n,'range');
      ensure(row.after===target.margin&&row.change===target.margin-w.raw&&row.remaining===w.words-n,'margin');
      ensure(JSON.stringify(row.rawChannels)===JSON.stringify(target.raw)&&!('above' in row)&&!('threshold' in row),'channels');
      digest.update(JSON.stringify([engine,fingerprint,start,end,w.raw,row.after,row.change])+'\n');
      numbers.rows++;
    }
    numbers.outputs++;
  }
  numbers.documents++;
  numbers.sentences+=lines.length;
}
async function run(){
  ensure(engines.length===2&&new Set(engines).size===2,'engine list');
  for await(const line of createInterface({input:process.stdin,crlfDelay:Infinity}))one(JSON.parse(line));
  console.log(JSON.stringify({...numbers,engines,digest:digest.digest('hex')}));
}
run().catch(e=>{console.error(e.message);process.exitCode=1;});
