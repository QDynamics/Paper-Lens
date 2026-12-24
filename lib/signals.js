'use strict';
const {local}=require('./detect');
const {contrast}=require('./contrast');
const profiles=require('./body-statistics.json');
const budgets=require('./budgets.json');
const physics=require('./physics-guard.json');
const language=require('./abstract-language.json');
const bodyLanguage=require('./body-language.json');
const crossLanguage=require('./cross-reference.json');
const {shift,combined}=require('./phrasing');
const {validEnvelope}=require('./adapters');
const {compact}=require('./structure');

const engines={rank:'Archive rank',contrast:'Body contrast',edits:'Contrast + phrasing',cross:'Revision wording',combined:'Rank + phrasing',shift:'Phrasing',luca:'lucadagati · DeBERTa',desklib:'Desklib Academic'};
const panels={abstract:'Abstracts',body:'120-word body',short:'60-word body'};
function reference(raw,kind,engine,budget='p05',role=null){
  const phrase=kind==='abstract'&&(engine==='combined'||engine==='shift');
  const adjusted=kind==='body'&&(engine==='edits'?bodyLanguage:engine==='cross'?crossLanguage:null);
  const base=adjusted?adjusted.bounds.archive:phrase?language.base[engine]:budgets[kind]?.[engine];
  if(!Number.isFinite(raw)||!base?.centiles||!['p05','p01'].includes(budget))return null;
  const roleCfg=adjusted?adjusted.bounds[role]:phrase&&role==='abstract0'?language.physics[engine]:physics[role]?.[engine];
  const cfg=roleCfg||base;
  const threshold=Math.max(base[budget],cfg[budget]);
  let centile=0;
  for(const key of cfg.centiles)if(raw>key)centile++;
  return {engine,kind,raw,threshold,centile:Math.min(100,centile),n:cfg.n,above:raw>threshold,budget,
    role:roleCfg?role:null,base:base[budget],roleCutoff:roleCfg?.[budget]??null};
}
function roleOf(doc,kind,ref,first,last){
  if(!ref)return null;
  if(ref==='abstract')return 'abstract0';
  const length=ref==='short'?60:120;
  if(kind==='introduction')return 'introduction'+length;
  if(kind==='figure')return 'figure'+length;
  if(!['body','discussion','results'].includes(kind))return null;
  for(let i=first;i<=last;i++){
    if(doc.sentences[i].refs.some(r=>r.kind==='figure'||r.kind==='reference'&&
      doc.figures.some(f=>f.kind==='figure'&&f.labels.includes(r.key))))return 'figure'+length;
  }
  return null;
}

function windowSizes(n,kind){
  // Roles never share a window. Within ordinary body text use disjoint,
  // nearly equal windows plus exact calibration lengths where possible.
  if(n<30)return [];
  if(kind==='abstract'&&n<=360)return [n];
  const sizes=[];
  while(n>180){sizes.push(120);n-=120;}
  if(n===180)sizes.push(120,60);
  else if(n>=150)sizes.push(Math.ceil(n/2),Math.floor(n/2));
  else sizes.push(n);
  return sizes;
}

