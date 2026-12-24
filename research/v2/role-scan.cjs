'use strict';
const {createInterface}=require('node:readline');
const {structure}=require('../../lib/structure');
const {roles}=require('../../lib/science');
const {quantities}=require('../../lib/quantities');
const {extract,profile,cues,decode}=require('../../lib/discourse');
const keys=['count','edges','positions','bins','cues','words'];
const zeros=()=>[0,0,0,0,0];
const stats={count:zeros(),edges:zeros().map(zeros),positions:{},bins:{},cues:{},words:Object.create(null)};
const hist=(a,k,y)=>{if(!Object.hasOwn(a,k))a[k]=zeros();a[k][y]++;};
function count(seq,labels){
  if(labels.length!==seq.length)throw Error('training length');
  for(const [i,x] of seq.entries()){
    const y=labels[i];
    stats.count[y]++;
    if(i)stats.edges[labels[i-1]][y]++;
    hist(stats.positions,x.pos,y);
    hist(stats.bins,x.pos+'-'+x.rule,y);
    for(const key of x.manual)hist(stats.cues,key,y);
    for(const key of x.features.keys())hist(stats.words,key,y);
  }
}
function points(doc,ranges){
  return ranges.map(([start,end],i)=>{
    const text=doc.visible.slice(start,end);
    const raw={start,end,kind:'abstract',text,citations:doc.citations.filter(r=>r.start<end&&r.end>start),
      refs:doc.refs.filter(r=>r.start<end&&r.end>start),quantities:quantities(text,start)};
    return extract(doc.masked.slice(start,end),start,roles(raw),i,ranges.length);
  });
}
function trial(seq,ref,info){
  const rows=seq.map(x=>cues(x,ref));
  const results={};
  for(const base of ['rule','position','fallback','grouped'])results[base]=rows.map(r=>r[base]);
  for(const [name,settings] of Object.entries(info.runs)){
    const table=decode(rows,settings,ref);
    results[name]=table.map(t=>t.choice);
    if(name===info.primary){
      results.margin=table.map(t=>Math.round(t.margin*10000));
      results.second=table.map(t=>t.other);
      results.anchor=table.map(t=>t.clue?[t.clue.start,t.clue.end]:null);
    }
  }
  return results;
}
(async()=>{
  let request,ref;
  for await(const raw of createInterface({input:process.stdin,crlfDelay:Infinity})){
    const obj=JSON.parse(raw);
    if(!request){request=obj;if(obj.stats)ref=profile(obj.stats);continue;}
    const doc=structure(obj.full,'plain','abstract');
    const given=points(doc,obj.ranges);
    if(request.fit){count(given,obj.labels);continue;}
    if(obj.labels)throw Error('No held-out labels in prediction');
    const annotated=trial(given,ref,request);
    const ranges=doc.sentences.map(s=>[s.start,s.end]);
    const actual=request.actual?trial(points(doc,ranges),ref,request):undefined;
    console.log(JSON.stringify({annotated,ranges,actual}));
  }
  if(request.fit){
    // Select by count only. Keep ordinary words and two-word phrases occurring
    // in multiple examples. Never export individual sentences.
    const shortlist=Object.entries(stats.words).filter(([k,v])=>v.reduce((a,b)=>a+b)>=12)
      .sort((a,b)=>a[0]<b[0]?-1:1);
    stats.words=Object.fromEntries(shortlist);
    console.log(JSON.stringify(Object.fromEntries(keys.map(k=>[k,stats[k]]))));
  }
})().catch(e=>{console.error(e);process.exitCode=1;});
