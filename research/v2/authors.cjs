'use strict';
const {createInterface}=require('node:readline');
const {protect,tokenize}=require('../../lib/prose');
const {local}=require('../../lib/detect');
const {wordPattern,compact}=require('../../lib/structure');
const {contrast}=require('../../lib/contrast');
const profile=require('../../lib/body-statistics.json')['120'];
const deny=new Set();
function screen(tokens,store=false){
  for(let k=18;k<=tokens.length;k++){
    const s=tokens.slice(k-18,k).join(' ');
    if(store)deny.add(s);
    else if(deny.has(s))return true;
  }
  return false;
}
function parse(r){
  if(r.skip)return r;
  if(r.set){
    let tokens=tokenize(protect(r.text).text.toLowerCase());
    if(r.set==='dev'){
      const j=Math.floor((tokens.length-120)/2);
      tokens=tokens.slice(j,j+120);
    }
    screen(tokens,true);
    return null;
  }
  const {sentences,center,...info}=r;
  const all=sentences.join(' ');
  const start=sentences.slice(0,center).reduce((a,s)=>a+s.length+1,0);
  const end=start+sentences[center].length;
  const masked=protect(all).text;
  const terms=Array.from(masked.matchAll(wordPattern));
  const first=terms.findIndex(w=>w.index>=start);
  const last=terms.findLastIndex(w=>w.index<end);
  if(first<0||last<first)return {...info,skip:'no-prose'};
  if(terms.length<120)return {...info,skip:'short'};
  const a=Math.max(0,Math.min(terms.length-120,Math.floor((first+last+1-120)/2)));
  const z=terms[a+119];
  const text=compact(masked.slice(terms[a].index,z.index+z[0].length));
  const measure=local(text,'masked');
  if(measure.total!==120)throw Error('Token mismatch');
  return {...info,text,n:120,location:[first,last+1],at:a,overlap:screen(tokenize(masked.toLowerCase())),
    rank:measure.meanRank,contrast:contrast(text,profile)};
}
async function run(){
  for await(const line of createInterface({input:process.stdin,crlfDelay:Infinity})){
    const r=parse(JSON.parse(line));
    if(r)console.log(JSON.stringify(r));
  }
}
run().catch(e=>{console.error(e);process.exitCode=1;});
