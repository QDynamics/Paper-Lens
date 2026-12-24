'use strict';

// Prepare an unranked list for the annotator, or compute both rankings
// after all answers have been sealed. No manuscript text in result rows.
const assert=require('node:assert/strict');
const {createInterface}=require('node:readline');
const {structure}=require('../../lib/structure');
const {science}=require('../../lib/science');
const {inspectPair,words,limit}=require('../../lib/pair-reading');
const {comparisons}=require('../../lib/inspection');
const {createHash}=require('node:crypto');
const digest=x=>createHash('sha256').update(x).digest('hex');
const mode=process.argv[2];
assert.ok(['--questions','--results','--release'].includes(mode));
const pos=x=>[x.start,x.end];

function inspect({paper,text,pair}){
  const d=structure(text),{findings}=science(d);
  const f=findings.find(x=>x.rule==='abstract-value'&&digest(paper+'-'+x.anchor.start)===pair.key);
  assert.ok(f);
  const a=d.sentences[f.sentence];
  const q=f.anchor,r=f.evidence.find(x=>x.label==='Body quantity');
  const p=f.evidence.find(x=>x.label==='Body statement');
  const b=d.sentences.find(s=>s.start===p.start&&s.end===p.end);
  assert.deepEqual([pos(a),pos(b),pos(q),pos(r)],[pair.abstract,pair.passage,pair.target,pair.match]);
  const str=t=>text.slice(t.start,t.end);
  assert.equal(digest(JSON.stringify({a:str(a),b:str(b),q:str(q),r:str(r)})),pair.pairHash);
  const wordsA=words(a,q),wordsB=words(b,r);
  if(mode==='--questions'){
    function question(s,target,arr){
      return {text:s.text,focus:[target.start-s.start,target.end-s.start],value:str(target),
        tokens:arr.map(t=>[str(t),...pos(t)])};
    }
    return {i:pair.i,a:question(a,q,wordsA),b:question(b,r,wordsB)};
  }
  const c=inspectPair(a,q,b,r);
  const widget=comparisons(d,findings,text).find(x=>x.finding===f.id);
  const bad=[];
  function check(k,s,target,list){
    const selected=c[k],part=widget?.[k];
    assert.ok(selected.length<=limit);
    const base=list.slice().sort((x,y)=>x.gap-y.gap||x.start-y.start).slice(0,limit);
    if(!part||part.start!==s.start||part.end!==s.end||part.focus.start!==target.start||part.focus.end!==target.end)
      bad.push(k+' quote');
    for(const t of selected){
      if(!list.some(x=>x.start===t.start&&x.end===t.end)||s.text.slice(t.start-s.start,t.end-s.start)!==str(t)||
        t.start<target.end&&t.end>target.start)bad.push(k+' position');
    }
    if(mode==='--release'&&part){
      const policy=require('../../lib/pair-policy');
      assert.deepEqual(part.cues,policy.enabled?selected:[]);
    }
    return {base:base.map(pos),candidate:selected.map(pos),capacity:Math.min(limit,list.length)};
  }
  return {i:pair.i,key:pair.key,decision:f.status,a:check('abstract',a,q,wordsA),b:check('body',b,r,wordsB),bad};
}
(async()=>{
  for await(const line of createInterface({input:process.stdin,crlfDelay:Infinity}))
    console.log(JSON.stringify(inspect(JSON.parse(line))));
})().catch(e=>{console.error(e);process.exitCode=1;});
