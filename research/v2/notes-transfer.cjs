'use strict';
// Run the same manual Abstract path as the app. Retain no paper text or excerpts.
const {createInterface}=require('node:readline');
const {createHash}=require('node:crypto');
const assert=require('node:assert/strict');
const {analyze}=require('../../lib/manuscript');
const {inspect}=require('../../lib/abstract-scan');
const {noteComparison}=require('../../lib/note-comparison');
const sha=s=>createHash('sha256').update(s).digest('hex');

function reading(raw,cut,hit) {
  assert.ok(Number.isFinite(raw)&&Number.isFinite(cut));
  assert.equal(hit,raw>cut);
  return {raw,cut,hit};
}
function examine({key,text}){
  const manuscript=analyze(text.replace(/\r\n?/g,'\n'),'auto',{profile:'abstract'});
  const {blocks,noteSources}=manuscript;
  const record={key,hash:sha(text),n:manuscript.doc.tokens.length,
    sections:manuscript.doc.sections.length,windows:blocks.length};
  for(const budget of ['p05','p01']){
    const options={domain:'physics',budget,noteComparison:true};
    const note=noteComparison(noteSources,options).items.find(item=>item.role==='abstract');
    const available=['above','at-or-below'].includes(note?.state);
    const status=available?'ready':note?.state||'no-abstract';
    if(budget==='p05')record.note=status;
    else assert.equal(record.note,status);
    if(available)record.noteHit={...record.noteHit,[budget]:note.state==='above'};
    const b=blocks[0];
    let state=status;
    if(available){
      if(blocks.length!==1||!b.eligible||b.ref!=='abstract'||b.unmatched||b.kind!=='abstract')state='window';
      else if(b.n!==record.n||note.words!==b.n||note.window!==b.id||
        note.start!==b.start||note.end!==b.end||noteSources.find(s=>s.role==='abstract').text!==b.text)state='scope';
    }
    if(budget==='p05')record.state=state;
    else assert.equal(record.state,state);
    if(state!=='ready')continue;
    assert.ok(record.n>=120&&record.n<=260);
    record.input=sha(b.text);
    const row=record[budget]={note:reading(note.raw,note.threshold,note.state==='above')};
    for(const abstractMetric of ['rank','combined']){
      const [x]=inspect(blocks,null,{...options,abstractMetric});
      assert.ok(x.check&&x.engine===abstractMetric&&x.text===b.text&&x.n===b.n&&x.start===b.start&&x.end===b.end);
      row[abstractMetric]=reading(x.raw,x.check.threshold,x.check.above);
    }
  }
  return record;
}
(async()=>{
  for await(const line of createInterface({input:process.stdin,crlfDelay:Infinity})){
    const row=JSON.parse(line);
    try{process.stdout.write(JSON.stringify(examine(row))+'\n');}
    catch(e){console.error(row.key);throw e;}
  }
})().catch(e=>{console.error(e.message,e.stack);process.exitCode=1;});
