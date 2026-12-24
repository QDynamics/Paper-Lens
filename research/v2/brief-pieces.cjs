'use strict';
const {createInterface}=require('node:readline');
const {structure}=require('../../lib/structure');
const {windows,abstractValue}=require('../../lib/signals');
const {local}=require('../../lib/detect');

function inspect(t){
  const d=structure(t,'auto','abstract'),b=windows(d),z=b[0],n=d.tokens.length;
  if(n<30||n>=80)return {n,reason:'length'};
  if(b.length!==1||!z.eligible||z.kind!=='abstract'||z.unmatched||z.n!==n||z.ref!==null)
    return {n,reason:'parse'};
  return {n,text:z.text,reason:'ok'};
}
function variants(x){
  const d=structure(x.original,'auto','abstract');
  const k=Math.floor(d.sentences.length/2);
  const head=k?x.original.slice(0,d.sentences[k-1].end).trimEnd():'';
  const a={};
  for(const [key,t] of Object.entries(x)){
    if(!t.trim()){a[key]={reason:'empty'};continue;}
    if(key==='complete'&&!head){a[key]={reason:'start'};continue;}
    const s=inspect(key==='complete'?head+' '+t:t);
    if(key!=='original'&&s.text)s.same=s.text===a.original.text;
    a[key]=s;
  }
  return a;
}
function statistics(t){
  const rank=local(t,'masked').meanRank;
  const shift=abstractValue(t,rank,'shift').raw,combined=abstractValue(t,rank,'combined').raw;
  if(![rank,shift,combined].every(Number.isFinite))throw Error('Not scorable');
  return {rank,shift,combined};
}
async function run(){
  for await(const line of createInterface({input:process.stdin,crlfDelay:Infinity})){
    const o=JSON.parse(line);
    const mode=process.argv[2];
    console.log(JSON.stringify(mode==='stats'?statistics(o.text):mode==='sets'?variants(o):inspect(o)));
  }
}
if(require.main===module)run().catch(e=>{console.error(e);process.exitCode=1;});
module.exports={inspect,variants,statistics};
