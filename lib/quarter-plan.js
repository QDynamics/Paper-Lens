'use strict';
// A target maps to a specific interval of 30 original words. A context
// always contains 120 words, even for the first or last target in a run.
const {wordPattern,compact}=require('./structure');
const weights=[1,3,3,1];
function plan(blocks){
  const comparable=b=>b?.eligible&&b.ref==='body'&&b.n>=90&&b.n<=149;
  const adjacent=(a,b)=>comparable(a)&&comparable(b)&&b.id===a.id+1&&a.kind===b.kind&&a.section===b.section;
  const inputs=[],targets=[],base=new Map();
  const byId=new Map(blocks.map(b=>[b.id,b]));
  const regular=b=>{
    if(!base.has(b.id)){
      base.set(b.id,inputs.length);
      inputs.push({slot:b.id,offset:0,text:b.text,start:b.start,end:b.end,next:null});
    }
    return base.get(b.id);
  };
  let previous=null,pending=[];
  let windows=0;
  for(const b of blocks){
    if(!comparable(b)||b.n!==120)continue;
    const left=byId.get(b.id-1),right=byId.get(b.id+1);
    const source=regular(b);
    const neighbors=[];
    if(adjacent(left,b))neighbors.push(regular(left));
    if(adjacent(b,right))neighbors.push(regular(right));
    const cuts=Array.from(b.view.matchAll(wordPattern),m=>[m.index,m.index+m[0].length]);
    if(cuts.length!==120)throw Error('Word count changed in target window.');
    const rows=[];
    for(let j=0;j<4;j++){
      const start=b.start+cuts[j*30][0],end=b.start+cuts[j*30+29][1];
      const t={slot:b.id,quarter:j,start,end,source,neighbors,contexts:[]};
      targets.push(t);rows.push(t);
    }
    if(previous&&adjacent(previous,b)){
      for(let i=1;i<4;i++){
        const id=inputs.length;
        const start=pending[i].start,end=rows[i-1].end;
        const text=compact(previous.view.slice(start-previous.start)+' '+b.view.slice(0,end-b.start));
        if((text.match(wordPattern)||[]).length!==120)throw Error('Incorrect context size.');
        inputs.push({slot:previous.id,offset:i*30,text,start,end,next:b.id});
        for(let j=0;j<4;j++){
          const t=i+j>=4?rows[i+j-4]:pending[i+j];
          t.contexts.push([id,weights[j]]);
        }
      }
    }
    for(let j=0;j<4;j++)rows[j].contexts.push([source,weights[j]]);
    windows++;previous=b;pending=rows;
  }
  return {inputs,targets,windows};
}
function read(target,scores){
  const {source,neighbors,contexts}=target;
  const single=scores[source];
  const adjacent=(2*single+neighbors.reduce((a,id)=>a+scores[id],0))/(2+neighbors.length);
  let total=0,sum=0;
  for(const [index,w] of contexts){sum+=scores[index]*w;total+=w;}
  const rolling=sum/total;
  if(![rolling,single,adjacent].every(Number.isFinite))throw Error('Missing score in context.');
  return {single,adjacent,rolling};
}
module.exports={plan,read};
