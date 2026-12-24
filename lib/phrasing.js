'use strict';
// One occurrence per manuscript unit, with exact local source offsets.
// No token is interpreted as individual origin evidence.
const {wordPattern}=require('./structure');
function vocabulary(text){
  const keep=new Map();
  let prev,at,n=0;
  for(const match of text.matchAll(wordPattern)){
    n++;
    const token=match[0];
    if(!/^[a-zA-Z]{1,18}$/.test(token)||/^[A-Z]{2,}$|.[A-Z]/.test(token)){prev=null;continue;}
    const word=token.toLowerCase();
    const start=match.index,end=start+token.length;
    if(token.length>=2&&!keep.has(word))keep.set(word,{start,end});
    if(prev&&/^\s+$/.test(text.slice(at.end,start))){
      const name=prev+' '+word;
      if(!keep.has(name))keep.set(name,{start:at.start,end});
    }
    prev=word;at={start,end};
  }
  return {keep,n};
}
function shift(text,weights,details=false){
  const {keep,n}=vocabulary(text);
  const matches=[];
  let value=0;
  if(!n)return null;
  for(const [term,range] of keep){
    if(!Object.hasOwn(weights,term))continue;
    const piece=weights[term]*(term.includes(' ')?0.5:1)/Math.sqrt(n);
    value+=piece;
    if(details)matches.push({...range,term,piece});
  }
  if(!details)return value;
  matches.sort((a,b)=>Math.abs(b.piece)-Math.abs(a.piece)||a.start-b.start);
  return {value,n,matches};
}
function combined(rank,indicator,normal){
  if(!Number.isFinite(rank)||!Number.isFinite(indicator))return null;
  return .5*((rank-normal.rank.mean)/normal.rank.sd+(indicator-normal.shift.mean)/normal.shift.sd);
}
module.exports={vocabulary,shift,combined};
