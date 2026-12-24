'use strict';

const {protect,tokenize,sentences}=require('./prose');
const {partition,shortFeatures}=require('./passages');
const {rankFeatures}=require('./review');
const calibration=require('./passage-model.json');

const levels=['clear','weak','moderate','strong'];
const compact=s=>s.replace(/\s+/gu,' ').trim();
const rank=prose=>rankFeatures(shortFeatures(prose),calibration);
function tier(index) {
  return levels[calibration.levels.filter(x=>index>=x).length];
}
function local(text,format='auto',cache=null) {
  // Re-masking already compacted prose can swallow an inequality that now
  // shares a physical line with the next comparison.
  const {text:masked,spans}=format==='masked'?{text,spans:[]}:protect(text,format);
  const windows=partition(masked);
  const chunks=windows.map(({start,end,n})=>{
    const prose=masked.slice(start,end);
    let value=cache?.get(prose);
    if(!value){
      value=rank(prose);
      if(cache && prose.length<6000){
        if(cache.size>=512)cache.delete(cache.keys().next().value);
        cache.set(prose,value);
      }
    }
    return {start,end,n,...value,level:tier(value.index),excerpt:compact(prose).slice(0,175)};
  });
  const total=chunks.reduce((s,c)=>s+c.n,0);
  const flagged=chunks.filter(c=>c.level!=='clear');
  const marked=flagged.reduce((s,c)=>s+c.n,0);
  return {kind:'local',total,marked,chunks,flagged,masked,spans,
    meanRank:total?chunks.reduce((s,c)=>s+c.n*c.index,0)/total:null,
    meanMargin:total?chunks.reduce((s,c)=>s+c.n*c.margin,0)/total:null,
    readable:tokenize(text).length,
    score:total?100*marked/total:null,words:total||tokenize(masked).length};
}

// This describes a change in the local feature model when a sentence is
// omitted, not authorship of that sentence or any remote model's reasoning.
function explain(report,chunk) {
  if(report.kind!=='local')return null;
  const prose=report.masked.slice(chunk.start,chunk.end);
  let emphasis=null;
  const units=sentences(prose.replace(/\s/g,' '));
  for(const s of units){
    if(chunk.n-s.words.length<calibration.min)continue;
    const without=rank(prose.slice(0,s.start)+' '+prose.slice(s.end)).index;
    const drop=chunk.index-without;
    if(drop>=3 && (!emphasis || drop>emphasis.drop)){
      emphasis={start:chunk.start+s.start,end:chunk.start+s.end,drop,quote:compact(s.text)};
    }
  }
  const values=shortFeatures(prose);
  const effects=chunk.effects.filter(e=>e.value>0 && values[e.name]>0).slice(0,3).map(e=>e.name);
  const cues=[];
  const phrase=prose.match(/\b(?:our (?:findings|work|study|results|research)|the results (?:show|suggest|indicate)|this (?:study|paper|research)|(?:novel|comprehensive|significant|substantial|important|valuable|promising|powerful) [\p{L}-]+|paves? the way)\b/iu);
  if(phrase)cues.push('Check whether “'+compact(phrase[0])+'” can give way to the measured quantity, comparison or condition.');
  const grams=new Map();
  for(const s of units){
    for(let i=0;i<s.words.length-2;i++){
      const term=s.words.slice(i,i+3).join(' ').toLowerCase();
      grams.set(term,(grams.get(term)||0)+1);
    }
  }
  const repeat=[...grams].filter(([,n])=>n>=2).sort((a,b)=>b[1]-a[1])[0];
  if(repeat)cues.push('“'+repeat[0]+'” appears '+repeat[1]+' times. Keep it if the term needs to stay consistent.');
  if(!cues.length && /\b(?:while|whereas|but|however|yet|unlike)\b/i.test(prose))
    cues.push('This passage sets up a contrast. Check that it names what changed and what stayed fixed.');
  if(!cues.length)cues.push('Read the main claim alongside its assumptions. Preserve technical terms, quantities and qualifications.');
  return {emphasis,effects,cues};
}

