'use strict';
const {createInterface}=require('node:readline');
const {structure,compact,wordPattern}=require('../../lib/structure');
const {score,selected}=require('../../lib/signals');
const {context,without}=require('../../lib/context');
const {shift}=require('../../lib/phrasing');
const {weights}=require('../../lib/abstract-language.json');

function prepare(text,regions){
  const head='Abstract\n\n';
  const d=structure(head+text,'auto','auto');
  const panels=selected(score(d),null,'p05','physics','shift');
  const count=d.tokens.length;
  if(panels.length!==1||panels[0].ref!=='abstract'||panels[0].engine!=='shift'||
    !panels[0].eligible||panels[0].unmatched||panels[0].n!==count)return {reason:'abstract',count};
  const block=panels[0];
  const list=context(block,d),lines=[];
  if(list.some(l=>l.clipped)||list.reduce((a,b)=>a+b.words.length,0)!==count)return {reason:'sentence',count};
  for(const [i,v] of list.entries()){
    const n=v.words.length;
    if(n<6||count-n<30)continue;
    const erase=without(block,v);
    if(!erase||erase.words!==count-n)return {reason:'length',count};
    const single=compact(d.masked.slice(v.start,v.end));
    const near=compact(d.masked.slice(list[Math.max(0,i-1)].start,list[Math.min(list.length-1,i+1)].end));
    const rest=compact(d.masked.slice(block.start,v.start)+' '+d.masked.slice(v.end,block.end));
    if(Math.abs(shift(rest,weights)-erase.raw)>1e-10)throw Error('Selection mismatch');
    lines.push({i,n,start:v.start-head.length,end:v.end-head.length,delta:erase.delta,views:[single,near,rest]});
  }
  if(lines.length<2)return {reason:'short',count};
  // All request strings are decided before looking at the target intervals.
  const gold=p=>regions.some(([a,b])=>a<=p&&p<b);
  let total=0,partial=0;
  for(const t of d.tokens){
    total+=+gold(t.start-head.length);
    partial+=+(gold(t.start-head.length)!==gold(t.end-head.length-1));
  }
  for(const l of lines)l.y=list[l.i].words.reduce((a,w)=>a+Number(gold(w.start-head.length)),0);
  return {count,partial,total,lines,base:block.text,phrasing:block.raw,threshold:block.check.threshold,reason:'ok'};
}
function parts(text){
  const n=(text.match(wordPattern)||[]).length;
  const value=shift(text,weights);
  if(n<6||value==null||!Number.isFinite(value))throw Error('Invalid sentence input');
  return {n,value};
}
async function run(){
  for await(const line of createInterface({input:process.stdin,crlfDelay:Infinity})){
    const x=JSON.parse(line);
    console.log(JSON.stringify(process.argv[2]==='words'?parts(x.text):prepare(...x)));
  }
}
if(require.main===module)run().catch(e=>{console.error(e);process.exitCode=1;});
module.exports={prepare,parts};
