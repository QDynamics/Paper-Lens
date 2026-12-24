'use strict';
const {createInterface}=require('node:readline');
const {createHash}=require('node:crypto');
const {structure,compact}=require('../../lib/structure');
const sha=t=>createHash('sha256').update(t).digest('hex');
const tasks=['polish','reorder','hybrid'];

function allowed(s,op){
  const n=s.endWord-s.first;
  if(s.endWord>110)return false;
  return op==='reorder'?n>=26&&n<=65:n>=14&&n<=42;
}
function target(text,role,op){
  const d=structure(text,'plain',role==='figure'?'results':role);
  if(d.tokens.length<130||role==='abstract'&&d.tokens.length>245)return null;
  const head=compact(d.masked.slice(d.tokens[0].start,d.tokens[119].end));
  if(role==='figure'&&!/\b(?:Fig(?:ure)?)\.?[\s~]*[0-9]+/i.test(head))return null;
  const required=op==='reorder'?2:1;
  const best=[];
  for(const [i,a] of d.sentences.entries()){
    const b=d.sentences[i+required-1];
    if(!b||b.paragraph!==a.paragraph||a.n<1||b.n<1)continue;
    const c={first:a.first,endWord:b.first+b.n,start:a.start,end:b.end,
      sentence:i,count:required,n:d.tokens.length,op};
    if(!allowed(c,op))continue;
    if(!/[.!?]["')\]”’]*\s*$/u.test(text.slice(a.start,b.end)))continue;
    best.push(c);
  }
  const location=c=>Math.abs((c.first+c.endWord)/2-60);
  best.sort((x,y)=>location(x)-location(y)||x.start-y.start);
  if(!best.length)return null;
  const c=best[0];
  return {...c,whole:sha(text),fragment:sha(text.slice(c.start,c.end))};
}
function find(source,step){
  const tasksAt=[0,1,2].map(j=>tasks[(step+j)%tasks.length]);
  const abstract=target(source.abstract,'abstract',tasksAt[0]);
  if(!abstract)return {skip:'abstract'};
  const introduction=target(source.introduction,'introduction',tasksAt[1]);
  if(!introduction)return {skip:'introduction'};
  for(const [f,text] of source.figures.entries()){
    const figure=target(text,'figure',tasksAt[2]);
    if(figure)return {abstract,introduction,figure,f};
  }
  return {skip:'figure'};
}
async function run(){
  for await(const line of createInterface({input:process.stdin,crlfDelay:Infinity})){
    const a=JSON.parse(line);
    console.log(JSON.stringify({paper:a.paper,order:tasks.map((_,i)=>find(a,i))}));
  }
}
if(require.main===module)run().catch(e=>{console.error(e);process.exitCode=1;});
module.exports={target};
