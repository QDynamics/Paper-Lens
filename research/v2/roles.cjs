'use strict';
const {createInterface}=require('node:readline');
const {protect}=require('../../lib/prose');
const {local}=require('../../lib/detect');
const {wordPattern,compact}=require('../../lib/structure');
const {contrast}=require('../../lib/contrast');
const stats=require('../../lib/body-statistics.json');
const lines=createInterface({input:process.stdin,crlfDelay:Infinity});
lines.on('line',line=>{
  const r=JSON.parse(line);
  const t=protect(r.text,'plain').text;
  const words=Array.from(t.matchAll(wordPattern));
  if(words.length<30)return;
  const a=local(r.text,'plain');
  for(const k of r.origin==='abstract'||r.origin==='caption'?[0]:[60,120]){
    if(words.length<k)continue;
    const text=compact(k?t.slice(words[0].index,words[k-1].index+words[k-1][0].length):t);
    const s=k?local(text,'plain'):a;
    const out={...r,id:r.id+'-'+k,text,n:s.total,rank:s.meanRank,coverage:s.score,size:k};
    if(k)out.contrast=contrast(text,stats[k]);
    console.log(JSON.stringify(out));
  }
});
