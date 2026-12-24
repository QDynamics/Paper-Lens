'use strict';
const {protect,tokenize}=require('../../lib/prose');
const {wordPattern,compact}=require('../../lib/structure');
const {local}=require('../../lib/detect');
const {contextSlices,values}=require('../../lib/neighborhood');
const {createInterface}=require('node:readline');
const test=new Set(),known=new Set(),avoid=new Set();
function check(words,table,add=false){
  for(let j=18;j<=words.length;j++){
    const key=words.slice(j-18,j).join(' ');
    if(add)table.add(key);else if(table.has(key))return true;
  }
  return false;
}
async function run(){
 const stream=createInterface({input:process.stdin,crlfDelay:Infinity});
 for await(const line of stream){
  const row=JSON.parse(line);
  const {set,paper,part,origin}=row;
  const view=protect(row.text).text;
  const words=tokenize(view.toLowerCase());
  if(set==='dev'||set==='ref'){
    const start=Math.floor((words.length-120)/2);
    check(set==='dev'?words.slice(start,start+120):words,known,true);continue;
  }
  if(set==='test-original'){
    check(words,test,true);
    if(check(words,known))avoid.add(paper);
    continue;
  }
  const n=words.length, base={set,paper,part,origin,n,novel:row.novel,overlap:avoid.has(paper)};
  const id=set+'-'+paper+'-'+origin+'-'+part;
  if(n<80||n>360){console.log(JSON.stringify({...base,id,skip:'length'}));continue;}
  if(set==='cal'&&check(words,test)){console.log(JSON.stringify({...base,id,skip:'overlap'}));continue;}
  const pos=[0];
  for(const ch of row.text)pos.push(pos.at(-1)+ch.length);
  const gold=row.gold.map(([a,b])=>[pos[a],pos[b]]);
  const toks=Array.from(view.matchAll(wordPattern),m=>[m.index,m.index+m[0].length]);
  const labels=toks.map(([l,r])=>Number(gold.some(([a,b])=>a<r&&b>l)));
  const count=(a,b)=>labels.slice(a,b).reduce((s,k)=>s+k,0);
  const slices=contextSlices(view);
  if(!slices.length||slices.reduce((s,x)=>s+x.hi-x.lo,0)!==n)throw Error('Unexpected length');
  let end=toks.at(-1)[1];
  while(end<view.length&&/[.!?,”’"')\]]/.test(view[end]))end++;
  const whole=compact(view.slice(toks[0][0],end));
  console.log(JSON.stringify({...base,id:id+'-whole',text:whole,rank:local(whole,'masked').meanRank,span:-1,y:count(0,n)}));
  for(const s of slices){
    const {text,i,lo,hi,coarse}=s;
    const raw=values(text);
    console.log(JSON.stringify({...base,id:id+'-'+i,text,span:i,words:hi-lo,y:count(lo,hi),
      coarseWords:coarse?coarse[1]-coarse[0]:0,coarseY:coarse?count(...coarse):0,...raw}));
  }
 }
}
run().catch(e=>{console.error(e.message);process.exitCode=1;});
