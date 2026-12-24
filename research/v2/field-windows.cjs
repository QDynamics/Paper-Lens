'use strict';
const {structure,wordPattern}=require('../../lib/structure');
const {windows}=require('../../lib/signals');
const {createInterface}=require('node:readline');
const {createHash}=require('node:crypto');

function parse(text){
  const doc=structure(text,'auto','abstract');
  return [doc,windows(doc)];
}
function evaluate(text,prefix){
  const [doc,blocks]=parse(text),s=blocks[0];
  const result={n:doc.tokens.length,latex:doc.tex};
  if(blocks.length!==1||s.kind!=='abstract')return {...result,skip:'sections'};
  if(!s.eligible)return {...result,skip:'language'};
  if(s.ref!=='abstract')return {...result,skip:'length'};
  if(s.unmatched||s.n!==result.n)return {...result,skip:'scope'};
  const count=prefix==null?0:doc.tokens.filter(t=>t.start>=prefix).length;
  return {...result,rawTextHash:sha(text),text:s.text,hash:sha(s.text),tail:count};
}
const sha=s=>createHash('sha256').update(s).digest('hex');
function make(raw,calibration){
  const original=raw.original;
  const out={original:evaluate(original,null)};
  if(calibration)return out;
  const [doc]=parse(original);
  const half=Math.floor(doc.sentences.length/2);
  const start=half>0?original.slice(0,doc.sentences[half-1].end).trimEnd():'';
  const beginning=Array.from(start.toLowerCase().matchAll(wordPattern),m=>m[0]).slice(0,12);
  for(const [k,t] of Object.entries(raw)){
    if(k==='original')continue;
    if(!t.trim()){out[k]={skip:'blank'};continue;}
    const complete=k.startsWith('complete');
    if(complete&&!start){out[k]={skip:'no sentence split'};continue;}
    const text=complete?start+' '+t:t;
    const z=evaluate(text,complete?start.length+1:null);
    if(complete){
      z.headSentences=half;
      const words=Array.from(t.toLowerCase().matchAll(wordPattern),m=>m[0]);
      z.repeatedStart=beginning.length===12&&beginning.every((v,i)=>v===words[i]);
    }
    z.identical=!!z.hash&&z.hash===out.original.hash;
    out[k]=z;
  }
  return out;
}

async function main(){
  let i=0;
  for await(const line of createInterface({input:process.stdin,crlfDelay:Infinity})){
    const z=JSON.parse(line);
    console.log(JSON.stringify({paper:z.paper,panels:make(z.raw,z.calibration)}));
    if(++i%1000===0)console.error(i,'parsed papers');
  }
}
if(require.main===module)main().catch(e=>{console.error(e);process.exitCode=1;});
module.exports={make,evaluate};
