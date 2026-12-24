'use strict';
// The Python caller receives offsets and labels, never a second copy of the text.
const assert=require('node:assert/strict');
const {createInterface}=require('node:readline');
const {createHash}=require('node:crypto');
const {lengths,readText,join,findPhrase}=require('../../ui/overlap-core');
const {once}=require('node:events');
const fingerprint=s=>createHash('sha256').update(s).digest('hex');
function compare(input){
  const docs=input.map(q=>{
    assert.equal(fingerprint(q.text),q.digest);
    const d=readText(q.text,'auto','introduction');
    assert.equal(q.tokens,d.tokens.length);
    return d;
  });
  const indices=docs.map(d=>d.tokens.map(t=>[t.start,t.end,t.p]));
  const checks={};
  for(const k of lengths){
    const result=join(...docs,k);
    const info={masks:result.labels.join(''),counts:result.counts,valid:result.valid,
      isolated:result.isolated,witnesses:0,repeated:0,otherGaps:0};
    for(const [side,version] of docs.slice(0,2).entries()){
      for(let j=0;j<result.labels.length;j++){
        const w=findPhrase(result,j,side);
        assert.equal(!!w,!!(result.labels[j]&(1<<side)));
        if(!w)continue;
        assert(w.target.first<=j&&w.target.after>j&&w.original.first<=w.sourceWord&&w.original.after>w.sourceWord);
        for(let i=0;i<k;i++){
          const left=docs[2].tokens[w.target.first+i],right=version.tokens[w.original.first+i];
          assert.equal(left.word,right.word);
          assert.equal(left.p,docs[2].tokens[j].p);
          assert.equal(right.p,version.tokens[w.sourceWord].p);
        }
        info.witnesses++;
        if(w.count>1)info.repeated++;
        if(w.gaps.some(t=>!t.whitespace))info.otherGaps++;
      }
    }
    checks[k]=info;
  }
  return {indices,checks};
}
(async()=>{
  let n=0;
  for await(const line of createInterface({input:process.stdin,crlfDelay:Infinity})){
    const {paper,items}=JSON.parse(line);
    const out=compare(items);
    if(!process.stdout.write(JSON.stringify({paper,...out})+'\n'))await once(process.stdout,'drain');
    if(++n%500===0)console.error('Compared',n,'triples');
  }
})().catch(e=>{console.error(e.stack);process.exitCode=1;});
