'use strict';
const {parts,changed,compareDrafts,sensitive}=require('../../lib/revision');
const {pairChanges}=require('../../lib/revision-focus');
const {updatePriority}=require('./intent-rank.cjs');
const {features}=require('./intent-features.cjs');
const assert=require('node:assert/strict');
const {createInterface}=require('node:readline');
function tokens(text){return Array.from(text.matchAll(/\S+/gu),m=>({start:m.index,end:m.index+m[0].length}));}
function covered(words,spans){
  const items=[];
  for(let i=0;i<words.length;i++)if(spans.some(r=>r!=null&&r.start<words[i].end&&r.end>words[i].start))items.push(i);
  return items;
}
function evaluate(before,after){
  const original=parts({text:before,start:0}),current=parts({text:after,start:0});
  const left=tokens(before),right=tokens(after);
  const minus=changed(current,original),plus=changed(original,current);
  const size=(a,b)=>covered(a.filter(t=>/[\p{L}\p{N}]/u.test(t.key)),b).length;
  const pair=pairChanges(before,after);
  const old=pair.edits.map(v=>v.prior).filter(Boolean),now=pair.edits.map(v=>v.now).filter(Boolean);
  for(const [spans,txt] of [[old,before],[now,after]])for(const [i,x] of spans.entries()){
    assert(x.end>x.start&&x.start>=0&&x.end<=txt.length&&txt.slice(x.start,x.end).trim());
    assert(!i||spans[i-1].end<=x.start);
  }
  const data=compareDrafts(before,after,'plain');
  const z=data.events[0];
  const ok=data.events.length===1&&data.original===1&&data.current===1&&z.type==='revised'&&
    z.old===before.trim()&&after.slice(z.start,z.end)===after.trim();
  const whole=[covered(left,minus),covered(right,plus)];
  const cues=features(before,after,pair.edits);
  const {widest,big,net}=cues.semantic;
  const priorities={cue:Number(sensitive(before,after).length>0),
    count:Math.max(size(original,minus),size(current,plus)),
    initial:updatePriority(before,after,pair.edits),proposal:widest+big+.5*net};
  return {n:[left.length,right.length],ok,skip:pair.skip,ambiguous:pair.ambiguous,
    edits:pair.edits.length,spans:old.length+now.length,
    features:cues,
    marks:{today:[[],whole[1]],reverse:whole,paired:[covered(left,old),covered(right,now)]},priorities};
}
async function run(){
  for await(const line of createInterface({input:process.stdin,crlfDelay:Infinity})){
    const [a,b]=JSON.parse(line);
    console.log(JSON.stringify(evaluate(a,b)));
  }
}
if(require.main===module)run().catch(e=>{console.error(e);process.exitCode=1;});
module.exports={tokens,covered,evaluate};
