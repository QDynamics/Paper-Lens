'use strict';

const {inspectPair}=require('./pair-reading');
const policy=require('./pair-policy');

const span=r=>({start:r.start,end:r.end});
function makeSide(s,focus,cues,source){
  if(!s||!focus||focus.start<s.start||focus.end>s.end||focus.start>=focus.end)return null;
  // Suppress TeX comments and other intentionally hidden regions in the
  // comparison. Store only coordinates. The user can open the original.
  const omitted=[];
  let from=-1;
  for(let i=s.start;i<s.end;i++){
    if(s.text[i-s.start]!==source[i]){if(from<0)from=i;}
    else if(from>=0){omitted.push({start:from,end:i});from=-1;}
  }
  if(from>=0)omitted.push({start:from,end:s.end});
  for(let i=omitted.length-1;i>0;i--){
    if(!source.slice(omitted[i-1].end,omitted[i].start).trim()){
      omitted[i-1].end=omitted[i].end;
      omitted.splice(i,1);
    }
  }
  if(omitted.some(o=>o.start<focus.end&&o.end>focus.start))return null;
  return {...span(s),sentence:s.id,focus:span(focus),omitted,
    cues:cues.filter(c=>!omitted.some(o=>o.start<c.end&&o.end>c.start))};
}
function comparisons(doc,findings,source){
  if(!findings.some(f=>f.rule==='abstract-value'))return [];
  const index=new Map(doc.sentences.map(s=>[s.start,s]));
  const result=[];
  for(const f of findings){
    if(f.rule!=='abstract-value')continue;
    const a=doc.sentences[f.sentence],q=f.anchor;
    const e=f.evidence.find(v=>v.label==='Body statement');
    const b=e&&index.get(e.start),r=f.evidence.find(v=>v.label==='Body quantity');
    if(!b||b.end!==e.end||!a||!r)continue;
    const c=policy.enabled?inspectPair(a,q,b,r):null;
    const abstract=makeSide(a,q,c?.abstract||[],source);
    const body=makeSide(b,r,c?.body||[],source);
    if(abstract&&body)result.push({finding:f.id,abstract,body});
  }
  return result;
}
// The exported report refers to revision-specific positions, including
// per-file positions for multi-file documents. It contains no extra quotes.
function inspectionReport(rows,position){
  const side=s=>({...position(s),sentence:s.sentence,focus:position(s.focus),
    cues:s.cues.map(v=>({...position(v),kind:v.kind,shared:v.shared})),omitted:s.omitted.map(position)});
  return {scope:'Inspect the sample, condition, statistic and units before drawing a conclusion.',
    study:policy,items:(rows||[]).map(r=>({finding:r.finding,abstract:side(r.abstract),body:side(r.body)}))};
}
module.exports={comparisons,inspectionReport};
