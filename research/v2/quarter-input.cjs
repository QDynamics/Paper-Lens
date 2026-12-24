'use strict';
const {Runs,norm}=require('./ledger-input.cjs');
const {createInterface}=require('node:readline');
const {protect}=require('../../lib/prose');
const {structure}=require('../../lib/structure');
const {windows}=require('../../lib/signals');
const {plan}=require('./quarter-plan.cjs');
const {createHash}=require('node:crypto');
const sha=s=>createHash('sha256').update(s).digest('hex');
const reference=new Runs(),calibration=new Runs();
const tally=y=>y.reduce((v,k)=>{v[k]++;return v;},[0,0,0,0]);
let n=0;
function paper(r){
  const {part,paper,digest,text,labels,locations}=r;
  const d=structure(text),words=norm(d.masked);
  const fitted=reference.screen(words);
  const seen=part!=='cal'&&calibration.screen(words);
  if(!fitted&&part==='cal')calibration.screen(words,true);
  let i=0;
  const aligned=d.tokens.map(t=>{
    if(!labels)return 0;
    while(i<locations.length&&locations[i][1]<=t.start)i++;
    if(!locations[i]||locations[i][0]>t.start||locations[i][1]<t.end||![0,1,2,3].includes(labels[i]))throw Error('Origin '+paper);
    return labels[i];
  });
  const blocks=windows(d);
  const a=plan(blocks);
  const base={part,paper,fitted,seen,digest,labels:tally(labels||aligned),prose:tally(aligned),
    body:blocks.filter(b=>b.ref==='body').reduce((s,b)=>s+b.n,0),windows:a.windows,
    rows:[],inputs:[],aligned:true};
  if(!d.tokens.length||a.windows<5)return base;
  for(const {text,slot,offset} of a.inputs){
    const id=part+'-'+paper+'-'+slot+'-'+offset;
    base.inputs.push([slot,offset,sha(text)]);
    console.log(JSON.stringify({id,text}));
  }
  for(const [i,t] of a.targets.entries()){
    const b=blocks[t.slot],first=b.first+t.quarter*30;
    if(t.start!==d.tokens[first].start||t.end!==d.tokens[first+29].end)throw Error('Target offset '+paper);
    if(i%4!==t.quarter||t.contexts.length>4||t.contexts.length<1)throw Error('Target sequence '+paper);
    const origin=tally(aligned.slice(first,first+30));
    base.rows.push([t.slot,t.quarter,t.source,t.neighbors,t.contexts,origin,b.role]);
  }
  return base;
}
async function run(){
  for await(const line of createInterface({input:process.stdin,crlfDelay:Infinity})){
    const r=JSON.parse(line);
    if(r.reference){
      let words=norm(protect(r.text).text);
      if(r.reference==='dev'){
        const j=Math.floor((words.length-120)/2);
        words=words.slice(j,j+120);
      }
      reference.screen(words,true);
      continue;
    }
    const article=paper(r);
    console.log(JSON.stringify({article}));
    if(++n%200===0)console.error(article.part,n,'articles');
  }
}
run().catch(e=>{console.error(e);process.exitCode=1;});