// Split highlights around every protected region. Never use reconstructed
// text for a replacement. Offsets always refer to the original editor string.
function painted(report,active,emphasis) {
  const ranges=[];
  let j=0;
  for(const part of report.flagged) {
    let at=part.start;
    const pieces=[];
    while(j<report.spans.length && report.spans[j][1]<=at)j++;
    for(let i=j;i<report.spans.length && report.spans[i][0]<part.end;i++){
      const [lo,hi]=report.spans[i];
      if(at<lo)pieces.push([at,lo]);
      at=Math.max(at,hi);
    }
    if(at<part.end)pieces.push([at,part.end]);
    for(const [a,b] of pieces){
      let start=a,end=b;
      while(start<end && /\s/.test(report.masked[start]))start++;
      while(end>start && /\s/.test(report.masked[end-1]))end--;
      if(end<=start)continue;
      const bounds=[start,end];
      if(active===part && emphasis)for(const x of [emphasis.start,emphasis.end])if(start<x&&x<end)bounds.push(x);
      bounds.sort((a,b)=>a-b);
      for(let i=0;i<bounds.length-1;i++){
        const deep=active===part && emphasis && bounds[i]>=emphasis.start && bounds[i+1]<=emphasis.end;
        ranges.push({start:bounds[i],end:bounds[i+1],level:part.level,selected:active===part,deep:!!deep});
      }
    }
  }
  return ranges;
}

const MAX_INPUT=40000;
function batches(source) {
  const out=[];
  let a=0;
  while(a<source.length){
    let end=source.length;
    if(end-a>MAX_INPUT) {
      // Keep room on the last request, prefer a paragraph or sentence break.
      const limit=Math.min(a+MAX_INPUT,source.length-1000);
      const floor=Math.max(a+1000,limit-7000);
      end=limit;
      for (const delimiter of ['\n\n','\n','. ',' ']){
        const cut=source.lastIndexOf(delimiter,limit-delimiter.length);
        if(cut>=floor){end=cut+delimiter.length;break;}
      }
      if(/[\uD800-\uDBFF]/.test(source[end-1]))end--;
    }
    out.push({start:a,text:source.slice(a,end)});
    a=end;
  }
  return out;
}

function remote(source,results) {
  const parts=batches(source);
  const invalid=()=>{throw new Error('The detector returned missing or inconsistent offsets. No result was applied.');};
  if(!parts.length || !Array.isArray(results) || parts.length!==results.length)invalid();
  const chunks=[];
  let weighted=0;
  const scores=[];
  for(const [i,part] of parts.entries()){
    const result=results[i];
    if(!result || !Number.isFinite(result.ai_score) || result.ai_score<0 || result.ai_score>100 || !Array.isArray(result.chunks))invalid();
    scores.push(result.ai_score);
    weighted+=result.ai_score*part.text.length;
    let prev=0;
    for(const c of result.chunks){
      const a=c.start_offset,b=c.end_offset;
      if(!Number.isInteger(a)||!Number.isInteger(b)||a<prev||a>=b||b>part.text.length||typeof c.is_ai_generated!=='boolean'||
        (c.raw_ai_score!=null&&!Number.isFinite(c.raw_ai_score))||
        /[\uDC00-\uDFFF]/.test(part.text[a])||/[\uDC00-\uDFFF]/.test(part.text[b]))invalid();
      const words=part.text.slice(a,b);
      chunks.push({start:part.start+a,end:part.start+b,n:tokenize(words).length,level:c.is_ai_generated?'flagged':'clear',
        excerpt:compact(words).slice(0,175),raw:c.raw_ai_score,part:i+1});
      prev=b;
    }
  }
  const flagged=chunks.filter(c=>c.level==='flagged');
  return {kind:'grammarly',score:weighted/source.length,scores,masked:source,spans:[],chunks,flagged,
    total:chunks.reduce((s,c)=>s+c.n,0),marked:flagged.reduce((s,c)=>s+c.n,0)};
}
module.exports={local,explain,painted,remote,batches,calibration,tier};
