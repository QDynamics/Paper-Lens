'use strict';
const {protect,tokenize}=require('../../lib/prose');
const {measurements}=require('../../lib/contrast');
const {local}=require('../../lib/detect');
const {createInterface}=require('node:readline');
const {createHash}=require('node:crypto');
const words=/[\p{L}\p{N}]+(?:['’][\p{L}\p{N}]+)*/gu;
const trim=s=>s.replace(/\s+/g,' ').trim();
function center(prose,len){
  const w=Array.from(prose.matchAll(words));
  if(w.length<len)return '';
  const a=Math.floor((w.length-len)/2), b=w[a+len-1];
  return trim(prose.slice(w[a].index,b.index+b[0].length));
}
function unit(t){
  const r=local(t,'plain');
  return {n:r.total,rank:r.meanRank,coverage:r.score,text:trim(r.masked)};
}
function ranges(text,spans){
  const u16=[0];
  for(const ch of text)u16.push(u16.at(-1)+ch.length);
  return spans.map(([a,b])=>[u16[a],u16[b]]);
}
async function run(){
  const deny=new Set();
  let excluded=0;
  for await(const line of createInterface({input:process.stdin,crlfDelay:Infinity})){
    const row=JSON.parse(line), clean=protect(row.text).text;
    if(row.set==='deny'||row.set==='dev'){
      const t=row.set==='deny'?clean:center(clean,120);
      if(!t)continue;
      const code=tokenize(t.toLowerCase());
      const grams=[];
      for(let j=18;j<=code.length;j++)grams.push(code.slice(j-18,j).join(' '));
      if(row.set==='dev' && grams.some(k=>deny.has(k))){excluded++;continue;}
      for(const k of grams)deny.add(k);
      if(row.set==='deny')continue;
      row.features={};
      for(const n of [60,120])row.features[n]=measurements(center(t,n));
      delete row.text;
    }else if(row.set==='mix'){
      const gold=ranges(row.text,row.gold);
      const quick=local(row.text);
      const intervals=Array.from(quick.masked.matchAll(words),m=>[m.index,m.index+m[0].length]);
      // Use JS UTF-16 offsets for predictions. The released gold spans are
      // code-point ranges in the original (unmasked) text.
      const weight=([a,b])=>Number(gold.some(([lo,hi])=>lo<b&&hi>a));
      const labels=intervals.map(weight);
      const base={...row,...unit(row.text),gold:undefined,sents:undefined,y:labels.reduce((s,x)=>s+x,0),tokens:labels.length};
      console.log(JSON.stringify(base));
      if(row.part!=='v0' && row.part!=='v8' && row.part!=='v1' && row.part!=='v4')continue;
      for(const [i,chunk] of quick.chunks.entries()){
        const ids=intervals.filter(([a,b])=>a>=chunk.start&&b<=chunk.end);
        const t=quick.masked.slice(chunk.start,chunk.end);
        const sub={...base,set:'span',id:row.id+'-'+i,...unit(t),rank:chunk.index,coverage:chunk.level==='clear'?0:100,
          y:ids.reduce((s,x)=>s+weight(x),0),tokens:ids.length};
        console.log(JSON.stringify(sub));
      }
      continue;
    }else if(row.set==='short'){
      Object.assign(row,unit(center(row.text,60)));
    }else{
      const r=local(row.text);
      Object.assign(row,{n:r.total,rank:r.meanRank,coverage:r.score,text:trim(r.masked)});
    }
    if(row.text===''||row.n===0){console.error('short',row.id);continue;}
    console.log(JSON.stringify(row));
  }
  if(excluded)console.error('excluded during contrast development',excluded);
}
run().catch(e=>{console.error(e.message);process.exitCode=1});
