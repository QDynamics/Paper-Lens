'use strict';
// Verify warning coordinates, unique count and unchanged score/position CSV.
const assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const {createInterface}=require('node:readline');
const {scan,csv}=require('../../ui/draft-changes');
const {readText}=require('../../ui/overlap-core');
const {cautions}=require('../../ui/ambiguity');
const hash=x=>createHash('sha256').update(x).digest('hex');
const fragment=(s,x)=>s.slice(x.start,x.end);

async function verify(texts,docs,k){
  let q;
  try{q=await scan({texts:[texts[0],'',texts[1]],format:'plain',length:k});}
  catch(e){
    if(docs.some(d=>!d.words.some((t,i,a)=>i>=k-1&&t[2]===a[i-k+1][2]))&&/一段达到选定词数/.test(e.message))return null;
    throw e;
  }
  const {a,c,view:v}=q;
  const before=hash(csv(v));
  const notes=cautions(q);
  const counts=[0,0,0];
  for(let j=0;j<c.tokens.length;j++){
    const i=v.old[j],value=notes.codes[j],extra=notes.detail(j);
    if(!value){assert.equal(extra,null);continue;}
    assert(i>=0&&value<4);counts[2]++;
    if(value&1){
      assert.notEqual(fragment(a.source,extra.surface[0]),fragment(c.source,extra.surface[1]));
      for(const [idx,t] of [a.tokens[i],c.tokens[j]].entries()){
        const s=extra.surface[idx];assert(s.start<=t.start&&t.end<=s.end);
      }
      counts[0]++;
    }else assert.equal(extra.surface,null);
    assert.equal(extra.other.some(Boolean),!!(value&2));
    if(value&2){
      counts[1]++;
      for(const [side,alt] of extra.other.entries()){
        if(!alt)continue;
        const [old,now,p1,p2]=side?[c,a,j,i]:[a,c,i,j];
        assert.notEqual(alt.target.first,p1);
        const h=p2-(alt.target.first-alt.span.first);
        assert.equal(alt.span.after-alt.span.first,6);
        assert.equal(fragment(old.source,alt.span),now.source.slice(now.tokens[h].start,now.tokens[h+5].end));
        assert.equal(fragment(old.source,alt.target),now.tokens[p2].word);
        assert(alt.context.start<=alt.target.start&&alt.target.end<=alt.context.end);
      }
    }
  }
  assert.deepEqual(counts,notes.counts);
  assert.equal(before,hash(csv(v)));
  return {counts,csv:before,old:Array.from(v.old),codes:Array.from(notes.codes),states:Array.from(v.labels)};
}

(async()=>{
  let n=0;
  for await(const line of createInterface({input:process.stdin,crlfDelay:Infinity})){
    const texts=JSON.parse(line);
    const docs=texts.map(t=>({words:readText(t,'plain','auto').tokens.map(x=>[x.start,x.end,x.p]),windows:[]}));
    const trials=[];
    for(const k of [6,10,18])trials.push(await verify(texts,docs,k));
    process.stdout.write(JSON.stringify({docs,trials})+'\n');
    if(++n%50===0)console.error('Validated warnings for',n,'pairs');
  }
})().catch(e=>{console.error(e.stack);process.exitCode=1;});
