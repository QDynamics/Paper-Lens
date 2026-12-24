'use strict';
const {createInterface}=require('node:readline');
const {structure}=require('../../lib/structure');
const {compareDrafts}=require('../../lib/revision');
let paper,base;
const entries=createInterface({input:process.stdin,crlfDelay:Infinity});
entries.on('line',line=>{
  const r=JSON.parse(line),d=structure(r.text);
  if(r.paper!==paper){
    if(r.part!=='v0')throw Error('Version zero missing');
    base=d;paper=r.paper;
  }
  const comparison=compareDrafts(base,d);
  const changed=new Set(comparison.events.filter(x=>x.type==='added'||x.type==='revised').map(x=>x.sentence));
  const u16=[0];
  for(const char of r.text)u16.push(u16.at(-1)+char.length);
  const truth=r.gold.map(([a,b])=>[u16[a],u16[b]]);
  let tp=0,fp=0,gold=0;
  for(const token of d.tokens){
    const y=truth.some(([a,b])=>a<token.end&&b>token.start);
    if(y)gold++;
    if(changed.has(token.sentence)){if(y)tp++;else fp++;}
  }
  console.log(JSON.stringify({paper,version:r.part,op:r.origin,tp,fp,gold,n:d.tokens.length,
    delta:comparison.counts,matched:comparison.unchanged,source:comparison.original}));
});
