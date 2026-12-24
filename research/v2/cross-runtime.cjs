'use strict';
// Independent replay of the new 120-word option. The portable application
// reads only its earlier archives. This test can also read the public cache.
const {createReadStream}=require('node:fs');
const {createInterface}=require('node:readline');
const {createGunzip}=require('node:zlib');
const {createHash}=require('node:crypto');
const {join}=require('node:path');
const assert=require('node:assert/strict');
const {bodyValue,reference}=require('../../lib/signals');
const {wordPattern}=require('../../lib/structure');
const data=require('./results/snap-results.json');
const frozen=require('./results/snap-frozen.json');
const config=require('./results/snap-reference.json')['120'];
const here=join(__dirname,'results');
const digest=x=>createHash('sha256').update(x).digest('hex');
async function * records(path,compressed=true){
  const input=createReadStream(path);
  for await(const s of createInterface({input:compressed?input.pipe(createGunzip()):input,crlfDelay:Infinity}))yield JSON.parse(s);
}
function formula(lex){
  const z=k=>(lex[k]-config.normal[k].mean)/config.normal[k].sd;
  return .5*z('abstract')+.25*z('paraphrase')+.25*z('summary');
}
async function run(cache){
  let validated=0,texts=0,checked=0,difference=0;
  const scores=new Map();
  for(const part of ['validation','test']){
    const original=cache?records(join(cache,'snap-'+part,'windows.jsonl'),false):null;
    for await(const s of records(join(here,'snap-'+part+'-scores.jsonl.gz'))){
      const row=original?(await original.next()).value:null;
      if(row)assert.equal(digest(row.text),s.hash);
      if(s.n!==120)continue;
      const expected=formula(s.lexical);
      if(original){
        assert.equal(row.text.match(wordPattern).length,120);
        const actual=bodyValue(row.text,null,0,'cross');
        assert.equal(actual.raw,expected);
        const sum=actual.phrasing.items.reduce((v,item)=>{
          assert.equal(row.text.slice(item.start,item.end).toLowerCase().replace(/\s+/g,' '),item.term);
          return v+item.contribution;
        },actual.phrasing.intercept);
        difference=Math.max(difference,Math.abs(sum-expected));
        assert.ok(difference<1e-10);
        texts++;
      }
      if(part==='test')scores.set(s.hash,expected);
      for(const role of ['figure','introduction',null]){
        for(const p of ['p05','p01']){
          const r=reference(expected,'body','cross',p,role?role+'120':null);
          assert.equal(r.threshold,role?config.physics[role].cross[p]:config.archive.cross[p]);
          assert.equal(r.above,expected>r.threshold);
        }
      }
      validated++;
    }
    if(original)assert.ok((await original.next()).done);
  }
  const groups=new Map();
  for await(const r of records(join(here,'snap-index.jsonl.gz'))){
    if(r.part!=='test'||r.excluded.length)continue;
    const k=r.form+'/'+r.register+'/120';
    if(!groups.has(k))groups.set(k,new Map());
    const bucket=groups.get(k);
    if(!bucket.has(r.paper))bucket.set(r.paper,new Map());
    const rows=bucket.get(r.paper),s=r.cells.find(v=>v.n===120);
    assert.ok(!rows.has(r.label));
    rows.set(r.label,s.status==='ok'?scores.get(s.hash):null);
    if(s.status==='ok')assert.ok(Number.isFinite(rows.get(r.label)));
  }
  assert.equal(groups.size,4);
  for(const [key,set] of groups){
    for(const task of ['generated','polished']){
      const x=[],y=[],paired=task==='generated';
      for(const r of set.values()){
        if(paired){
          if(![r.get(0),r.get(2)].every(Number.isFinite))continue;
          x.push(r.get(0));y.push(r.get(2));
        }else{
          if(!r.has(1)&&Number.isFinite(r.get(0)))x.push(r.get(0));
          if(Number.isFinite(r.get(1)))y.push(r.get(1));
        }
      }
      const row=data.panels[key].screened[task];
      assert.deepEqual(row.counts.used,[x.length,y.length]);
      for(const [name,cuts] of [['local',frozen[key].cuts.cross],['archive',config.archive.cross]]){
        for(const p of ['p05','p01']){
          const fixed=row.methods.cross[name+'-'+p];
          for(const [list,rate] of [[x,fixed.fpr],[y,fixed.tpr]]){
            assert.deepEqual([list.filter(v=>v>cuts[p]).length,list.length],rate.slice(0,2));
            checked++;
          }
        }
      }
    }
  }
  console.log({validated,sourceWindows:texts,sourceMaxError:difference,rates:checked});
}
run(process.argv[2]).catch(e=>{console.error(e);process.exitCode=1;});
