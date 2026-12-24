'use strict';
// Opt-in comparison for complete physics abstracts. No contribution to the
// review count, window alerts, whole-document coverage or source attribution.
const {structure}=require('./structure');
const {windows}=require('./signals');
const {vocabulary}=require('./phrasing');
const {changes}=require('./version-words');
const reference=require('./version-reference');
const offsets=({start,end})=>({start,end});

function anchor(doc,blocks){
  const sections=doc.sections.filter(s=>s.kind==='abstract'&&s.n);
  if(sections.length>1)return {skip:'multiple'};
  if(sections.length===1&&(sections[0].n<80||sections[0].n>360))return {skip:'length'};
  const spans=blocks.filter(b=>b.kind==='abstract');
  if(!spans.length)return {skip:'missing'};
  if(spans.length!==1)return {skip:'multiple'};
  const [b]=spans;
  if(!b.eligible)return {skip:'language'};
  if(b.ref!=='abstract'||b.n<80||b.n>360)return {skip:'length'};
  if(b.unmatched||doc.sections[b.section].n!==b.n||doc.sections[b.section].paragraphs.some(i=>doc.paragraphs[i].kind!=='abstract'))
    return {skip:'scope'};
  return b;
}
// Never extend a jump across skipped LaTeX or markup. Keep one range per
// word, even for bigrams. A second occurrence of a term carries no extra weight.
function occurrences(b){
  const view=vocabulary(b.view);
  const found=new Map();
  for(const [term,r] of view.keep){
    if(!Object.hasOwn(reference.weights,term))continue;
    const pieces=[];
    for(const m of b.view.slice(r.start,r.end).matchAll(/[a-z]+/gi)){
      const start=b.start+r.start+m.index;
      pieces.push({start,end:start+m[0].length});
    }
    found.set(term,pieces);
  }
  return found;
}
function compareBlocks(earlier,current){
  const scores=changes(earlier.view,current.view,reference.weights);
  if(!scores)return {skip:'length'};
  if(scores.amount===0)return {skip:'unchanged'};
  const a=occurrences(earlier),b=occurrences(current);
  const terms=[];
  for(const term of new Set([...a.keys(),...b.keys()])){
    const weight=reference.weights[term];
    const prior=a.get(term)||[],now=b.get(term)||[];
    const status=prior.length?(now.length?'retained':'removed'):'added';
    const before=prior.length?-.5*weight/Math.sqrt(earlier.n):0;
    const after=now.length?weight/Math.sqrt(current.n):0;
    terms.push({term,prior,current:now,status,weight,before,after,effect:before+after});
  }
  terms.sort((x,y)=>Math.abs(y.effect)-Math.abs(x.effect)||Number(x.status==='retained')-Number(y.status==='retained'));
  const {removed,added,retained,amount,prior,final,half}=scores;
  return {prior:{...offsets(earlier),words:earlier.n,raw:prior},current:{...offsets(current),words:current.n},
    removed,added,retained,amount,final,half,terms};
}
function prepareVersions(earlier,doc,blocks,format,options={}){
  if(!options.versionCheck||options.rawOnly||options.domain==='general')return null;
  if(!earlier)return {skip:'prior'};
  const current=anchor(doc,blocks);
  if(current.skip)return {skip:current.skip,side:'current'};
  // Bare abstracts need the same explicit profile on both sides. Leave
  // general revision matching unchanged for compatibility.
  const old=options.profile==='abstract'?structure(options.prior,format,'abstract'):earlier;
  const first=anchor(old,windows(old));
  if(first.skip)return {skip:first.skip,side:'prior'};
  return compareBlocks(first,current);
}
function versionView(pair,options={},position=offsets,previous=offsets){
  if(!options.versionCheck||options.rawOnly||options.domain==='general'||!pair)return null;
  const budget=options.budget||'p05';
  if(!Object.hasOwn(reference.history,budget))throw Error('Unknown physics revision budget.');
  const history=reference.history[budget];
  const about={method:'physics-abstract-revisions-v1',study:reference.study,budget,
    scope:'Two versions of one physics abstract. Historical GPABench2 polishing compared with earlier arXiv revisions. No author identification or effect on the main scan.'};
  if(pair.skip)return {...about,available:false,skip:pair.skip,side:pair.side};
  const measure=k=>{
    const raw=pair[k],cutoff=history[k].cut;
    const x=reference.ordered[k],less=x.filter(v=>v<raw).length;
    return {raw,cutoff,above:raw>cutoff,less,referenceCount:x.length};
  };
  return {...about,available:true,
    formula:'Current minus half the earlier score. Sum each matched word or word pair once per version, divided by the square root of its word count.',
    location:'Prior ranges refer to the previous draft. Current ranges refer to this draft. Presence changes are independent of sentence alignment.',
    prior:{...previous(pair.prior),words:pair.prior.words,raw:pair.prior.raw},
    current:{...position(pair.current),words:pair.current.words},
    retained:pair.retained,added:pair.added,removed:pair.removed,amount:pair.amount,
    paired:measure('half'),final:measure('final'),history,
    terms:pair.terms.map(t=>({...t,prior:t.prior.map(previous),current:t.current.map(position)}))};
}
module.exports={anchor,compareBlocks,prepareVersions,versionView};
