'use strict';

// The unit used for the historical comparison is now a paper (or a group
// of windows within one paper). The first question is how much text was
// compared. Thresholds never apply directly to a word or sentence.
const reference=require('./paper-reference.json');
const roles=['paper','introduction','figure'];
function category(b){
  if(['luca','desklib'].includes(b.engine))return b.engine;
  if((b.ref==='abstract'&&b.engine==='rank')||(b.ref!=='abstract'&&b.engine==='contrast'))return 'quick';
  return null;
}
function summarizeGroup(blocks,role,options={}){
  const {budget='p05',domain='physics'}=options;
  const rows=blocks.filter(b=>b.check&&!b.clipped&&
    (role==='paper'||(role==='introduction'?b.kind==='introduction':b.role?.startsWith('figure'))));
  const words=rows.reduce((n,b)=>n+b.n,0);
  const minBlocks=role==='paper'?5:2,minWords=role==='paper'?600:150;
  const base={role,words,blocks:rows.length,minWords,minBlocks,above:null};
  if(!words)return {...base,state:'no-windows'};
  const alerts=rows.filter(b=>b.check.above);
  const aboveWords=alerts.reduce((n,b)=>n+b.n,0);
  const fraction=aboveWords/words;
  const mean=rows.reduce((n,b)=>n+b.n*b.check.centile,0)/words;
  const k=Math.ceil(words/4);
  let left=k,upper=0;
  for(const b of rows.slice().sort((a,b)=>b.check.centile-a.check.centile)){
    const take=Math.min(b.n,left);
    upper+=b.check.centile*take;
    left-=take;
    if(!left)break;
  }
  const key=category(rows[0]);
  const method=key&&rows.every(x=>category(x)===key&&x.check.budget===budget)?key:null;
  const measured={...base,method,hits:alerts.length,aboveWords,fraction,mean,upper:upper/k,focus:(alerts[0]||rows[0]).id};
  if(rows.length<minBlocks||words<minWords)return {...measured,state:'too-short'};
  const ref=method&&reference[role]?.[method+'-'+domain]?.[budget];
  if(!ref||!method)return {...measured,state:'different-method'};
  const result={...measured,calibration:ref.calibration,historical:ref.historical};
  if(ref.calibration<100||!Number.isFinite(ref.threshold))return {...result,state:'limited-reference'};
  return {...result,state:'experimental',threshold:ref.threshold,above:fraction>ref.threshold};
}
function grouped(blocks,options={}){
  return roles.map(role=>summarizeGroup(blocks,role,options));
}
module.exports={grouped,summarizeGroup};
