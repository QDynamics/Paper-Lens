'use strict';
const {protect,tokenize}=require('../../lib/prose');
const {vocabulary}=require('../../lib/phrasing');
const {createInterface}=require('node:readline');
const {createHash}=require('node:crypto');
const held=new Map(),groups=[],skipped=new Set(),seen=new Map();
const sha=s=>createHash('sha256').update(s).digest('hex').slice(0,20);
function overlap(t,paper=null){
  const words=tokenize(t.toLowerCase());
  for(let i=18;i<=words.length;i++){
    const k=words.slice(i-18,i).join(' ');
    const prior=held.get(k);
    if(paper){
      if(prior&&prior!==paper){skipped.add(prior);skipped.add(paper);}
      held.set(k,paper);
    }else if(prior)skipped.add(prior);
  }
  return false;
}
async function main(){
 const lines=createInterface({input:process.stdin,crlfDelay:Infinity});
 for await (const s of lines){
   const r=JSON.parse(s);
   if(r.hold!=null){overlap(r.hold);continue;}
   const values=r.values.map(t=>protect(t,'auto').text);
   const d=sha(values[0].toLowerCase().replace(/\s+/g,' ').trim());
   if(seen.has(d)&&seen.get(d)!==r.paper){skipped.add(seen.get(d));skipped.add(r.paper);}
   seen.set(d,r.paper);
   for(const t of values)overlap(t,r.paper);
   groups.push({...r,values});
 }
 const stores={};
 for(const {paper,stream,values} of groups){
   if(skipped.has(paper))continue;
   const rec=stores[stream]||={n:0,terms:new Map(),papers:[]};
   rec.papers.push(paper);rec.n++;
   const [before,...after]=values.map(t=>vocabulary(t).keep);
   for(const post of after){
     for(const [change,a,b] of [[0,post,before],[1,before,post]]){
       for(const name of a.keys()){
         if(b.has(name))continue;
         if(!rec.terms.has(name))rec.terms.set(name,[0,0]);
         rec.terms.get(name)[change]+=.5;
       }
     }
   }
 }
 const streams=Object.values(stores);
 if(streams.length!==2||streams.some(x=>x.n<200))throw Error('Missing independent pairs');
 const weights={},details={};
 for(const name of Array.from(streams[0].terms.keys()).sort()){
   const counts=streams.map(v=>v.terms.get(name));
   if(counts.some((x,i)=>!x||x[0]+x[1]<Math.max(8,.01*streams[i].n)))continue;
   const vals=counts.map(([a,d])=>Math.log((a+6)/(d+6)));
   if(vals[0]*vals[1]<=0)continue;
   const value=Math.min(1.8,Math.max(-1.8,.5*(vals[0]+vals[1])));
   weights[name]=value;
   details[name]=counts;
 }
 const training=Object.fromEntries(Object.entries(stores).map(([k,v])=>[k,{n:v.n,papers:v.papers.sort()}]));
 console.log(JSON.stringify({weights,details,training,submitted:groups.length,excluded:[...skipped].sort(),trainingPhrases:held.size}));
}
main().catch(e=>{console.error(e.message);process.exitCode=1;});
