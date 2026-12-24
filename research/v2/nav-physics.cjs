'use strict';
// Collect the text for manual judgments without loading the proposed method.
const {createInterface}=require('node:readline');
const {parseSource}=require('../../lib/typesetting');
const {sectionScope}=require('../../lib/section-scope');
const assert=require('node:assert/strict');
const shape=s=>({start:s.start,end:s.end});
function collect(text){
  const d=sectionScope(parseSource(text,'auto'));
  const rows=[];
  for(const p of d.paragraphs){
    if(['caption','references','abstract','proof'].includes(p.kind)||d.sections[p.section].proof)continue;
    const lines=p.sentences.map(i=>d.sentences[i]);
    const refs=lines.flatMap(s=>s.refs.filter(r=>r.kind==='figure'));
    if(refs.length!==1||!refs[0].number||!/^\d+$/.test(refs[0].number))continue;
    const ref=refs[0];
    const i=lines.findIndex(s=>s.refs.includes(ref)),a=lines[i],b=lines[i+1];
    if(i<0||!b||a.n<6||b.n<6||a.n+b.n>92||a.end-a.start+b.end-b.start>825)continue;
    rows.push({claim:shape(a),next:shape(b),number:ref.number,panel:ref.panel,at:shape(ref),sentence:a.id});
  }
  return rows;
}
function inspect(text,pick,style){
  const {index,links}=require('../../lib/figure-spans');
  const d=sectionScope(parseSource(text,'auto'));
  const found=links(index(d),style).find(x=>x.sentence===pick.sentence+1);
  assert.deepEqual(shape(d.sentences[pick.sentence+1]),pick.next);
  if(!found)return {links:[]};
  assert.equal(found.anchor,pick.sentence);
  const answers=[...new Set(found.refs.map(r=>r.number+r.panel))];
  return {links:answers,loc:found.refs.map(r=>r.at)};
}
async function run(){
  for await(const line of createInterface({input:process.stdin,crlfDelay:Infinity})){
    const {text,pick,style}=JSON.parse(line);
    console.log(JSON.stringify(pick?inspect(text,pick,style):collect(text)));
  }
}
if(require.main===module)run().catch(e=>{console.error(e);process.exitCode=1;});
