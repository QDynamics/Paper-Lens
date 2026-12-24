'use strict';
// Directly run the same length display helper as the desktop panel on each
// real prefix. No source text goes to stdout or to a detector in this replay.
const assert=require('node:assert/strict');
const {createInterface}=require('node:readline');
const {createHash}=require('node:crypto');
const {analyze}=require('../../lib/manuscript');
const {inspect}=require('../../lib/abstract-scan');
const {lengthGuide,pairNumbers}=require('../../ui/length-guide');
const hash=t=>createHash('sha256').update(t).digest('hex');
function replay(source,profile,v){
  const text=source.slice(0,v.end);
  assert.equal(hash(text),v.digest);
  const doc=analyze(text,'auto',{profile,domain:'physics'});
  assert.equal(doc.doc.tokens.length,v.n);
  assert.deepEqual(doc.blocks.map(b=>hash(b.text)),v.spans.map(b=>b.hash));
  assert.deepEqual(doc.blocks.map(b=>b.raw),v.spans.map(b=>b.raw));
  const rows=[];
  for(const method of ['quick',...Object.keys(v.scores||{})]){
    const extra=v.scores?.[method]||null;
    for(const budget of ['p05','p01']){
      const settings={domain:'physics',budget};
      const blocks=inspect(doc.blocks,extra,settings);
      for(const b of blocks){if(b.check)Object.freeze(b.check);Object.freeze(b);}
      const g=lengthGuide(Object.freeze(blocks),settings);
      if(blocks.length>1)assert.deepEqual(lengthGuide(blocks,settings,1),g);
      const codes=blocks.map(b=>b.check?Number(b.check.above):null);
      const tests=(g?.rows||[]).map(r=>{
        const [x,y]=pairNumbers(r.raw,r.cutoff).map(Number);
        assert.equal(Math.sign(x-y),Math.sign(r.raw-r.cutoff));
        return [r.raw,r.cutoff,r.above,r.active,r.role];
      });
      rows.push([g?.type||null,codes,tests,g?.changed??null]);
    }
  }
  return rows;
}
(async()=>{
  let done=0;
  for await(const line of createInterface({input:process.stdin,crlfDelay:Infinity})){
    const {source,profile,values}=JSON.parse(line);
    for(const v of values)process.stdout.write(JSON.stringify(replay(source,profile,v))+'\n');
    if(++done%1000===0)console.error('Checked display in',done,'sections');
  }
})().catch(e=>{console.error(e.stack);process.exitCode=1;});
