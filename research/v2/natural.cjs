'use strict';
// Run both the production two-draft page and the direct single-document
// analyzer. Keep raw text in memory. Write only numeric or hashed projections.
const assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const {createInterface}=require('node:readline');
const {align,scan,csv,locate}=require('../../ui/draft-changes');
const {readText}=require('../../ui/overlap-core');
const {analyze}=require('../../lib/manuscript');
const {inspect}=require('../../lib/abstract-scan');
const {states,reasons}=require('../../scripts/change-csv.cjs');
const hash=v=>createHash('sha256').update(v).digest('hex');
function direct(s){
  const d=readText(s,'plain','auto'),blocks=inspect(analyze(s,'plain').blocks);
  const windows=blocks.map(b=>[b.first,b.first+b.n,b.kind,b.role,b.engine??null,b.ref,
    b.raw??null,b.check?.threshold??null,hash(b.text)]);
  return {words:d.tokens.map(t=>[t.start,t.end,t.p]),windows};
}
const eligible=(doc,k)=>doc.words.some((t,i,a)=>i>=k-1&&a[i-k+1][2]===t[2]);
async function trial(texts,k,docs){
  let r;
  try{r=await scan({texts:[texts[0],'',texts[1]],format:'plain',length:k});}
  catch(e){
    if(docs.some(d=>!eligible(d,k))&&/一段达到选定词数/.test(e.message))return null;
    throw e;
  }
  assert.ok(docs.every(d=>eligible(d,k)));
  const {a,c,view:v}=r;
  assert.deepEqual([a.source,c.source],texts);
  assert.deepEqual(v.oldWords,docs[0].words);
  assert.deepEqual(v.words,docs[1].words);
  const reverse=align(c,a,k);
  assert.equal(v.matched,reverse.matched);
  for(const [j,i] of v.old.entries()){
    if(i<0)continue;
    assert.equal(reverse.old[i],j);
    const pos=locate(r,j);
    const x=pos.old,y=pos.current;
    assert.deepEqual([x.start,x.end],v.oldWords[i].slice(0,2));
    assert.deepEqual([y.start,y.end],v.words[j].slice(0,2));
    assert.equal(texts[0].slice(x.start,x.end),texts[1].slice(y.start,y.end));
  }
  const data=csv(v);
  const table=data.trimEnd().split('\r\n').slice(1);
  assert.equal(table.length,v.ranges.length);
  const spans=table.map((row,idx)=>{
    const a=row.split(','),start=+a[2],end=+a[3],i=a[6]===''?-1:+a[6];
    const state=states.indexOf(a[9]),reason=reasons.indexOf(a[10]);
    assert.deepEqual([+a[0],+a[1]],[v.words[start][0],v.words[end-1][1]]);
    if(i>=0){
      assert.deepEqual([+a[4],+a[5]],[v.oldWords[i][0],v.oldWords[i+end-start-1][1]]);
      assert.equal(texts[0].slice(+a[4],+a[5]),texts[1].slice(+a[0],+a[1]));
    }
    assert.equal(+a[8],k);
    assert.equal(v.ranges[idx].first,start);
    for(let j=start;j<end;j++){
      assert.equal(v.labels[j],state);assert.equal(v.why[j],reason);
      assert.equal(v.old[j],i<0?-1:i+j-start);
      assert.equal(v.windows[j],a[11]===''?-1:+a[11]);
      if(i>=0)assert.equal(v.oldWindows[i+j-start],a[16]===''?-1:+a[16]);
    }
    return [start,end,i,state,reason];
  });
  return {spans,csv:hash(data),counts:v.counts,totals:v.totals};
}
(async()=>{
  let count=0;
  for await(const line of createInterface({input:process.stdin,crlfDelay:Infinity})){
    const texts=JSON.parse(line);
    const docs=texts.map(direct),trials=[];
    for(const k of [6,10,18])trials.push(await trial(texts,k,docs));
    process.stdout.write(JSON.stringify({docs,trials})+'\n');
    if(++count%25===0)console.error('Validated tables in',count,'pairs');
  }
})().catch(e=>{console.error(e.stack);process.exitCode=1;});
