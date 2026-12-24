'use strict';
const {context,without}=require('./context');
const {compact,wordPattern}=require('./structure');
const {joinDecorations}=require('./typesetting');
const {contrast}=require('./contrast');
const {local}=require('./detect');
const {bodyValue,abstractValue}=require('./signals');
const statistics=require('./body-statistics.json');

// Sensitivity, not a prediction. Preserve the original window, including
// its engine. Never give a shortened input a new threshold or source label.
const methods=new Set(['rank','contrast','edits','cross','combined','shift']);
function omit(b,range,source){
  if(!b?.joined||b.engine==='shift'||b.engine==='cross')return without(b,range);
  if(!b.eligible||!methods.has(b.engine)||typeof source!=='string'||typeof b.view!=='string'||
      !Number.isFinite(b.raw)||joinDecorations(b.view,source,b.start)!==b.text)return null;
  const a=range.start-b.start,c=range.end-b.start;
  if(!Number.isSafeInteger(a)||!Number.isSafeInteger(c)||a<0||a>=c||c>b.view.length)return null;
  // Preserve the absolute coordinates of the surviving TeX commands. A
  // removed word must not become another decoration gap that can be joined.
  const left=b.view.slice(0,a),right=b.view.slice(c);
  const visible=compact(left+' '+right);
  const n=(visible.match(wordPattern)||[]).length;
  if(n<30||n===b.n)return null;
  const t=compact((joinDecorations(left,source,b.start)||left)+' '+
                  (joinDecorations(right,source,range.end)||right));
  // Match typesetting.finish and signals.selected. Phrase features use
  // the position-preserving view. Other features use the compact input.
  let raw;
  if(b.engine==='contrast'||b.engine==='edits'){
    const stat=contrast(t,statistics[b.ref==='short'?'60':'120']);
    raw=b.engine==='edits'?bodyValue(visible,stat)?.raw:stat;
  }else{
    const rank=local(t,'masked').meanRank;
    raw=b.engine==='combined'?abstractValue(visible,rank,'combined')?.raw:rank;
  }
  return Number.isFinite(raw)?{raw,delta:b.raw-raw,words:n}:null;
}
function omissions(b,doc,position=r=>({start:r.start,end:r.end}),source){
  if(!b?.eligible||!methods.has(b.engine)||!Number.isFinite(b.raw)||typeof b.view!=='string')return null;
  const rows=[];
  let evaluated=0;
  for(const part of context(b,doc)){
    const item={sentence:part.sentence,...position(part),words:part.words.length};
    const reason=part.clipped?'part':item.words<6?'short':b.n-item.words<30?'remaining':null;
    const r=reason?null:omit(b,part,source);
    if(!r||r.words!==b.n-item.words||!Number.isFinite(r.raw-b.raw)){
      rows.push({...item,reason:reason||'unavailable'});
      continue;
    }
    rows.push({...item,remaining:r.words,after:r.raw,change:r.raw-b.raw});
    evaluated++;
  }
  return {method:'omit-one-in-place',baseline:b.raw,engine:b.engine,direction:'remaining minus full window',
    scope:'Raw sensitivity to length and wording. No authorship or independent sentence verdict.',evaluated,rows};
}
module.exports={omissions,omit};
