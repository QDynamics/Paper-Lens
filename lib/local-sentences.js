'use strict';
// Optional sensitivity experiment with the selected score-only component.
// Preserve the ordinary request as a prefix. The local runner evaluates
// this prefix on its own, so extra examples cannot change its padding.
const {layout}=require('./abstract-scan');
const {context}=require('./context');
const {compact,wordPattern}=require('./structure');
const {joinDecorations}=require('./typesetting');
const {validEnvelope}=require('./adapters');

const tooLarge='Too many inputs for this local check. Select a smaller section or turn off sentence comparisons.';
const part=(b,v,source,start)=>b.joined?joinDecorations(v,source,start)||v:v;
function prepareLocal(result,source,options={}){
  const {blocks,doc,paragraphSources}=result;
  const paragraphs=!!options.paragraphs;
  const {texts}=layout(blocks,options.neighborhood,paragraphs?paragraphSources:null);
  const original=texts.length;
  const tables=options.sentenceEffects?[]:null;
  const request={texts,original,paragraphs,tables};
  if(!(tables||options.flow)||!original||original>1200)return request;
  const slots=new Map(texts.map((s,i)=>[s,i]));
  if(options.flow){
    request.flow=(result.flow?.rows||[]).map(r=>{
      if(!r.text)return null;
      if(!slots.has(r.text)){
        slots.set(r.text,texts.length);
        texts.push(r.text);
      }
      return slots.get(r.text);
    });
    if(texts.length>1200)return {...request,overflow:true};
  }
  if(tables)for(const b of blocks){
    if(!b.eligible)continue;
    const rows=[];
    const intact=typeof source==='string'&&
      (b.joined?joinDecorations(b.view,source,b.start):compact(b.view))===b.text;
    for(const line of context(b,doc)){
      const n=line.words.length;
      const info={start:line.start,end:line.end,sentence:line.sentence,words:n};
      rows.push(info);
      const reason=line.clipped?'part':n<6?'short':b.n-n<30?'remaining':!intact?'unavailable':null;
      if(reason){info.reason=reason;continue;}
      const first=b.view.slice(0,line.start-b.start),last=b.view.slice(line.end-b.start);
      // Rejoin TeX on each side independently. Never copy a masked source
      // range, and never join across the omitted sentence.
      const t=compact(part(b,first,source,b.start)+' '+part(b,last,source,line.end));
      if(t.length>12000||(t.match(wordPattern)||[]).length!==b.n-n){
        info.reason='unavailable';continue;
      }
      if(!slots.has(t)){
        slots.set(t,texts.length);
        texts.push(t);
        if(texts.length>1200)return {...request,overflow:true};
      }
      info.slot=slots.get(t);
    }
    tables.push({id:b.id,n:b.n,rows});
  }
  if(original!==texts.length)request.primary=original;
  return request;
}
function localPayload(request){
  const {texts,primary}=request;
  if(!texts.length)throw Error('No eligible classifier windows. Use the quick scan for scientific checks only.');
  const body={schema:primary?'paper-lens-input/2-omissions':'paper-lens-input/2',texts,primary};
  if(texts.length>1200||texts.some(s=>!s||s.length>12000)||
    new TextEncoder().encode(texts.join('')).length>4000000||
    new TextEncoder().encode(JSON.stringify(body)).length>4900000)throw Error(tooLarge);
  return body;
}
// Fingerprint is checked at the boundary (browser file reader or LocalProcess).
// Never import source ranges, explanations or table metadata from a score file.
function readLocal(plan,input,engine){
  if(plan.overflow||plan.texts.length>1200||!validEnvelope(input,plan.texts.length)||
    input.engine!==engine||input.primary!==plan.primary)
    throw Error('Detector output does not match this scan. Check the classifier and window settings and score again.');
  const {schema,revision,device,precision,fingerprint,seconds,setup}=input;
  const rows=input.rows.map(r=>({raw:r.raw.slice(),margin:r.margin,clipped:r.clipped}));
  const summary={schema,engine,revision,device,precision,fingerprint,seconds,setup,
    paragraphs:plan.paragraphs,rows:rows.slice(0,plan.original)};
  if(plan.flow)summary.flow=plan.flow.map(slot=>{
    if(slot==null)return null;
    const item=rows[slot];
    return {engine,clipped:item.clipped,raw:item.clipped?null:item.margin};
  });
  if(!plan.tables)return summary;
  summary.comparisons=Object.create(null);
  summary.comparedInputs={primary:plan.original,additional:rows.length-plan.original};
  for(const [i,table] of plan.tables.entries()){
    const original=rows[i];
    let evaluated=0;
    const items=table.rows.map(({slot,...line})=>{
      if(line.reason)return line;
      const item=rows[slot];
      if(original.clipped||item.clipped)return {...line,reason:original.clipped?'base-clipped':'clipped'};
      const change=item.margin-original.margin;
      if(!Number.isFinite(change))return {...line,reason:'unavailable'};
      evaluated++;
      return {...line,remaining:table.n-line.words,after:item.margin,rawChannels:item.raw,change};
    });
    summary.comparisons[table.id]={method:'local-omit-one-in-place',engine,baseline:original.margin,
      direction:'remaining minus full window',evaluated,rows:items,
      scope:'One local detector. Changes include length, wording, context and numerical precision. No sentence cutoff or authorship verdict.'};
  }
  return summary;
}
function measured(extra,b,position){
  const data=extra?.comparisons?.[b.id];
  if(!data||data.engine!==b.engine||data.baseline!==b.raw)return;
  if(!position)return data;
  return {...data,rows:data.rows.map(x=>({...x,...position(x)}))};
}
module.exports={prepareLocal,localPayload,readLocal,measured};
