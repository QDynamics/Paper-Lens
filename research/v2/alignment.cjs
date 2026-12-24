'use strict';
const {createInterface}=require('node:readline');
const {structure}=require('../../lib/structure');
const revision=require('../../lib/revision');
const {originalLinks}=require('./alignment-old.cjs');
const variant=process.argv[2];
function view(words,parse){
  let source='',previous=null;
  const fixed=[];
  for(const [i,[p,t]] of words.entries()){
    if(source.length)source+=p===previous?' ':'\n\n';
    const start=source.length;
    source+=t;
    fixed.push({text:t,start,end:source.length,id:i,paragraph:p});
    previous=p;
  }
  if(!parse)return {doc:{sentences:fixed},index:fixed.map((_,i)=>i)};
  const doc=structure(source,'plain');
  let at=0;
  const index=doc.sentences.map(s=>{
    while(fixed[at]&&fixed[at].end<=s.start)at++;
    let best=-1,length=0;
    for(let k=at;k<fixed.length&&fixed[k].start<s.end;k++){
      const overlap=Math.min(s.end,fixed[k].end)-Math.max(s.start,fixed[k].start);
      if(overlap>length){length=overlap;best=k;}
    }
    return best;
  });
  return {doc,index};
}
function count(r,parse){
  const a=view(r.a,parse),b=view(r.b,parse);
  const av=revision.list(a.doc),bv=revision.list(b.doc);
  const links=(variant==='old'?originalLinks:revision.align)(av,bv);
  const predicted=new Set();
  for(const [j,v] of links){
    const u=a.index[v.i],w=b.index[j];
    if(u>=0&&w>=0)predicted.add(u+'/'+w);
  }
  const ref=new Map(),from=new Set(),to=new Set();
  const extras=variant==='old'?[]:revision.secondary(av,bv,links);
  for(const {i,j} of extras)if(a.index[i]>=0&&b.index[j]>=0)predicted.add(a.index[i]+'/'+b.index[j]);
  for(const [i,j,kind] of r.links){
    const key=i+'/'+j;
    from.add(i);
    to.add(j);
    ref.set(key,kind);
  }
  const out={paper:r.paper,version:r.version,part:r.part,view:parse?'parsed':'given',n:ref.size,
    tp:0,manual:0,reviewed:0,changed:0,revised:0,identical:0,exact:0,predicted:predicted.size,covered:0,previous:a.index.length,current:b.index.length};
  for(const [label,type] of ref){
    const hit=Number(predicted.has(label));
    out.tp+=hit;
    if(type===2){out.manual++;out.reviewed+=hit;}
    else if(type===1){out.changed++;out.revised+=hit;}
    else{out.identical++;out.exact+=hit;}
  }
  for(const label of predicted){
    const [i,j]=label.split('/').map(Number);
    if(from.has(i)&&to.has(j))out.covered++;
  }
  return out;
}
async function run(){
  for await (const line of createInterface({input:process.stdin,crlfDelay:Infinity})){
    const r=JSON.parse(line);
    console.log(JSON.stringify(count(r,false)));
    console.log(JSON.stringify(count(r,true)));
  }
}
run().catch(e=>{console.error(e);process.exitCode=1;});
