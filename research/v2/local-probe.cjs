'use strict';
// Identify exact string changes between the research omissions and the
// production detector request. Raw text leaves this process only for
// temporary, local scoring through the companion script.
const {createInterface}=require('node:readline');
const {createHash}=require('node:crypto');
const {analyze}=require('../../lib/manuscript');
const {prepareLocal}=require('../../lib/local-sentences');
const {compact}=require('../../lib/structure');
const sha=t=>createHash('sha256').update(t,'utf8').digest('hex');
async function run(){
  for await(const line of createInterface({input:process.stdin,crlfDelay:Infinity})){
    const source='Abstract\n\n'+JSON.parse(line);
    const result=analyze(source),b=result.blocks[0];
    const plan=prepareLocal(result,source,{sentenceEffects:true});
    const changes=[];
    let n=0;
    for(const r of plan.tables[0].rows){
      if(r.reason)continue;
      n++;
      const a=compact(b.view.slice(0,r.start-b.start)+' '+b.view.slice(r.end-b.start));
      const text=plan.texts[r.slot];
      if(a===text)continue;
      if(!b.joined||a.replace(/\s/g,'')!==text.replace(/\s/g,''))throw Error('Unexpected content change');
      changes.push({n,before:sha(a),after:sha(text),text});
    }
    if(plan.original!==1||b.text!==plan.texts[0])throw Error('Unexpected primary score');
    console.log(JSON.stringify({n,changes}));
  }
}
run().catch(e=>{console.error(e.message);process.exitCode=1;});
