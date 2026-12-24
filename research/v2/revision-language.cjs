'use strict';
// A paired lexical statistic. It is not a provenance verdict.
const {vocabulary}=require('../../lib/phrasing');
const {bodyValue}=require('../../lib/signals');
const {wordPattern,structure}=require('../../lib/structure');
const {compareDrafts}=require('../../lib/revision');
const {createHash}=require('node:crypto');
const {createInterface}=require('node:readline');
const sha=s=>createHash('sha256').update(s).digest('hex');
const tokens=s=>Array.from(s.matchAll(wordPattern),m=>m[0].toLowerCase());
function hashes(a){
  const result=[];
  for(let i=14;i<=a.length;i++)result.push(sha(a.slice(i-14,i).join(' ')));
  return result;
}
function lcs(a,b){
  const last=new Uint16Array(b.length+1);
  for(const x of a){
    let diagonal=0;
    for(let j=1;j<=b.length;j++){
      const prev=last[j];
      last[j]=x===b[j-1]?diagonal+1:Math.max(last[j-1],last[j]);
      diagonal=prev;
    }
  }
  return last[b.length];
}
function compute(a,b){
  const x=tokens(a),y=tokens(b);
  const pair={lengths:[x.length,y.length],source:sha(a),target:sha(b)};
  if(Math.min(x.length,y.length)<14||Math.max(x.length,y.length)>65)return {...pair,skip:'length'};
  if(x.join(' ')===y.join(' '))return {...pair,skip:'same words'};
  const before=bodyValue(a,0,0,'cross'),after=bodyValue(b,0,0,'cross');
  const u=vocabulary(a),v=vocabulary(b);
  let delta=0,total=0;
  const difference=(s,t,scores,sign)=>{
    for(const term of s.keep.keys())if(!t.keep.has(term))total++;
    for(const item of scores.phrasing.items)
      if(!t.keep.has(item.term))delta+=sign*item.contribution*Math.sqrt(s.n);
  };
  difference(u,v,before,-1);difference(v,u,after,1);
  const amount=1-2*lcs(x,y)/(x.length+y.length);
  const raw=delta/Math.sqrt(Math.max(total,4));
  return {...pair,termsChanged:total,values:{newOnly:after.raw,paired:raw,amount},
    fragments:[...new Set([...hashes(x),...hashes(y)])]};
}
function selected(old,current,id){
  const original=structure(old,'plain'),draft=structure(current,'plain');
  const changes=compareDrafts(original,draft).events;
  const candidates=changes.filter(e=>e.type==='revised').map(e=>{
    const a=original.sentences[e.oldId],b=draft.sentences[e.sentence];
    const value=compute(original.masked.slice(a.start,a.end),draft.masked.slice(b.start,b.end));
    return {...value,order:sha('revision-segment:'+id+'-'+e.oldId+'-'+e.sentence)};
  });
  const ok=candidates.filter(c=>!c.skip).sort((x,y)=>x.order.localeCompare(y.order,'en'));
  return {events:changes.length,aligned:candidates.length,valid:ok.length,
    ...(ok[0]||{skip:candidates.length?'no eligible revision':'no aligned revision'})};
}
async function run(){
  for await(const line of createInterface({input:process.stdin,crlfDelay:Infinity})){
    const {id,mode,earlier,edited}=JSON.parse(line);
    const result=mode==='author'?compute(earlier,edited):selected(earlier,edited,id);
    console.log(JSON.stringify({id,...result}));
  }
}
if(require.main===module)run().catch(e=>{console.error(e);process.exitCode=1;});
module.exports={compute,selected,lcs,tokens,hashes};
