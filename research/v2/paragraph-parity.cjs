'use strict';
// Use shipped parsing, index mapping and output code with the published
// raw classifier rows. Source prose is process-local and never printed.
const {createInterface}=require('node:readline');
const crypto=require('node:crypto');
const assert=require('node:assert/strict');
const {structure}=require('../../lib/structure');
const {sectionScope}=require('../../lib/section-scope');
const {windows}=require('../../lib/signals');
const {layout}=require('../../lib/abstract-scan');
const {adapters}=require('../../lib/adapters');
const {prepareParagraphs,paragraphView}=require('../../lib/paragraph-scan');
const ref=require('../../lib/references/paragraphs.json');
const hash=t=>crypto.createHash('sha256').update(t).digest('hex');
async function run(){
  let n=0,clipped=0,slots=0,tests=0;
  for await(const line of createInterface({input:process.stdin,crlfDelay:Infinity})){
    const {id,text,parts}=JSON.parse(line);
    const doc=sectionScope(structure(text,'auto','auto'));
    const sources=prepareParagraphs(doc);
    assert.equal(sources.length,1,id);
    const plan=layout(windows(doc),false,sources);
    const link=plan.paragraphs[0];
    assert.equal(link.p.skip,undefined,id);
    const idx=[link.whole,...link.parts];
    assert.deepEqual(idx.map(i=>hash(plan.texts[i])),parts.map(p=>p.hash),id);
    const by=new Map(parts.map(p=>[p.hash,p.signal]));
    const extra={schema:'paper-lens-scores/2',engine:'desklib',device:'cuda',precision:'fp16',
      revision:adapters.desklib.revision,rows:plan.texts.map(s=>by.get(hash(s)))};
    const shortened=parts.some(p=>p.signal.clipped);
    if(shortened)clipped++;
    for(const budget of ['p05','p01']){
      const result=paragraphView(plan,extra,{paragraphs:true,budget});
      assert.equal(result.evaluated,Number(!shortened));
      const row=result.rows[0];
      for(const [key,raw] of [['full',parts[0].signal.margin],['peak',Math.max(...parts.slice(1).map(p=>p.signal.margin))]]){
        assert.equal(row[key].raw,raw,id);
        assert.equal(row[key].above,shortened?null:raw>ref.readings[key].cuts[budget],id);
        tests++;
      }
    }
    n++;slots+=idx.length;
    if(n%20000===0)console.error('Matched',n,'paragraph inputs');
  }
  console.log(JSON.stringify({n,slots,tests,clipped}));
}
run().catch(e=>{console.error(e);process.exitCode=1;});
