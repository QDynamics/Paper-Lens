'use strict';
// A recorded run invokes installed classifiers. The default path verifies
// evidence and ordinary reference arithmetic offline, with no Python process.
const fs=require('node:fs');
const path=require('node:path');
const {createHash}=require('node:crypto');
const assert=require('node:assert/strict');
const {parse,run}=require('../scripts/analyze.cjs');
const {analyze}=require('../lib/manuscript');
const {prepareLocal}=require('../lib/local-sentences');
const {validScore,adapters}=require('../lib/adapters');
const {reference}=require('../lib/signals');
const {indexLines}=require('../lib/audit');

const root=path.resolve(__dirname,'..');
const sample='examples/long-form.md';
const engines=['desklib','luca'];
const hash=x=>createHash('sha256').update(x).digest('hex');
const read=f=>fs.readFileSync(path.join(root,f),'utf8').replace(/\r\n?/g,'\n');
const methods=Object.fromEntries([sample,'scripts/repeatability.cjs','scripts/analyze.cjs',
  'scripts/classify.py','lib/deep.js','lib/signals.js','lib/adapters.js','lib/audit.js',
  'lib/local-sentences.js','lib/abstract-scan.js','test/repeat-run.cjs'].map(f=>[f,hash(read(f))]));
const source=read(sample),position=indexLines(source);
const settings={domain:'physics',budget:'p05',neighborhood:true,sentenceEffects:true};
const result=analyze(source,'auto',settings),plan=prepareLocal(result,source,settings);
const fingerprint=hash(JSON.stringify(plan.texts));
const head={schema:'paper-lens-repeat-test/1',methods,settings,fingerprint,
  primary:plan.original,additional:plan.texts.length-plan.original};
function check(device,record){
  const {items,...common}=record;
  assert.deepEqual(common,head);
  assert.equal(items.length,engines.length);
  assert.ok(head.primary>result.blocks.length&&head.additional>0);
  for(const [idx,r] of items.entries()){
    const engine=engines[idx];
    const n=result.blocks.length;
    assert.equal(r.method,'same-input-single-window/1');
    assert.equal(r.engine,engine);
    assert.equal(r.revision,adapters[engine].revision);
    assert.equal(r.device,device);
    assert.equal(r.precision,device==='cpu'?'fp32':'fp16');
    assert.equal(r.rows.length,n);
    assert.equal(r.windows,n);
    assert.equal(r.uniqueInputs,new Set(result.blocks.map(b=>b.text)).size);
    assert.equal(r.compared,n);
    assert.equal(r.unsupported+r.withoutReference+r.clipped,0);
    let raw=0,rank=0,up=0,down=0;
    for(const [i,row] of r.rows.entries()){
      const block=result.blocks[i],a=position(block);
      assert.equal(row.id,block.id);
      for(const k of ['line','column','start','end'])assert.equal(row[k],a[k]);
      for(const q of [row.grouped,row.single]){
        assert.ok(validScore({raw:q.channels,margin:q.raw,clipped:q.clipped},engine));
        assert.equal(q.clipped,false);
        const ref=reference(q.raw,block.ref,engine,settings.budget,block.role);
        assert.equal(ref.above,q.above);
        assert.equal(ref.centile,q.centile);
        assert.equal(ref.threshold,row.threshold);
      }
      assert.equal(row.change,row.single.raw-row.grouped.raw);
      if(row.change!==0)raw++;
      if(row.single.centile!==row.grouped.centile)rank++;
      const delta=Number(row.single.above)-Number(row.grouped.above);
      if(delta>0)up++;
      if(delta<0)down++;
      assert.equal(row.state,delta>0?'added':delta<0?'lost':'same');
    }
    assert.deepEqual([r.rawChanged,r.centileChanged,r.added,r.lost,r.same],[raw,rank,up,down,n-up-down]);
    console.log(device,engine,n,'windows. Raw, centile, added and lost',raw,rank,up,down);
  }
}
async function main(args){
  assert.ok(args.length===0||args.length===2&&args[0]==='--record'&&['cuda','cpu'].includes(args[1]));
  for(const device of args.length?[args[1]]:['cpu','cuda']){
    const file=path.join(root,'docs','BATCH-'+device.toUpperCase()+'.json');
    if(args.length){
      assert.ok(!fs.existsSync(file),'Use a new, isolated copy without the old record.');
      const items=[];
      for(const engine of engines){
        const cmd=[path.join(root,sample),'--engine',engine,'--contexts','--sentence-effects'];
        if(device==='cpu')cmd.push('--cpu');
        const ordinary=await run(parse(cmd));
        assert.equal(ordinary.settings.detector.device,device);
        assert.equal(ordinary.settings.detector.fingerprint,fingerprint);
        const test=await run(parse([...cmd,'--check-batches']));
        const item=test.research.batchReview;
        delete test.research.batchReview;
        assert.deepEqual(test,ordinary,'Original window, context or sentence report changed.');
        for(const [i,w] of ordinary.research.windows.entries()){
          const {grouped}=item.rows[i];
          assert.equal(grouped.raw,w.raw);
          assert.deepEqual(grouped.channels,w.rawChannels);
        }
        items.push(item);
      }
      const data={...head,items};
      check(device,data);
      fs.writeFileSync(file,JSON.stringify(data,null,2)+'\n',{encoding:'utf8',flag:'wx'});
    }else check(device,JSON.parse(fs.readFileSync(file,'utf8')));
  }
  console.log(args.length?'Actual local paired run':'Offline receipt check',head.primary,head.additional);
}
main(process.argv.slice(2)).catch(e=>{console.error(e.message.slice(0,240));process.exitCode=1;});
