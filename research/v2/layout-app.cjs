'use strict';
const {analyze,createCache}=require('../../lib/manuscript');
const {createInterface}=require('node:readline');
const {createHash}=require('node:crypto');
const {layout}=require('../../lib/abstract-scan');
const {transform}=require('./layout-panels.cjs');
const {wordPattern}=require('../../lib/structure');
const sha=t=>createHash('sha256').update(t).digest('hex');
async function run(){
  let total=0,documents=0,unevaluated=0,citations=0,maths=0;
  const cache=createCache();
  for await(const line of createInterface({input:process.stdin,crlfDelay:Infinity})){
    const {text,role,methods}=JSON.parse(line);
    const forms={plain:text,...transform(text)};
    for(const [name,s] of Object.entries(forms)){
      const y=analyze(s,'latex',{profile:role},cache);
      const r=methods[name];
      if(r.skip){
        if(y.blocks.length===1&&y.blocks[0].ref&&y.blocks[0].n===y.doc.tokens.length)throw Error('Eligibility mismatch');
        unevaluated++;continue;
      }
      const [b]=y.blocks;
      if(y.blocks.length!==1||!b.check||b.raw!==r.raw||b.rank!==r.rank||b.check.threshold!==r.cutoff||
          b.n!==r.n||b.view.length!==b.end-b.start||b.end>s.length||sha(b.text)!==r.hash||
          b.text!==layout(y.blocks,false).texts[0])throw Error('Window mismatch '+documents+' '+name);
      if(JSON.stringify(y.doc.tokens.map(t=>s.slice(t.start,t.end)))!==JSON.stringify([...b.text.matchAll(wordPattern)].map(m=>m[0])))
        throw Error('Lost a word or a source position');
      if(name.startsWith('cite')){
        if(!y.doc.citations.some(c=>c.key==='QSample2017'&&s.slice(c.start,c.end).endsWith('{QSample2017}')))throw Error('Lost citation');
        citations++;
      }
      if(name.startsWith('math')){
        if(!y.doc.equations.some(e=>s.slice(e.start,e.end).includes('q=2')))throw Error('Lost math');
        maths++;
      }
      total++;
    }
    if(++documents%300===0)console.error(documents,'public inputs checked');
  }
  console.log(JSON.stringify({total,documents,unevaluated,citations,maths}));
}
run().catch(e=>{console.error(e);process.exitCode=1;});
