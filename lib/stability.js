'use strict';

// The same sentence can participate in different scored windows after an
// edit elsewhere. An alert belongs only to its window. Do not align boilerplate
// by position and do not transfer a decision between detector families.
const {parseSource,languageView,scored}=require('./typesetting');
const {sectionScope}=require('./section-scope');
const {selected}=require('./signals');
function unique(doc,source){
  const found=new Map();
  for(const s of doc.sentences){
    const key=source.slice(s.start,s.end);
    found.set(key,found.has(key)?null:s);
  }
  return found;
}
function compatible(a,x,b,y){
  if(x.n!==y.n)return false;
  for(let i=0;i<x.n;i++){
    const p=a.tokens[x.first+i],q=b.tokens[y.first+i];
    if(p.start-x.start!==q.start-y.start||p.end-x.start!==q.end-y.start)return false;
  }
  return true;
}
function owners(doc,blocks){
  const slots=new Int32Array(doc.tokens.length).fill(-1);
  for(const b of blocks)if(b.eligible&&!b.unmatched&&b.ref)slots.fill(b.id,b.first,b.first+b.n);
  return slots;
}
function portable(b){
  const values={[b.engine]:b.raw};
  const methods=b.ref==='abstract'?[['shift','contrast'],['combined','contrast']]:
    b.ref==='body'?[['rank','edits'],['rank','cross']]:[];
  for(const [a,k] of methods){
    const [v]=selected([b],null,'p05','physics',a,k);
    if(v.check)values[v.engine]=v.raw;
  }
  return values;
}
const span=b=>({start:b.start,end:b.end});
function intersect(previous,draft,prior,source,before,now){
  const x=unique(previous,prior),y=unique(draft,source);
  const u=owners(previous,before),v=owners(draft,now);
  const slots={},matches=[];
  let ambiguous=0,identical=0,length=0,eligible=0;
  for(const [text,s] of y){
    if(!x.has(text))continue;
    const earlier=x.get(text);
    if(!s||!earlier||!compatible(previous,earlier,draft,s)){ambiguous++;continue;}
    identical++;length+=s.n;
    const runs=[];
    for(let i=0,j=0;i<s.n;i=j){
      const a=u[earlier.first+i],b=v[s.first+i];
      j=i+1;
      while(j<s.n&&u[earlier.first+j]===a&&v[s.first+j]===b)j++;
      if(a<0||b<0)continue;
      const p=before[a],q=now[b];
      if(p.kind!==q.kind||p.ref!==q.ref||p.role!==q.role||p.n!==q.n)continue;
      eligible+=j-i;
      if(!slots[a])slots[a]={...span(p),values:portable(p)};
      const first=draft.tokens[s.first+i],last=draft.tokens[s.first+j-1];
      runs.push({a,b,words:j-i,start:first.start,end:last.end});
    }
    if(runs.length)matches.push({oldId:earlier.id,id:s.id,old:span(earlier),current:span(s),runs});
  }
  return {identical,length,eligible,ambiguous,slots,matches};
}
function prepareStability(draft,source,blocks,format,options,cache,earlier){
  const prior=options.prior;
  if(!earlier||!prior)return null;
  if(options.rawOnly)return {disabled:'raw-only'};
  const old=sectionScope(!options.profile||options.profile==='auto'?earlier:parseSource(prior,format,options.profile));
  const before=scored(languageView(old,prior),prior,cache,options);
  for(const b of before)if(old.sections[b.section].proof)b.unmatched='proof';
  return intersect(old,draft,prior,source,before,blocks);
}
function stability(plan,blocks,{extra=false,position=span,previous=span}={}){
  if(!plan)return null;
  if(plan.disabled)return {disabled:plan.disabled};
  if(extra||blocks.some(b=>['luca','desklib'].includes(b.engine)))return {disabled:'missing-scores'};
  const items=[];
  let compared=0,up=0,down=0,paired=0;
  for(const match of plan.matches){
    const changes=[];
    let any=false;
    for(const r of match.runs){
      const a=plan.slots[r.a],b=blocks[r.b];
      if(!b?.check||!b.eligible||b.clipped||b.unmatched)continue;
      const old=a.values[b.engine],cutoff=b.check.threshold;
      if(!Number.isFinite(old)||!Number.isFinite(b.raw)||!Number.isFinite(cutoff))continue;
      any=true;compared+=r.words;
      const was=old>cutoff,is=b.raw>cutoff;
      if(was===is)continue;
      if(is)up+=r.words;
      else down+=r.words;
      changes.push({at:position(r),words:r.words,windowWords:b.n,method:b.engine,role:b.role,reference:b.ref,
        cutoff,budget:b.check.budget,direction:is?'entered':'left',
        old:{id:r.a,at:previous(a),raw:old},current:{id:r.b,at:position(b),raw:b.raw}});
    }
    if(any)paired++;
    if(changes.length)items.push({oldId:match.oldId,sentence:match.id,earlier:previous(match.old),
        current:position(match.current),changes});
  }
  return {sameSentences:plan.identical,ambiguous:plan.ambiguous,sameWords:plan.length,paired,compared,
    skipped:plan.length-compared,entered:up,left:down,items};
}
module.exports={prepareStability,stability,intersect};
