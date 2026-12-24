'use strict';
// Inputs are already masked paragraphs, one at a time. No position or parent
// information reaches this stage. Only measured counts and differences.
const {frequencies}=require('../../lib/note-pattern');
const {wordPattern}=require('../../lib/structure');
const {createInterface}=require('node:readline');
const {createHash}=require('node:crypto');
const functionStart=new Set('a the an there here these those this that our we i he they it in to as if where because when while unlike therefore whereas for by with from no one another such is are although however both before after without since then first thus yet hence using given each more despite only all most some many at on among across rather than under also finally instead now'.split(' '));
function lexical(view){
  const keep=new Map();
  let prev=null,n=0;
  for(const m of view.matchAll(wordPattern)){
    const v=m[0],key=v.toLowerCase();
    const valid=/^[A-Za-z]{1,19}$/.test(v)&&(!/[A-Z]/.test(v)||functionStart.has(key)&&!/[A-Z]/.test(v.slice(1)));
    if(!valid||v.length===1&&key!=='a'&&key!=='i'){prev=null;continue;}
    const start=m.index,end=start+v.length;
    n++;
    if(!keep.has(key))keep.set(key,{start,end});
    if(prev&&/^\s+$/.test(view.slice(prev.end,start))){
      const phrase=prev.key+' '+key;
      if(!keep.has(phrase))keep.set(phrase,{start:prev.start,end});
    }
    prev={key,start,end};
  }
  return {keep,n};
}
function positions(view){
  const parts=lexical(view);
  const grammar=Array.from(frequencies(view)).filter(([k])=>k!=='p/_/_');
  const incidence=10/Math.sqrt(Math.max(25,parts.n));
  const counters=new Map();
  for(const k of parts.keep.keys())counters.set('w/'+k,incidence);
  for(const [k,v] of grammar)counters.set('g/'+k,v);
  return counters;
}
function contributions(view,recipe,detail=false){
  const x=positions(view);
  const terms=[];
  let raw=0,lexical=0,grammar=0;
  for(const [k,w] of recipe){
    const value=x.get(k)||0;
    const part=Math.max(-4,Math.min(4,(value-w.mean)/w.scale))*w.delta;
    if(k.startsWith('w/'))lexical+=part;else grammar+=part;
    raw+=part;
    if(detail)terms.push({k,part,value});
  }
  return {raw,grammar,lexical,...(detail?{terms}:{})};
}
module.exports={lexical,positions,contributions};
async function run(){
  const path=process.argv[2];
  const recipe=path&&require(path);
  for await(const line of createInterface({input:process.stdin,crlfDelay:Infinity})){
    const {id,text}=JSON.parse(line);
    const hash=createHash('sha256').update(text).digest('hex');
    if(recipe){
      const v=contributions(text,recipe);
      console.log(JSON.stringify({id,hash,...v}));
    }else console.log(JSON.stringify({id,hash,x:Array.from(positions(text))}));
  }
}
if(require.main===module)run().catch(e=>{console.error(e);process.exitCode=1;});
