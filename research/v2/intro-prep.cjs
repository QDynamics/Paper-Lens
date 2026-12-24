'use strict';
// Match the archived 18-word overlap test. Only the parent process sees text.
const assert=require('node:assert/strict');
const {createInterface}=require('node:readline');
const {tokenize,protect}=require('../../lib/prose');
const {structure}=require('../../lib/structure');
const {parseJournal}=require('../../lib/journal');
const {sectionScope}=require('../../lib/section-scope');
const {locate}=require('../../lib/section-selection');
const prior=new Set(), cal=new Set();
const words=x=>tokenize(x.toLowerCase());
function runs(tokens,table,store=false){
  for(let i=18;i<=tokens.length;i++){
    const key=tokens.slice(i-18,i).join(' ');
    if(store)table.add(key);
    else if(table.has(key))return true;
  }
  return false;
}
function handle(src){
  if(src.set==='ref'||src.set==='dev'){
    let seq=words(protect(src.text).text);
    if(src.set==='dev'){
      const start=Math.floor((seq.length-120)/2);
      assert(start>=0);
      seq=seq.slice(start,start+120);
    }
    runs(seq,prior,true);
    return;
  }
  if(src.set==='calibration'){
    runs(words(structure(src.text,'auto').masked),cal,true);
    return;
  }
  assert(prior.size&&cal.size);
  const {text,meta}=src;
  const clean=text.replace(/^\ufeff/,'').replace(/\r\n?/g,'\n');
  let section=clean;
  const align={status:'direct'};
  if(meta.dataset==='pmc'){
    const doc=sectionScope(parseJournal(clean,'auto'));
    const s=doc.sections.find(a=>a.kind==='introduction'&&a.n);
    section='';
    align.status='missing';
    if(s){
      align.status='refused';
      const first=doc.sentences[doc.paragraphs[s.paragraphs[0]].sentences[0]].first;
      const cursor=doc.tokens[first+Math.floor(s.n/2)].start;
      const call=locate(clean,'auto',cursor);
      if(call){
        assert(call.start>=s.start && call.end<=s.end && call.start<=cursor && cursor<call.end);
        assert.equal(call.profile,'introduction');
        align.status='other-format';
        if(call.format==='auto'){
          section=clean.slice(call.start,call.end);
          Object.assign(align,{status:'located',from:call.start,to:call.end,words:s.n});
        }
      }
    }
  }
  const seq=words(protect(section).text);
  meta.prior=runs(seq,prior);
  meta.calibration=runs(seq,cal);
  return {meta:{...meta,align},text:section};
}
(async()=>{
  let n=0;
  for await(const line of createInterface({input:process.stdin,crlfDelay:Infinity})){
    const result=handle(JSON.parse(line));
    if(result){
      process.stdout.write(JSON.stringify(result)+'\n');
      n++;
    }
  }
  console.error('Screened',n,'fields,',prior.size,'development or reference phrases and',cal.size,'calibration phrases.');
})().catch(e=>{console.error(e.stack);process.exitCode=1;});
