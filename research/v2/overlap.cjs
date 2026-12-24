'use strict';
const {protect,tokenize}=require('../../lib/prose');
const {createInterface}=require('node:readline');
const {wordPattern}=require('../../lib/structure');
const grams=new Map(),reasons=new Map(),splits=new Map();
function exclude(paper,reason){
  if(!reasons.has(paper))reasons.set(paper,new Set());
  reasons.get(paper).add(reason);
}
function words(r){
  const clean=r.set==='dev'?protect(r.text).text:r.text;
  const seq=tokenize(clean.toLowerCase());
  if(r.set!=='dev')return seq;
  const start=Math.floor((seq.length-120)/2);
  return seq.slice(start,start+120);
}
const lines=createInterface({input:process.stdin,crlfDelay:Infinity});
lines.on('line',line=>{
  const r=JSON.parse(line);
  const seq=words(r);
  for(let i=18;i<=seq.length;i++){
    const key=seq.slice(i-18,i).join(' ');
    if(r.set==='physics'){
      splits.set(r.paper,r.part);
      if(!grams.has(key))grams.set(key,new Set());
      const papers=grams.get(key);
      papers.add(r.paper);
      for(const paper of papers)if(splits.get(paper)!==r.part){
        exclude(paper,'cross-split');
        exclude(r.paper,'cross-split');
      }
    }else if(grams.has(key))for(const p of grams.get(key))exclude(p,r.set);
  }
});
lines.on('close',()=>console.log(JSON.stringify(Object.fromEntries([...reasons].map(([k,v])=>[k,[...v]])))));
