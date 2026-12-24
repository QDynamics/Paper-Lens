'use strict';
// Exact 18-word screening. Index the shorter side (candidate paragraphs) and
// stream older public materials. No external rank or detector values here.
const {createInterface}=require('node:readline');
const {createHash}=require('node:crypto');
const {norm}=require('./ledger-input.cjs');
const {structure,compact}=require('../../lib/structure');
const {protect}=require('../../lib/prose');
const sha=s=>createHash('sha256').update(s).digest('hex');
const send=v=>console.log(JSON.stringify(v));
const dict=new Map(),buckets=Array.from({length:256},()=>new Map());
const old=new Set(),within=new Set(),valid=new Set(),test=new Set(),byKey=new Map();
const encode=(w,add)=>{
  let code=dict.get(w);
  if(!code&&add){
    const n=dict.size+1;
    code=n>=65535?String.fromCharCode(65535,n>>>16,n&65535):String.fromCharCode(n);
    dict.set(w,code);
  }
  return code;
};
function index(words,article){
  const ids=[];
  let j=0;
  for(let i=0;i<words.length;i++){
    const code=encode(words[i],article!==null);
    ids.push(code);
    if(!code)j=i+1;
    if(i-j<17)continue;
    const key=ids.slice(i-17,i+1).join('');
    const row=buckets[(key.charCodeAt(0)+key.charCodeAt(4)+key.charCodeAt(11))&255];
    const hit=row.get(key);
    if(article===null){
      if(typeof hit==='string')old.add(hit);
      else if(hit)for(const id of hit)old.add(id);
    }else if(hit==null)row.set(key,article);
    else if(typeof hit==='string'){
      if(hit!==article)row.set(key,new Set([hit,article]));
    }else hit.add(article);
  }
}
function pairs(w){
  const a=new Set();
  for(let i=2;i<w.length;i++)a.add(w.slice(i-2,i+1).join(' '));
  return a;
}
function rankLink(item,words){
  if(item.multiplicity!==1)return;
  const k=[item.part,item.paper,item.register,item.label,item.model].join('/');
  const match=byKey.get(k);
  if(!match){
    byKey.set(k,{form:item.form,id:item.id,words});
    return;
  }
  if(item.form===match.form)throw Error('Repeated format');
  const a=pairs(match.words),b=pairs(words);
  let n=0;
  for(const s of a)if(b.has(s))n++;
  send({link:[match.id,item.id],dice:n?2*n/(a.size+b.size):0});
  byKey.delete(k);
}
function passage(item){
  const {text,...entry}=item;
  const d=structure(text,item.form==='latex'?'latex':'plain','body');
  const words=norm(d.masked);
  (item.part==='validation'?valid:test).add(item.paper);
  index(words,item.paper);
  rankLink(item,words);
  const cells=[];
  for(const n of [60,120]){
    if(d.tokens.length<n){cells.push({n,status:'short'});continue;}
    const a=d.tokens[0].start,b=d.tokens[n-1].end;
    const body=compact(d.masked.slice(a,b));
    const letters=body.match(/\p{L}/gu)||[];
    if(!letters.length||(body.match(/[a-z]/gi)||[]).length/letters.length<.85){
      cells.push({n,status:'language'});continue;
    }
    cells.push({n,status:'ok',hash:sha(body),text:body});
  }
  send({...entry,source:sha(text),words:d.tokens.length,cells});
}
async function run(){
  let count=0,history=0,scan=false;
  for await(const line of createInterface({input:process.stdin,crlfDelay:Infinity})){
    const item=JSON.parse(line);
    if(item.reference){
      if(!scan){
        scan=true;
        byKey.clear();
        for(const row of buckets)for(const ids of row.values()){
          if(typeof ids==='string')continue;
          if([...ids].some(k=>valid.has(k)))for(const k of ids)if(test.has(k))within.add(k);
        }
      }
      const words=norm(protect(item.text,item.reference==='historical'?'plain':'auto').text);
      if(item.reference==='dev'){
        const start=Math.floor((words.length-120)/2);
        words.splice(start+120);words.splice(0,start);
      }
      index(words,null);
      if(++history%100000===0)console.error('History',history);
    }else{
      if(scan)throw Error('Late candidate');
      passage(item);
      if(++count%10000===0)console.error(count,'candidate passages');
    }
  }
  if(!count||!history||[...test].some(x=>valid.has(x)))throw Error('Incomplete or overlapping split');
  send({count,history,earlier:[...old].sort(),within:[...within].sort()});
}
run().catch(e=>{console.error(e);process.exitCode=1;});
