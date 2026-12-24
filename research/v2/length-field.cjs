'use strict';
// Compare the historical extraction with the exact text of the shipping application.
// Output goes only to the local staging folder. Do not change either input to make it agree.
const {createInterface}=require('node:readline');
const {createHash}=require('node:crypto');
const {make}=require('./field-windows.cjs');
const {analyze}=require('../../lib/manuscript');
const assert=require('node:assert/strict');
const sha=x=>createHash('sha256').update(x).digest('hex');
(async()=>{
  for await(const line of createInterface({input:process.stdin,crlfDelay:Infinity})){
    const {raw,paper}=JSON.parse(line);
    const panels=make(raw,false);
    for(const [k,v] of Object.entries(panels)){
      if(v.skip)continue;
      const release=analyze(raw[k].replace(/\r\n?/g,'\n'),'auto',{profile:'abstract'});
      assert.equal(release.blocks.length,1);
      const now=release.blocks[0];
      assert.ok(now.ref==='abstract'&&now.n===v.n&&now.eligible&&!now.unmatched);
      if(now.text===v.text)continue;
      // Inspect every individual difference. Failure on anything except these
      // reported punctuation-space moves, even if the word sequences agree.
      const spaces=[];
      let a=0,b=0;
      while(a<v.text.length){
        if(v.text[a]!==now.text[b]){
          assert.equal(v.text[a],' ');
          assert.ok(/[.,;:!?]/.test(now.text[b]||''));
          spaces.push(a++);
        }else{a++;b++;}
      }
      assert.equal(b,now.text.length);
      assert.equal(spaces.length,now.typeset);
      assert.equal(spaces.length,release.doc.layout.punctuation);
      v.release={text:now.text,hash:sha(now.text),spaces};
    }
    process.stdout.write(JSON.stringify({paper,panels})+'\n');
  }
})().catch(e=>{console.error(e.message,e.stack);process.exitCode=1;});
