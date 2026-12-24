'use strict';
// Apply exactly the same parser and version actions as the local application.
// Alignment labels are consulted only after building both predicted masks.
const {createInterface}=require('node:readline');
const {structure}=require('../../lib/structure');
const {compareDrafts}=require('../../lib/revision');
const {revisionScope}=require('../../lib/revision-scope');
const assert=require('node:assert/strict');

function manuscript(sentences){
  let source='',last;
  const ranges=sentences.map(([paragraph,text])=>{
    if(source.length)source+=last===paragraph?' ':'\n\n';
    const start=source.length;
    source+=text;
    last=paragraph;
    return {start,end:source.length};
  });
  return {doc:structure(source,'plain'),ranges};
}
function mask(tokens,spans){
  const list=spans.slice().sort((x,y)=>x.start-y.start);
  let i=0;
  return tokens.map(t=>{
    while(i<list.length&&list[i].end<=t.start)i++;
    return Number(i<list.length&&list[i].start<t.end);
  });
}
const normalize=s=>s.replace(/\s+/g,' ').trim();
const sum=a=>a.reduce((n,v)=>n+v,0);
function analyze(r){
  const old=manuscript(r.a),current=manuscript(r.b);
  const edits=compareDrafts(old.doc,current.doc);
  const areas=revisionScope(current.doc,edits);
  const words=current.doc.tokens;
  const plain=mask(words,edits.events.flatMap(e=>e.changes)),whole=mask(words,areas.items);
  assert.equal(sum(plain),areas.changed);
  assert.equal(sum(whole),areas.review);
  const links=r.b.map(()=>[]),from=r.a.map(()=>new Set());
  for(const [a,b,kind] of r.links){
    links[b].push([a,kind]);
    from[a].add(b);
  }
  const tags=links.map((edges,i)=>{
    if(!edges.length)return {category:'unknown'};
    const retained=edges.some(([a])=>normalize(r.a[a][1])===normalize(r.b[i][1]));
    const human=edges.some(([a,k])=>k===2);
    const identical=edges.some(([a,k])=>k===0);
    const complex=edges.length>1||edges.some(([a])=>from[a].size>1);
    const category=retained?'kept':human?'manual':'other';
    return {category,primary:retained?identical:human,gold:!retained,complex};
  });
  const result={};
  for(const name of ['primary','all','direct','complex','manual','other','kept','near','away','unknown'])
    result[name]=[0,0,0,0,0,0,0];
  let w=0;
  for(const [i,range] of current.ranges.entries()){
    const tag=tags[i];
    const take=[tag.category];
    if(tag.category!=='unknown'){
      take.push('all',tag.complex?'complex':'direct');
      if(tag.primary)take.push('primary');
      if(!tag.gold)take.push([i-1,i+1].some(j=>tags[j]?.gold)?'near':'away');
    }
    let total=0,x=0,y=0;
    while(w<words.length&&words[w].start<range.end){
      assert.ok(words[w].start>=range.start&&words[w].end<=range.end);
      x+=plain[w];y+=whole[w];total++;w++;
    }
    for(const name of take){
      const count=result[name];
      count[0]+=tag.gold?total:0;
      count[1]+=x;count[2]+=tag.gold?x:0;count[3]+=y;
      count[4]+=tag.gold?y:0;count[5]+=total;count[6]++;
    }
  }
  assert.equal(w,words.length);
  return {paper:r.paper,version:r.version,result};
}
(async()=>{
  for await(const l of createInterface({input:process.stdin,crlfDelay:Infinity}))
    console.log(JSON.stringify(analyze(JSON.parse(l))));
})().catch(e=>{console.error(e);process.exitCode=1;});
