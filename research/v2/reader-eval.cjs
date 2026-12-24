'use strict';
const strict=process.argv.includes('--strict');
const fresh=process.argv.includes('--fresh');
const instrument=process.argv.includes('--instrument');
const candidate=process.argv.includes('--candidate');
const trial=process.argv.includes('--trial');
if(instrument&&trial)throw Error('No trials on reserved excerpts');
const tag=instrument?'instrument':fresh?'fresh':strict?'strict':'broad';
const prefix=instrument?'./measurement/':'./';
const labels=require(prefix+'reading-'+(instrument?'instrument-':fresh?'fresh-':strict?'strict-':'')+'labels.json');
const ranges=require(prefix+'reading-'+tag+'-ranges.json');
const {structure}=require('../../lib/structure');
const {src,excerpt}=require('./reader.cjs');
const {science,questions}=require('../../lib/science');
const historic=require('./reading-history.cjs');
const live=require('../../lib/reading');
const pointers={total:0,short:0,sentence:0,wrong:0};
const {writeFileSync}=require('node:fs');
const path=require('node:path');
const assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const hash=t=>createHash('sha256').update(t).digest('hex');
if(instrument){
  const read=f=>require('node:fs').readFileSync(path.join(__dirname,'measurement',f));
  const provenance=JSON.parse(read('reading-lock.json'));
  assert.equal(provenance.labels,hash(read('reading-instrument-labels.json')));
  assert.equal(provenance.candidate,hash(read('reading-methods.json')));
}
const rows=[];
assert.equal(src.length,labels.length);
assert.equal(src.length,ranges.length);
for(const [i,r] of src.entries()){
 assert.equal(hash(r.text),r.digest);
 const label=labels[i];
 assert.equal(label.paper,r.paper);
 assert.equal(label.role,r.role);
 const bound=ranges[i];
 assert.equal(bound.paper,r.paper);assert.equal(bound.role,r.role);assert.equal(bound.digest,r.digest);
 const doc=structure(r.text.slice(0,bound.spans.at(-1)[1]),'plain',r.role);
 const mapping=doc.sentences.map(s=>{
   const overlaps=bound.spans.map(([lo,hi])=>Math.max(0,Math.min(s.end,hi)-Math.max(s.start,lo)));
   const best=Math.max(...overlaps);
   return best?overlaps.indexOf(best)+1:0;
 });
 const checks=science(doc);
 const cur=checks.map[0],kind=cur?.kind;
 assert.ok(cur&&kind);
 const lines=doc.sections[cur.section].paragraphs.flatMap(id=>doc.paragraphs[id].sentences.map(idx=>doc.sentences[idx]));
 const answers=candidate?(live.candidate||live.reading)(lines,questions[kind],doc.masked):historic.reading(lines,questions[kind]);
 assert.deepEqual(Object.keys(label.answers).sort(),questions[kind].map(k=>k[0]).sort());
 for(const [question,gold] of Object.entries(label.answers)){
   for(const k of gold)assert.ok(k>=1&&k<=bound.spans.length);
   const q=answers.find(x=>x.role===question);
   if(candidate)for(const [j,id] of q.ids.slice(0,3).entries()){
     const d=q.clues?.[j],s=doc.sentences[id];
     pointers.total++;
     if(!d||d.sentence!==id||d.start<s.start||d.end>s.end||d.start>=d.end||!d.reason){pointers.wrong++;continue;}
     if(d.focus==='cue')pointers.short++;
     else pointers.sentence++;
   }
   const found=[...new Set((q?.ids||[]).map(i=>mapping[i]).filter(Boolean))];
   rows.push({paper:r.paper,role:r.role,question,gold,found,digest:r.digest,
     hit:gold.includes(found[0]),top3:found.slice(0,3).some(n=>gold.includes(n)),empty:!found.length});
 }
}
const summary=group=>{
 const pos=group.filter(v=>v.gold.length);
 const neg=group.filter(v=>!v.gold.length);
 return {questions:group.length,answerable:pos.length,first:pos.filter(v=>v.hit).length,top3:pos.filter(v=>v.top3).length,
    absent:neg.length,abstained:neg.filter(v=>v.empty).length,falseLinks:neg.filter(v=>!v.empty).length};
};
const by=key=>Object.fromEntries([...new Set(rows.map(v=>v[key]))].map(k=>[k,summary(rows.filter(v=>v[key]===k))]));
const report={overall:summary(rows),role:by('role'),question:by('question'),rows};
if(candidate)report.pointers=pointers;
console.log(JSON.stringify({tag,candidate,overall:report.overall,roles:report.role,mechanism:report.question.Mechanism,pointers}));
if(trial){
  // Trial output is only available for the three development groups.
  const old=require('./results/reading-'+tag+'-release.json').rows;
  for(const [i,v] of rows.entries()){
    const b=old[i];
    if(b.hit!==v.hit||!v.gold.length&&b.empty!==v.empty)
      console.log((v.hit||!v.gold.length&&v.empty)?'+':'-',v.paper,v.role,v.question,v.gold.join(','),b.found[0]||'_',v.found[0]||'_');
  }
  process.exit(0);
}
// Keep the pre-quantity-review runs as independent historical observations.
const file=path.join(__dirname,instrument?'measurement':'results','reading-'+tag+(candidate?'-candidate':'-release')+'.json');
const fs=require('node:fs');
if(process.argv.includes('--check')||fs.existsSync(file))assert.deepEqual(JSON.parse(fs.readFileSync(file,'utf8')),report);
else writeFileSync(file,JSON.stringify(report,null,2)+'\n',{flag:'wx'});
