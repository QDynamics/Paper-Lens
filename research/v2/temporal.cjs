'use strict';
const {createInterface}=require('node:readline');
const {protect}=require('../../lib/prose');
const {Runs,norm}=require('./ledger-input.cjs');
const {abstractValue,bodyValue}=require('../../lib/signals');
const {contrast}=require('../../lib/contrast');
const {local}=require('../../lib/detect');
const stats=require('../../lib/body-statistics.json');
const known=new Runs(),previous=new Runs();
function runView(x){
  const v={rank:local(x.text,'masked').meanRank,desklib:x.desklib,luca:x.luca};
  if(x.origin==='abstract'||x.section==='abstract'){
    for(const k of ['combined','shift'])v[k]=abstractValue(x.text,v.rank,k).raw;
  }else if(x.origin!=='caption'){
    v.contrast=contrast(x.text,stats[x.size]);
    if(x.size===120)v.edits=bodyValue(x.text,v.contrast).raw;
  }
  return v;
}
async function run(){
  for await(const line of createInterface({input:process.stdin,crlfDelay:Infinity})){
    const r=JSON.parse(line);
    if(r.reference){
      let words=norm(protect(r.text).text);
      if(r.reference==='dev'){
        const start=Math.floor((words.length-120)/2);
        words=words.slice(start,start+120);
      }
      known.screen(words,true);continue;
    }
    const tokens=r.views.map(x=>norm(x.text));
    const fitted=tokens.some(words=>known.screen(words));
    const prior=r.part==='later'&&tokens.some(words=>previous.screen(words));
    if(r.part==='early'&&!fitted)for(const row of tokens)previous.screen(row,true);
    const result=r.views.map(v=>{
      const values=runView(v);
      const {text,desklib,luca,...rest}=v;
      return {...rest,values};
    });
    console.log(JSON.stringify({paper:r.paper,part:r.part,title:r.title,fitted,prior,views:result}));
  }
}
run().catch(e=>{console.error(e);process.exitCode=1;});
