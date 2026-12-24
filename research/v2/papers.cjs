'use strict';
// Read public article renderings in order. Retain only the reference
// vocabulary for cross-group screening. Keep manuscript scores independent.
const {createInterface}=require('node:readline');
const {tokenize,protect}=require('../../lib/prose');
const {structure}=require('../../lib/structure');
const {score}=require('../../lib/signals');
const {originalWindow}=require('./original-windows.cjs');
const {createHash}=require('node:crypto');
const cache={units:new Map(),passages:new Map()};
const dev=new Set(),calibration=new Set();
const hash=x=>createHash('sha256').update(x).digest('hex');

function screen(xs,add){
  let fit=false,group=false;
  for(let k=18;k<=xs.length;k++){
    const key=xs.slice(k-18,k).join(' ');
    if(add==='fit')dev.add(key);
    else{
      if(dev.has(key))fit=true;
      if(add==='cal')calibration.add(key);
      else if(calibration.has(key))group=true;
    }
  }
  return {fit,group};
}
async function run(){
  let counter=0;
  for await(const line of createInterface({input:process.stdin,crlfDelay:Infinity})){
    const r=JSON.parse(line);
    if(r.fit){
      let words=tokenize(protect(r.text).text.toLowerCase());
      if(r.fit==='dev'){
        const k=Math.floor((words.length-120)/2);
        words=words.slice(k,k+120);
      }
      screen(words,'fit');
      continue;
    }
    const doc=structure(r.text,'auto');
    const terms=tokenize(doc.masked.toLowerCase());
    const overlap=screen(terms,r.part==='physics1'?'cal':'test');
    const blocks=score(doc,cache);
    const eligible=blocks.filter(b=>originalWindow(b,r.paper+'-'+r.origin+'-'+b.id));
    const checksum=hash(r.text);
    delete r.text;
    const summary={...r,checksum,overlap,n:doc.tokens.length,sections:doc.sections.length,
      all:blocks.length,checked:eligible.length,compared:eligible.reduce((n,b)=>n+b.n,0)};
    console.log(JSON.stringify({summary}));
    for(const b of eligible){
      const id=r.paper+'-'+r.origin+'-'+b.id;
      const out={id,paper:r.paper,origin:r.origin,part:r.part,kind:b.kind,role:b.role,ref:b.ref,section:b.section,n:b.n,
        rank:b.rank,raw:b.raw,quick:b.engine,text:b.text};
      console.log(JSON.stringify(out));
    }
    if(++counter%500===0)console.error('Manuscripts',counter);
  }
  console.error('Reference runs',dev.size,calibration.size,'manuscripts',counter);
}
run().catch(e=>{console.error(e);process.exitCode=1;});
