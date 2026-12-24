'use strict';
const {windows}=require('./signals');
const {compact}=require('./structure');
const {validEnvelope}=require('./adapters');
const study=require('./references/paragraphs.json');
const bodyKinds=new Set(['body','methods','results','discussion','introduction','figure']);

// Reuse the window splitter once with a boundary at every paragraph.
// Keep original section ids and parents (including empty proof headings).
function prepareParagraphs(doc){
  if(!study.enabled)return [];
  const candidates=doc.paragraphs.filter(p=>bodyKinds.has(p.kind));
  if(!candidates.length)return [];
  const scoped=[];
  for(const section of doc.sections){
    scoped.push({...section,paragraphs:[]});
    for(const i of section.paragraphs){
      const p=doc.paragraphs[i];
      if(bodyKinds.has(p.kind)&&p.n>=90&&p.n<=360)scoped.push({...section,paragraphs:[i]});
    }
  }
  const groups=new Map();
  for(const w of windows({...doc,sections:scoped})){
    if(!groups.has(w.paragraph))groups.set(w.paragraph,[]);
    groups.get(w.paragraph).push(w);
  }
  return candidates.map(p=>{
    const base={id:p.id,kind:p.kind,section:p.section,start:p.start,end:p.end,words:p.n};
    if(doc.sections[p.section].proof)return {...base,skip:'proof'};
    if(p.n<90||p.n>360)return {...base,skip:'length'};
    const group=groups.get(p.id)||[];
    if(group.some(w=>!w.eligible))return {...base,skip:'language'};
    if(group.some(w=>w.unmatched))return {...base,skip:'proof'};
    if(!group.length||group.some(w=>!['body','short'].includes(w.ref))||group.reduce((n,w)=>n+w.n,0)!==p.n)
      return {...base,skip:'scope'};
    return {...base,text:compact(doc.masked.slice(p.start,p.end)),
      parts:group.map(w=>({start:w.start,end:w.end,words:w.n,text:w.text}))};
  });
}
// Keep base and context indices unchanged. Identical text needs only one
// classification, including when a primary window already contains it.
function attachParagraphs(texts,sources){
  if(!study.enabled||!Array.isArray(sources))throw Error('Paragraph inputs unavailable.');
  const seen=new Map(texts.map((text,i)=>[text,i]));
  const at=t=>{
    if(!seen.has(t)){seen.set(t,texts.length);texts.push(t);}
    return seen.get(t);
  };
  return sources.map(p=>p.skip?{p}:{p,whole:at(p.text),parts:p.parts.map(w=>at(w.text))});
}
function validateParagraphs(plan,extra,options){
  if(!plan.paragraphs)return;
  if(options.rawOnly||extra?.engine!==study.engine||!study.enabled)
    throw Error('Whole paragraphs require Desklib with prose comparisons enabled.');
}
const offsets=r=>({start:r.start,end:r.end});
function paragraphView(plan,extra,options={},position=offsets){
  if(!options.paragraphs)return null;
  validateParagraphs(plan,extra,options);
  const budget=options.budget||'p05';
  if(!plan.paragraphs||!['p05','p01'].includes(budget)||!validEnvelope(extra,plan.texts.length))
    throw Error('Recompute paragraph readings for this input.');
  function compare(raw,key,complete){
    const {cuts,ordered}=study.readings[key];
    const below=complete?ordered.filter(x=>x<raw).length:null;
    return {raw,threshold:cuts[budget],below,percentile:complete?100*below/ordered.length:null,
      above:complete?raw>cuts[budget]:null};
  }
  let evaluated=0,alerts=0,peakAlerts=0,words=0,marked=0,totalWords=0;
  const skipped={};
  const rows=plan.paragraphs.map(({p,whole,parts})=>{
    const item={id:p.id,kind:p.kind,section:p.section,words:p.words,...position(p)};
    totalWords+=p.words;
    if(p.skip){skipped[p.skip]=(skipped[p.skip]||0)+1;return {...item,skip:p.skip};}
    const r=extra.rows[whole];
    const pieces=parts.map((idx,j)=>({...position(p.parts[j]),words:p.parts[j].words,
      raw:extra.rows[idx].margin,clipped:extra.rows[idx].clipped}));
    const complete=!r.clipped&&!pieces.some(x=>x.clipped);
    const strongest=pieces.reduce((best,x,i)=>x.raw>pieces[best].raw?i:best,0);
    const full=compare(r.margin,'full',complete),peak=compare(pieces[strongest].raw,'peak',complete);
    if(complete){
      evaluated++;words+=p.words;
      if(full.above){alerts++;marked+=p.words;}
      if(peak.above)peakAlerts++;
    }else{skipped.clipped=(skipped.clipped||0)+1;item.skip='clipped';}
    return {...item,full,peak,pieces,clipped:r.clipped,strongest,sameInput:parts.length===1&&parts[0]===whole};
  });
  return {engine:study.engine,study:study.study,budget,calibration:study.n,papers:study.papers,reference:study.reference,
    history:study.tests[budget],scope:'90–360 English prose words. Separate cutoffs for whole text and its highest isolated window. A rank compares original passages. No author attribution or contribution to the primary scan.',
    offered:rows.length,skipped,evaluated,alerts,peakAlerts,words,marked,totalWords,rows};
}
module.exports={prepareParagraphs,attachParagraphs,validateParagraphs,paragraphView};
