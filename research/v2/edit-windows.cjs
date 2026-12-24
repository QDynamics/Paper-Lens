'use strict';
// Freeze current-draft windows and two independent notions of edit extent.
const assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const {createInterface}=require('node:readline');
const {compareDrafts}=require('../../lib/revision');
const {revisionScope}=require('../../lib/revision-scope');
const {structure,compact}=require('../../lib/structure');
const {score,reference}=require('../../lib/signals');
const {compute}=require('./revision-language.cjs');
const sha=s=>createHash('sha256').update(s).digest('hex');
const total=a=>a.reduce((acc,v)=>acc+Number(v),0);
const overlaps=(x,y)=>x.start<y.end&&x.end>y.start;
const tokens=(d,range)=>d.tokens.filter(t=>overlaps(t,range)).map(t=>d.visible.slice(t.start,t.end).toLowerCase());
function additions(old,after,preferInsert){
  const table=Array.from({length:old.length+1},()=>new Uint16Array(after.length+1));
  for(let i=old.length-1;i>=0;i--)for(let j=after.length-1;j>=0;j--){
    table[i][j]=old[i]===after[j]?1+table[i+1][j+1]:Math.max(table[i+1][j],table[i][j+1]);
  }
  const mask=after.map(()=>false);
  for(let i=0,j=0;j<after.length;){
    if(i<old.length&&after[j]===old[i]){i++;j++;}
    else if(i<old.length&&table[i+1][j]+(preferInsert?0:.5)>table[i][j+1])i++;
    else mask[j++]=true;
  }
  return mask;
}
function compareMask(marked,gold){
  assert.equal(marked.length,gold.length);
  return [total(gold),total(marked),total(gold.map((x,i)=>x&&marked[i])),marked.length];
}
function location(original,current,slot,target){
  // Only the revision algorithm sees the two manuscripts. Both algorithms
  // run before any injected edit positions are used to evaluate the result.
  const start=performance.now();
  const events=compareDrafts(original,current);
  const second=performance.now();
  const scope=revisionScope(current,events);
  const end=performance.now();
  const map=regions=>current.tokens.map(w=>regions.some(r=>overlaps(w,r)));
  const word=map(events.events.flatMap(e=>e.changes)),sentence=map(scope.items);
  assert.equal(total(word),scope.changed);assert.equal(total(sentence),scope.review);
  const earlier=tokens(original,slot),now=tokens(current,target);
  const new1=additions(earlier,now,true),new2=additions(earlier,now,false);
  const covered=map([target]);
  const ingest=a=>{
    let i=0;
    const flags=covered.map(x=>x&&a[i++]);
    assert.equal(i,a.length);
    return flags;
  };
  const gold={operation:covered,added:ingest(new1),ties:ingest(new2)};
  const measures=Object.fromEntries(Object.entries(gold).map(([metric,g])=>[metric,
    {word:compareMask(word,g),sentence:compareMask(sentence,g)}]));
  const relevant=events.events.filter(e=>e.sentence!=null&&overlaps(e,target));
  const retrieved=relevant.filter(e=>e.type==='revised'&&e.oldId>=slot.sentence&&e.oldId<slot.sentence+slot.count);
  const edited=events.events.filter(e=>e.type==='revised');
  const exact=edited.length===1&&edited[0].oldId===slot.sentence&&slot.count===1&&
      edited[0].start===target.start&&edited[0].end===target.end;
  return {measures,counts:events.counts,spanWords:total(covered),oldWords:earlier.length,
     retained:total(covered)-total(new1),differentTies:new1.some((v,k)=>v!==new2[k]),
     matched:retrieved.length,alignedAsOne:exact,unmatched:scope.unaligned,
     timing:[second-start,end-second]};
}
function panel(d,role,m,arm,paper){
  const id=paper+'-'+role+'-'+arm;
  const n=d.tokens.length;
  const blocks=score(d);
  const cover=(k,g)=>total(d.tokens.slice(k.first,k.first+k.n).map(w=>!!m&&overlaps(w,m)&&g));
  const app={words:n,windows:blocks.length,analyzed:total(blocks.map(b=>b.check?b.n:0)),
    firstN:blocks[0]?.n||0,firstRole:blocks[0]?.role||null};
  for(const b of ['p05','p01']){
    const flags=blocks.filter(k=>k.check&&reference(k.raw,k.ref,k.engine,b,k.role)?.above);
    app[b]={alerts:flags.length,words:total(flags.map(k=>k.n)),inside:total(flags.map(k=>cover(k,true)))};
  }
  const base={id,paper,role,arm,app,source:sha(d.visible)};
  if(role==='abstract'){
    if(blocks.length!==1||blocks[0].ref!=='abstract'||!blocks[0].check)return {...base,skip:'abstract length or language'};
  }else if(n<120)return {...base,skip:'fewer than 120 words'};
  const count=role==='abstract'?n:120;
  const text=role==='abstract'?blocks[0].text:compact(d.masked.slice(d.tokens[0].start,d.tokens[119].end));
  const letters=text.match(/\p{L}/gu)||[];
  if(!letters.length||(text.match(/[a-z]/gi)||[]).length/letters.length<.85)return {...base,skip:'language'};
  return {...base,n:count,text,hash:sha(text),inside:total(d.tokens.slice(0,count).map(t=>!!m&&overlaps(t,m)))};
}
function run(row){
  const {slot,before,edit,role,paper}=row;
  const original=before.slice(slot.start,slot.end);
  assert.equal(sha(original),slot.fragment);assert.equal(sha(before),slot.whole);
  assert.ok(edit&&edit.trim()===edit&&!/[\r\n]/.test(edit));
  const after=before.slice(0,slot.start)+edit+before.slice(slot.end);
  const target={start:slot.start,end:slot.start+edit.length};
  const parse=s=>structure(s,'plain',role==='figure'?'results':role);
  const x=parse(before),y=parse(after);
  assert.equal(x.tokens.length,slot.n);
  const contrast=compute(original,edit);
  const readings=location(x,y,slot,target);
  return {paper,role,op:slot.op,contrast,readings,target,windows:
    [panel(x,role,null,'original',paper),panel(y,role,target,'edited',paper)]};
}
(async()=>{
  for await(const line of createInterface({input:process.stdin,crlfDelay:Infinity}))
    console.log(JSON.stringify(run(JSON.parse(line))));
})().catch(e=>{console.error(e);process.exitCode=1;});
