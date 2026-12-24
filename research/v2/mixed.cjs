'use strict';
const {createInterface}=require('node:readline');
const {structure}=require('../../lib/structure');
const {protect,tokenize}=require('../../lib/prose');
const {score}=require('../../lib/signals');
const {originalWindow}=require('./original-windows.cjs');
const fit=new Set(),development=new Set();
const cache={passages:new Map(),units:new Map()};
function overlap(terms,part){
  let fitted=false,seen=false;
  for(let k=18;k<=terms.length;k++){
    const string=terms.slice(k-18,k).join(' ');
    if(part==='fit')fit.add(string);
    else{
      if(fit.has(string))fitted=true;
      if(part==='dev')development.add(string);
      else if(development.has(string))seen=true;
      if(part==='test'&&fitted&&seen)break;
    }
  }
  return {fitted,seen};
}
function runOne(r){
  if(r.set){
    let words=tokenize(protect(r.text).text.toLowerCase());
    if(r.set==='dev'){
      const j=Math.floor((words.length-120)/2);
      words=words.slice(j,j+120);
    }
    overlap(words,'fit');
    return;
  }
  const {part,paper,text,labels,digest,reused,locations}=r;
  const doc=structure(text);
  const checks=overlap(tokenize(doc.masked.toLowerCase()),part);
  const base={part,paper,reused,...checks};
  const blocks=score(doc,cache);
  let at=0;
  const y=doc.tokens.map(q=>{
    while(at<locations.length&&locations[at][1]<=q.start)at++;
    const range=locations[at];
    if(!range||range[0]>q.start||range[1]<q.end||![0,1,2,3].includes(labels[at]))throw Error('Origin boundary '+paper+' '+q.start);
    return labels[at];
  });
  const tally=list=>list.reduce((v,k)=>{v[k]++;return v;},[0,0,0,0]);
  let compared=0,prior=0;
  const words=tally(y);
  for(const b of blocks){
    if(!originalWindow(b,part+'-'+paper+'-'+b.id))continue;
    if(b.first<prior)throw Error('Overlapping windows');
    const origin=tally(y.slice(b.first,b.first+b.n));
    const id=part+'-'+paper+'-'+b.id;
    console.log(JSON.stringify({...base,id,slot:b.id,first:b.first,n:b.n,origin,ref:b.ref,role:b.role,kind:b.kind,
      section:b.section,raw:b.raw,quick:b.engine,rank:b.rank,text:b.text}));
    prior=b.first+b.n;compared+=b.n;
  }
  console.log(JSON.stringify({article:{...base,words,compared,total:y.length,digest,supplied:labels.length,labels:tally(labels)}}));
}
async function run(){
  let i=0;
  for await(const line of createInterface({input:process.stdin,crlfDelay:Infinity})){
    const row=JSON.parse(line);
    runOne(row);
    if(row.paper!=null&&++i%200===0)console.error('DAGPap24',i);
  }
}
run().catch(e=>{console.error(e);process.exitCode=1;});
