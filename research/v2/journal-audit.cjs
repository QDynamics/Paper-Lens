'use strict';
const assert=require('node:assert/strict');
const {createInterface}=require('node:readline');
const {parseSource,languageView,scored}=require('../../lib/typesetting');
const {parseJournal}=require('../../lib/journal');
const {windows}=require('../../lib/signals');
const {sectionScope}=require('../../lib/section-scope');
const {compact}=require('../../lib/structure');
const {createHash}=require('node:crypto');
const hash=s=>createHash('sha256').update(s).digest('hex');
function boundaries(doc,a,b){
  return doc.sentences.filter(s=>s.end>a&&s.end<=b).map(s=>s.end);
}
function audit({id,source,a,b}){
  const early=sectionScope(parseSource(source,'auto','abstract'));
  const release=sectionScope(parseJournal(source,'auto','abstract'));
  const hits=release.layout?.journalStops||[];
  const basic={id,old:early.sentences.length,now:release.sentences.length,words:early.tokens.length,stops:hits};
  if(a!==undefined)basic.decisions=[early,release].map(doc=>boundaries(doc,a,b));
  assert.equal(basic.old-basic.now,hits.length);
  if(!hits.length)return basic;
  assert.equal(early.masked,release.masked);
  assert.equal(early.visible,release.visible);
  for(const k of ['equations','figures','refs','citations','sections','headings','labels'])
    assert.deepEqual(release[k],early[k]);
  assert.deepEqual(release.tokens.map(t=>[t.start,t.end]),early.tokens.map(t=>[t.start,t.end]));
  assert.deepEqual(release.sentences.map(s=>s.end),early.sentences.filter(s=>!hits.includes(s.end-1)).map(s=>s.end));
  for(const p of release.paragraphs)for(const i of p.sentences)assert.equal(release.sentences[i].paragraph,p.id);
  for(const s of release.sentences){
    assert.equal(release.visible.slice(s.start,s.end),s.text);
    assert.equal(compact(release.masked.slice(s.start,s.end)),s.plain);
    for(let i=s.first;i<s.first+s.n;i++)assert.equal(release.tokens[i].sentence,s.id);
    for(const c of s.clauses)assert.ok(c.start>=s.start&&c.end<=s.end&&c.start<c.end);
  }
  const raw=d=>windows(d).map(({text,start,end,n,role})=>[text,start,end,n,role]);
  assert.deepEqual(raw(early),raw(release));
  const measure=doc=>scored(languageView(doc,source),source,null,{profile:'abstract'})
    .map(b=>[b.start,b.end,b.text,b.raw,b.rank,b.engine,b.check]);
  const expected=measure(early);
  assert.deepEqual(measure(release),expected);
  basic.inputs=expected.length;
  basic.scores=hash(JSON.stringify(expected));
  return basic;
}
(async()=>{
  for await(const line of createInterface({input:process.stdin,crlfDelay:Infinity})){
    console.log(JSON.stringify(audit(JSON.parse(line))));
  }
})().catch(e=>{console.error(e);process.exitCode=1;});
