'use strict';
// Independent JS replay of score combinations, per-target labels and the
// final paper decisions. Never load the source text or an external model.
const fs=require('node:fs'),zlib=require('node:zlib');
const path=require('node:path'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto'),{createInterface}=require('node:readline');
const {read}=require('./quarter-plan.cjs');
const methods=['edits','desklib'],versions=['single','adjacent','rolling'];
async function * file(name){
  const input=fs.createReadStream(path.join(__dirname,'results','quarter-'+name+'.jsonl.gz')).pipe(zlib.createGunzip());
  for await(const line of createInterface({input,crlfDelay:Infinity}))yield JSON.parse(line);
}
const make=()=>({n:0,words:[0,0,0,0],flagged:[0,0,0,0],any:0,original:0});
const key=(group,method,version,budget,name)=>[group,method,version,budget,name].join('/');
async function run(){
  const report=require('./results/quarter-comparison.json');
  const frozen=require('./results/quarter-frozen.json');
  const counts=new Map(),scores=methods.map(file),digest=createHash('sha256');
  let n=0,papers=0,targets=0;
  for await(const item of file('index')){
    papers++;
    const vals=methods.map(()=>[]);
    let censored=false;
    for(const [slot,shift,hash] of item.inputs){
      digest.update(item.part+'-'+item.paper+'-'+slot+'-'+shift+' '+hash+'\n');
      n++;
      for(const [i,it] of scores.entries()){
        const [score,clip]=(await it.next()).value;
        assert.ok(Number.isFinite(score));
        if(clip)censored=true;
        vals[i].push(score);
      }
    }
    if(!item.rows.length||censored)continue;
    const groups=['unfiltered'];
    if(!item.fitted&&!item.seen)groups.push('screened');
    const mixed=item.labels[0]>0&&(item.labels[2]>0||item.labels[3]>0);
    const seen=new Set(),hit=new Set(),labels=[];
    for(const [slot,q,,,,origin] of item.rows){
      if(!q)labels[slot]=[0,0,0,0];
      for(let j=0;j<4;j++)labels[slot][j]+=origin[j];
    }
    for(const [row,[slot,q,source,neighbors,contexts,origin,role]] of item.rows.entries()){
      targets++;
      assert.equal(row%4,q);
      assert.equal(origin.reduce((a,b)=>a+b),30);
      assert.equal(item.inputs[source][0],slot);
      const paths=new Set();
      for(const [id,w] of contexts){
        const [first,shift]=item.inputs[id];
        const at=(slot-first)*4+q-shift/30;
        assert.equal(w,[1,3,3,1][at]);
        assert.ok(!paths.has(at));
        paths.add(at);
      }
      assert.ok(paths.has(q));
      assert.ok(neighbors.length<=2&&neighbors.every(i=>Math.abs(item.inputs[i][0]-slot)===1));
      if(item.part==='cal')continue;
      const names=[item.part==='later'?'later':'whole'];
      if(mixed&&item.part==='test'){
        names.push('mixed');
        if(labels[slot][0]&&labels[slot][2]+labels[slot][3])names.push('boundary');
        if(role==='introduction120')names.push('introduction');
        if(role==='figure120')names.push('figure');
      }
      for(const [index,method] of methods.entries()){
        const output=read({source,neighbors,contexts},vals[index]);
        for(const version of versions)for(const [budget,cutoff] of Object.entries(frozen.values[method][version])){
          const alert=output[version]>cutoff;
          for(const group of groups)for(const name of names){
            const k=key(group,method,version,budget,name);
            if(!counts.has(k))counts.set(k,make());
            const agg=counts.get(k);
            if(!seen.has(k)){agg.n++;seen.add(k);}
            if(alert&&!hit.has(k)){agg.any++;hit.add(k);}
            if(alert&&origin[0]===30)agg.original++;
            for(let j=0;j<4;j++){
              agg.words[j]+=origin[j];
              if(alert)agg.flagged[j]+=origin[j];
            }
          }
        }
      }
    }
  }
  const hash=digest.digest('hex');
  for(const [index,it] of scores.entries()){
    const footer=(await it.next()).value;
    assert.equal(footer.inputs,n);
    assert.equal(footer.method,methods[index]);
    assert.equal(footer.order,hash);
    assert.ok((await it.next()).done);
  }
  for(const [k,actual] of counts){
    const [group,m,v,b,name]=k.split('/');
    const saved=report[group].metrics[m][v][b][name];
    const expected={n:saved.articles,words:saved.words,flagged:saved.flagged,any:saved.any[0],original:saved.originalAlerts};
    assert.deepEqual(actual,expected,k);
  }
  const absent=[];
  for(const group of ['unfiltered','screened'])for(const method of methods)for(const v of versions)
    for(const b of ['p05','p01'])for(const name of ['mixed','whole','boundary','introduction','figure','later']){
      const k=key(group,method,v,b,name);
      if(counts.has(k))continue;
      assert.equal(report[group].metrics[method][v][b][name],null,k);
      assert.equal(name,'introduction','Only the missing introduction stratum is expected here.');
      absent.push(k);
    }
  assert.equal(absent.length,24);
  assert.equal(counts.size+absent.length,2*2*3*2*6);
  console.log({papers,inputs:n,targets,comparisons:counts.size,absentIntroduction:absent.length,hash});
}
run().catch(e=>{console.error(e);process.exitCode=1;});
