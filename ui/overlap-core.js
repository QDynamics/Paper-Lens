'use strict';

// An exact, case-sensitive match on adjacent prose words within a paragraph.
// This module never receives a classifier output. Its labels are not scores.
const {parseJournal}=require('../lib/journal');
const lengths=Object.freeze([6,10,18]);
const bytes=2000000;
const limit=100000;
function readText(source,format='auto',profile='auto'){
  if(typeof source!=='string'||source.includes('\0'))throw Error('Invalid text input');
  if(!['auto','plain','latex'].includes(format)||!['auto','introduction','abstract','results'].includes(profile))
    throw Error('Unknown input option');
  if(source.length>bytes||new TextEncoder().encode(source).byteLength>bytes)throw Error('Input too large');
  const doc=parseJournal(source,format,profile);
  if(doc.tokens.length>limit)throw Error('Too many words');
  const tokens=doc.tokens.map(({start,end,sentence})=>{
    const word=doc.masked.slice(start,end);
    if(!word||word!==source.slice(start,end))throw Error('Source token changed');
    return {start,end,p:doc.sentences[sentence].paragraph,word};
  });
  const lines=[0];
  for(const m of source.matchAll(/\r\n?|\n/g))lines.push(m.index+m[0].length);
  return {source,lines,tokens,tex:doc.tex,paragraphs:doc.paragraphs.length};
}
function position(lines,value){
  let lo=0,hi=lines.length;
  while(hi-lo>1){
    const mid=(lo+hi)>>>1;
    if(lines[mid]>value)hi=mid;
    else lo=mid;
  }
  return {line:lo+1,column:value-lines[lo]+1};
}
function interval(d,first,after){
  if(!(Number.isSafeInteger(first)&&Number.isSafeInteger(after)&&first>=0&&first<after&&after<=d.tokens.length))
    throw Error('Invalid word range');
  const start=d.tokens[first].start,end=d.tokens[after-1].end;
  return {first,after,start,end,...position(d.lines,start)};
}
function phrases(tokens,k,dictionary){
  // Integer keys preserve literal case, cannot collide on a separator, and
  // bound the space used by repeated windows containing a very long word.
  const keys=tokens.map(t=>{
    if(!dictionary.has(t.word))dictionary.set(t.word,dictionary.size);
    return dictionary.get(t.word);
  });
  const result=[];
  for(let i=0;i+k<=tokens.length;i++){
    if(tokens[i].p===tokens[i+k-1].p)result.push([i,keys.slice(i,i+k).join(',')]);
  }
  return result;
}
function indexMatches(list,query){
  const index=new Map();
  for(const [i,t] of list){
    if(!index.has(t))index.set(t,[]);
    index.get(t).push(i);
  }
  const map=new Map();
  for(const [i,t] of query){
    const entries=index.get(t);
    if(entries)map.set(i,entries);
  }
  return map;
}
function join(a,b,current,k=10){
  if(!lengths.includes(k))throw Error('Choose 6, 10, or 18 consecutive words');
  const dict=new Map();
  const query=phrases(current.tokens,k,dict);
  const refs=[phrases(a.tokens,k,dict),phrases(b.tokens,k,dict)];
  const lookup=refs.map(r=>indexMatches(r,query));
  const labels=new Uint8Array(current.tokens.length);
  const eligible=new Uint8Array(labels.length);
  for(const [i] of query){
    const mask=Number(lookup[0].has(i)) + 2*Number(lookup[1].has(i));
    for(let j=i;j<i+k;j++){labels[j]|=mask;eligible[j]=1;}
  }
  const counts=[0,0,0,0],ranges=[];
  let isolated=0;
  for(let i=0;i<labels.length;){
    const state=labels[i],p=current.tokens[i].p;
    let end=i+1;
    while(end<labels.length&&labels[end]===state&&current.tokens[end].p===p)end++;
    const range={...interval(current,i,end),state,eligible:!!eligible[i],paragraph:p};
    ranges.push(range);
    counts[state]+=end-i;
    if(!eligible[i])isolated+=end-i;
    i=end;
  }
  return {labels,counts,isolated,ranges,lookup,docs:[a,b,current],k,valid:[...refs,query].map(q=>q.length>0)};
}
function findPhrase(result,word,ref,occurrence=0){
  if(!Number.isSafeInteger(word)||word<0||word>=result.labels.length||![0,1].includes(ref))
    throw Error('Invalid word or reference');
  const {k,lookup,docs}=result;
  let best=-1,distance=Infinity;
  for(let i=Math.max(0,word-k+1);i<=word;i++){
    if(!lookup[ref].has(i))continue;
    const d=Math.abs(2*word-2*i-(k-1));
    if(d<distance){best=i;distance=d;}
  }
  if(best<0)return null;
  const list=lookup[ref].get(best);
  if(!Number.isSafeInteger(occurrence)||occurrence<0||occurrence>=list.length)
    throw Error('Invalid occurrence');
  const pos=list[occurrence],a=docs[ref],c=docs[2];
  const original=interval(a,pos,pos+k),target=interval(c,best,best+k);
  const gaps=[];
  for(let i=1;i<k;i++){
    const gap=(draft,j)=>[draft.tokens[j+i-1].end,draft.tokens[j+i].start];
    const left=gap(a,pos),right=gap(c,best);
    const l=a.source.slice(...left),r=c.source.slice(...right);
    if(l!==r)gaps.push({original:left,target:right,whitespace:l.replace(/\s/g,'')===r.replace(/\s/g,'')});
  }
  return {ref,occurrence,count:list.length,original,target,gaps,sourceWord:pos+word-best,word};
}
module.exports={lengths,bytes,limit,readText,interval,position,join,findPhrase};