function languageOK(text){
  const letters=text.match(/\p{L}/gu)||[];
  return letters.length>0&&(text.match(/[a-z]/gi)||[]).length/letters.length>=.85;
}
// A narrower evidence set than the role reference. The original primary
// role may include part of a sentence whose citation falls in the next span.
function explicitFigure(doc,b){
  if(b.role!=='figure120'||b.n!==120||!b.eligible||b.ref!=='body')return false;
  if(/^\s*fig(?:ure)?\.?\s+[Ss]?\d+(?:\s*\(?[a-z]\)?)?\s*(?:[:\u2014]|\.(?:\s|$))/i.test(b.text))return false;
  for(let i=b.from;i<=b.to;i++){
    if(doc.sentences[i].refs.some(r=>r.kind==='figure'&&r.number&&r.start>=b.start&&r.end<=b.end))return true;
  }
  return false;
}
function windows(doc){
  const segments=[];
  for(const section of doc.sections){
    let current;
    for(const p of section.paragraphs.map(i=>doc.paragraphs[i])){
      const kind=p.kind;
      if(!current||kind!==current.kind||kind==='caption'){
        current={section:section.id,kind,first:doc.sentences[p.sentences[0]].first,n:0};
        segments.push(current);
      }
      current.n+=p.n;
    }
  }
  const spans=[];
  for(const segment of segments){
    let at=segment.first;
    const sizes=windowSizes(segment.n,segment.kind);
    for(const n of sizes){
      const begin=doc.tokens[at],last=doc.tokens[at+n-1];
      let end=last.end,start=begin.start;
      while(end<doc.masked.length&&/[.!?,”’"')\]]/.test(doc.masked[end]))end++;
      if(segment.kind==='abstract'&&sizes.length===1){
        // Keep initial quotation marks and trailing units (including %)
        // for whole abstracts. The body reference ends at a token boundary.
        const a=doc.sentences[begin.sentence],b=doc.sentences[last.sentence];
        start=a.start+doc.masked.slice(a.start,start).match(/^\s*/)[0].length;
        end=Math.max(end,b.end-doc.masked.slice(last.end,b.end).match(/\s*$/)[0].length);
      }
      const view=doc.masked.slice(start,end),text=compact(view);
      const eligible=languageOK(text);
      const section=segment.section, kind=segment.kind;
      let ref=null;
      if(kind==='abstract'){
        if(sizes.length===1&&n>=80&&n<=360)ref='abstract';
      }else if(kind!=='caption'&&n>=45)ref=n<90?'short':'body';
      if(!eligible)ref=null;
      const transferred=ref==='body'?n!==120:ref==='short'?n!==60:false;
      const role=roleOf(doc,kind,ref,begin.sentence,last.sentence);
      spans.push({id:spans.length,start,end,n,kind,section,text,view,eligible,ref,transferred,role,
        first:at,from:begin.sentence,to:last.sentence,paragraph:doc.sentences[begin.sentence].paragraph});
      const b=spans[spans.length-1];
      if(explicitFigure(doc,b))b.numberedFigure=true;
      at+=n;
    }
  }
  // A region explicitly marked as a proof has no reliable pooled prose
  // cutoff. The masked version no longer contains the environment markers.
  const intervals=[];
  let proof=null,depth=0;
  for(const m of (doc.visible||'').matchAll(/\\(begin|end)\s*\{proof\*?\}/gi)){
    if(m[1].toLowerCase()==='begin'){proof??=m.index;depth++;continue;}
    if(depth>0&&--depth===0){intervals.push([proof,m.index+m[0].length]);proof=null;}
  }
  if(proof!=null)intervals.push([proof,doc.visible.length]);
  const proofSections=new Set();
  for(const s of doc.sections){
    const title=s.title?.trim()||'';
    const proofTitle=/^(?:proofs?|mathematical proofs?)\b/i.test(title)&&
      !/^proofs?[-\s]+of[-\s]+(?:principle|concept)\b/i.test(title);
    if(proofTitle||proofSections.has(s.parent))
      proofSections.add(s.id);
  }
  let i=0;
  for(const b of spans){
    while(i<intervals.length&&intervals[i][1]<=b.start)i++;
    if(proofSections.has(b.section)||i<intervals.length&&intervals[i][0]<b.end)b.unmatched='proof';
  }
  return spans;
}
function cacheGet(cache,key,compute){
  const found=cache?.get(key);
  if(found)return found;
  const value=compute();
  if(cache&&key.length<12000){
    while(cache.size>=600)cache.delete(cache.keys().next().value);
    cache.set(key,value);
  }
  return value;
}
function score(doc,cache=null,budget='p05',domain='physics',rawOnly=false){
  const blocks=windows(doc);
  for(const b of blocks){
    if(!b.eligible)continue;
    if(rawOnly)b.unmatched='raw-only';
    const key='2.0|'+b.kind+'|'+b.ref+'|'+b.text;
    const r=cacheGet(cache?.units,key,()=>{
      const baseline=local(b.text,'masked',cache?.passages);
      const useContrast=b.ref==='short'||b.ref==='body';
      const stats=useContrast?contrast(b.text,profiles[b.ref==='short'?'60':'120'],true):null;
      const largest=baseline.chunks.reduce((a,c)=>a&&a.index>=c.index?a:c,null);
      const effects=stats?.effects||largest?.effects||[];
      return {raw:stats?.value??baseline.meanRank,rank:baseline.meanRank,margin:baseline.meanMargin,effects,
        engine:useContrast?'contrast':'rank',influence:useContrast?null:largest?.index};
    });
    Object.assign(b,r,{check:b.unmatched?null:reference(r.raw,b.ref,r.engine,budget,domain==='physics'?b.role:null)});
  }
  return blocks;
}
function abstractValue(view,rank,engine,offset=0){
  const lex=shift(view,language.weights,true);
  if(!lex||!Number.isFinite(rank))return null;
  const combinedMode=engine==='combined';
  const scale=combinedMode ? 0.5/language.normal.shift.sd : 1;
  const raw=combinedMode?combined(rank,lex.value,language.normal):lex.value;
  const items=lex.matches.map(({term,start,end,piece})=>({term,start:offset+start,end:offset+end,contribution:piece*scale}));
  const rankPart=combinedMode ? 0.5*(rank-language.normal.rank.mean)/language.normal.rank.sd : 0;
  const intercept=combinedMode?-language.normal.shift.mean*scale:0;
  return {raw,engine,phrasing:{value:lex.value,rankPart,intercept,items},effects:[],influence:null};
}
// An opt-in portable statistic for 90–149-word body windows. Unlike the
// abstract reading, both within-paper frequency contrasts are required.
function bodyValue(view,baseline,offset=0,mode='edits'){
  const cross=mode==='cross';
  if(!cross&&!Number.isFinite(baseline))return null;
  const {normal}=cross?crossLanguage:bodyLanguage;
  const scores={},matches=new Map();
  const contrastPart=cross?0:.5*(baseline-normal.contrast.mean)/normal.contrast.sd;
  let intercept=0;
  for(const k of cross?['abstract','paraphrase','summary']:['paraphrase','summary']){
    const result=shift(view,k==='abstract'?language.weights:bodyLanguage.weights[k],true);
    if(!result)return null;
    scores[k]=result.value;
    const scale=(k==='abstract'?.5:.25)/normal[k].sd;
    intercept-=normal[k].mean*scale;
    for(const {term,start,end,piece} of result.matches){
      if(!matches.has(term))matches.set(term,{term,start:offset+start,end:offset+end,contribution:0});
      const item=matches.get(term);
      item[k]=scale*piece;
      item.contribution+=item[k];
    }
  }
  const z=k=>(scores[k]-normal[k].mean)/normal[k].sd;
  const raw=cross?.5*z('abstract')+.25*z('paraphrase')+.25*z('summary'):contrastPart+.25*(z('paraphrase')+z('summary'));
  const items=[...matches.values()].sort((a,b)=>Math.abs(b.contribution)-Math.abs(a.contribution)||a.start-b.start);
  const extra=cross?{}:{baseline,contrastPart};
  return {raw,engine:mode,phrasing:{...extra,intercept,components:scores,items},effects:[],influence:null};
}
function selected(blocks,extra=null,budget='p05',domain='physics',abstractMetric='rank',bodyMetric='contrast'){
  if(!['rank','combined','shift'].includes(abstractMetric))throw Error('Unknown abstract metric.');
  if(!['contrast','edits','cross'].includes(bodyMetric))throw Error('Unknown body metric.');
  if(extra&&!validEnvelope(extra,blocks.filter(b=>b.eligible).length))throw Error('Invalid detector revision, channel values or window count. Recompute the scores with the bundled utility.');
  let i=0;
  return blocks.map(b=>{
    if(!b.eligible)return b;
    const role=domain==='physics'?b.role:null;
    if(!extra){
      const a=b.ref==='abstract'&&abstractMetric!=='rank'?abstractValue(b.view,b.rank,abstractMetric,b.start):
        b.ref==='body'&&(bodyMetric==='edits'||bodyMetric==='cross'&&b.n===crossLanguage.words)?
          bodyValue(b.view,b.raw,b.start,bodyMetric):null;
      const out=a?{...b,...a}:{...b};
      out.check=out.unmatched?null:reference(out.raw,out.ref,out.engine,budget,role);
      return out;
    }
    const r=extra.rows[i++];
    return {...b,engine:extra.engine,raw:r.margin,channels:r.raw,clipped:r.clipped,effects:[],check:r.clipped||b.unmatched?null:reference(r.margin,b.ref,extra.engine,budget,role)};
  });
}
function summarize(blocks,total){
  let assessed=0,checked=0,above=0,alertWords=0,transferred=0,sum=0,rankWords=0,compared=0,guarded=0;
  for(const b of blocks){
    if(!b.eligible||b.clipped)continue;
    assessed+=b.n;
    if(Number.isFinite(b.rank)){sum+=b.rank*b.n;rankWords+=b.n;}
    if(!b.check)continue;
    compared++;
    if(b.check.role)guarded++;
    checked+=b.n;
    if(b.transferred)transferred+=b.n;
    if(b.check.above){above++;alertWords+=b.n;}
  }
  return {total,assessed,checked,skipped:total-assessed,above,transferred,alertWords,compared,guarded,
    meanRank:rankWords?sum/rankWords:null,coverage:checked?100*alertWords/checked:null,
    share:total?100*assessed/total:null};
}
module.exports={engines,panels,reference,windows,windowSizes,summarize,score,selected,abstractValue,bodyValue};
