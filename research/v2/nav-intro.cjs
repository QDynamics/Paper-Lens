'use strict';
// The reader receives plain prose, without the manual labels. Only the
// separate gold segmentation branch knows the sentence boundaries.
const assert=require('node:assert/strict');
const {createInterface}=require('node:readline');
const {analyze}=require('../../lib/manuscript');
const {roles,questions}=require('../../lib/science');
const {reading}=require('../../lib/reading');
const {quantities}=require('../../lib/quantities');
const {rank}=require('../../lib/purpose');
function compare(lines,masked,standard){
  const q=standard||reading(lines,questions.introduction,masked);
  const resolve=ids=>ids.slice(0,3).map(id=>lines.findIndex(s=>s.id===id));
  const ranking={reader:{prior:resolve(q.find(x=>x.role==='Prior work').ids),purpose:resolve(q.find(x=>x.role==='Contribution').ids)}};
  for(const method of ['explicit','context','late','strict','anchored']){
    const set=rank(lines,method);
    ranking[method]={};
    for(const [key,items] of Object.entries(set)){
      ranking[method][key]=resolve(items.map(v=>v.id));
      for(const x of items){
        const s=lines.find(s=>s.id===x.id);
        assert(x.cue.start>=s.start&&x.cue.end<=s.end&&x.cue.end>x.cue.start);
      }
    }
  }
  for(const x of Object.values(ranking))for(const y of Object.values(x))assert(y.every(i=>i>=0&&i<lines.length));
  return {ranges:lines.map(s=>[s.start,s.end]),ranking};
}
function inspect({text,marks}){
  const scan=analyze(text,'plain',{profile:'introduction'}),doc=scan.doc;
  const map=scan.checks.map.find(v=>v.kind==='introduction');
  assert(map);
  const actual=doc.sentences.filter(s=>s.section===map.section);
  const app=compare(actual,doc.masked,map.questions);
  const standard=marks.map(([start,end],id)=>{
    const inside=x=>x.start>=start&&x.end<=end;
    const s={id,start,end,text:doc.visible.slice(start,end),plain:doc.masked.slice(start,end).replace(/\s+/g,' ').trim(),
      kind:'introduction',conditions:doc.sentences.flatMap(x=>x.conditions).filter(inside),
      refs:doc.refs.filter(inside),citations:doc.citations.filter(inside)};
    s.quantities=quantities(s.text,start);s.roles=roles(s);
    return s;
  });
  return {gold:compare(standard,doc.masked),app};
}
async function run(){
  for await(const line of createInterface({input:process.stdin,crlfDelay:Infinity}))
    console.log(JSON.stringify(inspect(JSON.parse(line))));
}
run().catch(e=>{console.error(e);process.exitCode=1;});
