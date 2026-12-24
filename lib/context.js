'use strict';
const {compact,wordPattern}=require('./structure');
const {local}=require('./detect');
const {contrast}=require('./contrast');
const stats=require('./body-statistics.json');
const {abstractValue,bodyValue}=require('./signals');

// A local sensitivity experiment. Preserve the chosen profile and compare
// raw scores only. No modified text is written back to the paper.
function without(block,range){
  if(!block?.eligible||!['rank','contrast','edits','cross','combined','shift'].includes(block.engine)||typeof block.view!=='string')return null;
  const a=range.start-block.start,b=range.end-block.start;
  if(!Number.isSafeInteger(a)||!Number.isSafeInteger(b)||a<0||b<=a||b>block.view.length)return null;
  const clipped=compact(block.view.slice(0,a)+' '+block.view.slice(b));
  const n=(clipped.match(wordPattern)||[]).length;
  if(n<30||n===block.n)return null;
  let value;
  if(block.engine==='contrast')value=contrast(clipped,stats[block.ref==='short'?'60':'120']);
  else if(block.engine==='cross')value=bodyValue(clipped,null,0,'cross')?.raw;
  else if(block.engine==='edits')value=bodyValue(clipped,contrast(clipped,stats['120']))?.raw;
  else{
    const rank=local(clipped,'masked').meanRank;
    value=block.engine==='rank'?rank:abstractValue(clipped,rank,block.engine)?.raw;
  }
  if(!Number.isFinite(value))return null;
  return {raw:value,delta:block.raw-value,words:n};
}
function context(block,doc){
  const items=[];
  if(!block?.eligible)return items;
  for(let i=block.from;i<=block.to;i++){
    const s=doc.sentences[i];
    const start=Math.max(s.start,block.start),end=Math.min(s.end,block.end);
    const item={start,end,sentence:i,roles:s.roles||[],clipped:s.first<block.first||s.first+s.n>block.first+block.n,
      clauses:s.clauses.map(c=>({start:Math.max(start,c.start),end:Math.min(end,c.end)})).filter(r=>r.end>r.start),
      words:[]};
    const inside=block.view.slice(start-block.start,end-block.start);
    for(const m of inside.matchAll(wordPattern))item.words.push({start:start+m.index,end:start+m.index+m[0].length});
    if(item.words.length)items.push(item);
  }
  return items;
}
module.exports={context,without};
