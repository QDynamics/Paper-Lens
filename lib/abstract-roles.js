'use strict';
const {names,extract,profile,cues,decode}=require('./discourse');
const reference=require('./role-reference');
let ref;
const thresholds={min:3,max:16,chars:2000};
const {training,test,physics,margin,study}=reference;
const studyInfo={study,training,test,physics,margin:margin/10000,
  limits:'Sentence function from a computer science reference. One physics review by the developer. Not a test of authorship, readability or factual support.'};
function sequence(doc,sec){
  const sentences=sec.paragraphs.flatMap(i=>doc.paragraphs[i].sentences.map(n=>doc.sentences[n]))
    .filter(s=>s.kind==='abstract');
  const n=sentences.length;
  const base={section:sec.id,total:n};
  if(n<thresholds.min||n>thresholds.max||sentences.some(s=>s.end-s.start>thresholds.chars))
    return {...base,skip:'Requires 3–16 sentences and at most 2,000 characters per sentence. Check the detected boundaries.',items:[]};
  ref??=profile(reference.counts);
  const raw=sentences.map((s,i)=>extract(doc.masked.slice(s.start,s.end),s.start,s.roles,i,n));
  const inputs=raw.map(row=>cues(row,ref));
  const readings=decode(inputs,reference.rule,ref);
  const items=readings.map((v,i)=>{
    const s=sentences[i];
    const gap=Math.round(v.margin*10000);
    return {sentence:s.id,start:s.start,end:s.end,role:gap>=margin?names[v.choice]:null,
      leading:names[v.choice],alternative:names[v.other],margin:gap/10000,
      tags:raw[i].manual,clue:v.clue,positionOnly:names[inputs[i].position],
      contributions:Object.fromEntries(Object.entries(v.basis).map(([k,n])=>[k,+n.toFixed(5)]))};
  });
  return {...base,offered:items.filter(t=>t.role).length,items};
}
function abstractRoles(doc){
  return doc.sections.filter(s=>s.kind==='abstract').map(s=>sequence(doc,s));
}
function roleReport(groups,position){
  if(!groups?.length)return undefined;
  return {...studyInfo,scoring:'Relative scores, not probabilities. Margin compares best sequences through two possible roles. Null role means the margin is too small.',
    sections:groups.map(r=>({...r,items:r.items.map(t=>({...t,...position(t),clue:position(t.clue)||null}))}))};
}
module.exports={abstractRoles,roleReport,studyInfo,thresholds};
