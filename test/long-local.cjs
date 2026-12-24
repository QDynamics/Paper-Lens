'use strict';
// Offline timing and agreement on public historical papers. This does not evaluate authorship.
const assert=require('node:assert/strict');
const fs=require('node:fs'),path=require('node:path'),os=require('node:os');
const {spawnSync}=require('node:child_process');
const {createHash}=require('node:crypto');
const {analyze}=require('../lib/manuscript');
const {LocalProcess}=require('../lib/deep');
const {adapters}=require('../lib/adapters');
const {inspect}=require('../lib/abstract-scan');
const {prepareLocal,localPayload,readLocal}=require('../lib/local-sentences');
const ROOT=path.resolve(__dirname,'..');
const read=file=>JSON.parse(fs.readFileSync(file,'utf8'));
const full=read(path.join(ROOT,'research/v2/speed-release.json')).trials;
const papers=[8409,3948,22261].map(n=>full.slice().sort((a,b)=>
  Math.abs(a.words-n)-Math.abs(b.words-n)||(a.id<b.id?-1:a.id===b.id?0:1))[0]);
const configs=['quick','desklib-cuda','luca-cuda','desklib-cpu','luca-cpu'];
const hash=d=>createHash('sha256').update(d).digest('hex');
const versions=()=>Object.fromEntries(['lib/manuscript.js','lib/deep.js','lib/local-sentences.js','lib/abstract-scan.js',
  'lib/adapters.js','scripts/analyze.cjs','scripts/repeatability.cjs','scripts/classify.py','scripts/classifiers.json','research/v2/speed-release.json',
  'test/long_local.py','test/long-local.cjs'].map(file=>[file,hash(fs.readFileSync(path.join(ROOT,file)))]));
const rounded=v=>Number(v.toFixed(4));
const since=t=>rounded(performance.now()-t);
const stamp=texts=>hash(JSON.stringify(texts));
const inputs=(dir,r)=>path.join(dir,r.id+'.txt');
const selection=(r)=>({id:r.id,hash:r.hash,words:r.words,windows:r.windows,at:r.at});
function readSource(dir,r){
  const s=fs.readFileSync(inputs(dir,r),'utf8');
  assert.equal(hash(s),r.hash);
  assert.equal(s.length,r.characters);
  assert.ok(!s.includes('\r'));
  return s;
}
function runCli(dir,r,engine,device){
  readSource(dir,r);
  const args=[path.join(ROOT,'scripts/analyze.cjs'),inputs(dir,r),'--engine',engine];
  if(device==='cpu')args.push('--cpu');
  const t=performance.now();
  const proc=spawnSync(process.execPath,args,{cwd:ROOT,encoding:'utf8',maxBuffer:96*1024*1024,windowsHide:true});
  const ms=since(t);
  if(proc.error)throw proc.error;
  if(proc.status!==0)throw Error(proc.stderr||'Exit '+proc.status);
  const out=JSON.parse(proc.stdout);
  const detector=out.settings.detector;
  assert.equal(out.inputs.sha256.draft,r.hash);
  assert.equal(detector.engine,engine);
  if(engine!=='quick')assert.equal(detector.device,device);
  assert.equal(out.research.summary.total,r.words);
  assert.equal(out.research.windows.length,r.windows);
  return {ms,bytes:Buffer.byteLength(proc.stdout),findings:out.science.findings.length,
    fingerprint:detector.fingerprint,rows:out.research.windows.map(b=>[b.raw,b.reference?.threshold??null,b.state])};
}
function plan(source,extra=false){
  const doc=analyze(source);
  const req=prepareLocal(doc,source,{sentenceEffects:extra});
  const payload=localPayload(req);
  return {doc,req,payload};
}
async function invoke(p,input){
  const {texts,primary}=input.payload;
  const t=performance.now();
  const raw=await p.score(texts,primary);
  const ms=since(t);
  assert.equal(raw.fingerprint,stamp(texts));
  const extra=readLocal(input.req,raw,p.engine);
  const blocks=inspect(input.doc.blocks,extra,{});
  const rows=blocks.map(b=>[b.raw,b.check?.threshold??null,
    !b.eligible?'unsupported-language':b.clipped?'clipped':!b.check?'no-reference':b.check.above?'above':'at-or-below']);
  return {ms,pythonMs:rounded(raw.seconds*1000),setupMs:rounded(raw.setup*1000),evaluated:raw.evaluated,
    count:texts.length,fingerprint:raw.fingerprint,device:raw.device,precision:raw.precision,
    revision:raw.revision,rows,omissions:extra.comparisons?
    Object.values(extra.comparisons).reduce((n,v)=>n+v.evaluated,0):undefined};
}
function agreement(a,b){
  assert.equal(a.length,b.length);
  let compared=0,mismatch=0,different=0,max=0;
  for(let i=0;i<a.length;i++){
    const [x,tx,sx]=a[i],[y,ty,sy]=b[i];
    assert.equal(tx,ty);
    assert.equal(x==null,y==null);
    if(x!=null){
      max=Math.max(max,Math.abs(x-y));
      different+=+(x!==y);
    }
    if(tx!=null)compared++;
    if(sx!==sy)mismatch++;
  }
  return {windows:a.length,compared,different,max:rounded(max),mismatch};
}
async function measure(dir,variant){
  if(!configs.includes(variant))throw Error('Choose '+configs.join(', '));
  const dest=path.join(dir,variant+'.json');
  if(fs.existsSync(dest))throw Error('Use a new destination.');
  const result={variant,startUtc:new Date().toISOString(),node:process.version,cpu:os.cpus()[0].model,platform:os.platform(),
    methods:versions(),articles:[]};
  const [engine,device]=variant.split('-');
  const quick=engine==='quick';
  const child=quick?null:new LocalProcess({engine,cpu:device==='cpu'});
  try{
    for(const [i,r] of papers.entries()){
      const source=readSource(dir,r);
      const item=selection(r);
      if(quick||i===0){
        item.cli=runCli(dir,r,engine,device);
        console.log(variant,r.words,'complete CLI ms',item.cli.ms);
      }
      if(!quick){
        const current=plan(source);
        const changed=plan(source.slice(0,r.at)+'Specifically, '+source.slice(r.at));
        const a=new Set(current.payload.texts);
        item.unique=a.size;
        item.newInputs=[...new Set(changed.payload.texts)].filter(x=>!a.has(x)).length;
        const first=item.first=await invoke(child,current);
        assert.equal(first.device,device);
        if(i===0){
          assert.equal(first.fingerprint,item.cli.fingerprint);
          console.log(variant,'direct vs CLI',agreement(first.rows,item.cli.rows));
        }
        item.unchanged=[];
        for(let j=0;j<3;j++){
          const replay=await invoke(child,current);
          assert.equal(replay.evaluated,0);
          assert.deepEqual(replay.rows,first.rows);
          item.unchanged.push(replay.ms);
        }
        const edit=await invoke(child,changed);
        item.edit=edit;
        const undo=await invoke(child,current);
        assert.deepEqual(undo.rows,first.rows);
        assert.equal(undo.evaluated,0);
        item.undoMs=undo.ms;
        console.log(variant,r.words,'process ms',first.ms,'new windows',first.evaluated,edit.evaluated);
        if(i===0&&device==='cuda'){
          const omit=await invoke(child,plan(source,true));
          assert.deepEqual(omit.rows,first.rows);
          const {rows,...timing}=omit;
          item.omit=timing;
          console.log(variant,'sentence effects',omit.omissions,omit.ms);
        }
      }
      result.articles.push(item);
    }
  }finally{if(child)child.dispose();}
  fs.writeFileSync(dest,JSON.stringify(result)+'\n',{flag:'wx'});
}
function verifyItem(row,threshold,status){
  assert.ok(Number.isFinite(row));
  if(threshold===null)assert.ok(['no-reference','clipped'].includes(status));
  else{
    assert.ok(Number.isFinite(threshold));
    assert.equal(status,row>threshold?'above':'at-or-below');
  }
}
function summarize(ledger){
  const times=t=>assert.ok(typeof t==='number'&&Number.isFinite(t)&&t>=0);
  const methodHashes=versions();
  const summary=[];
  assert.deepEqual(Object.keys(ledger),configs);
  for(const variant of configs){
    const [engine,device]=variant.split('-');
    const data=ledger[variant];
    assert.deepEqual(data.methods,methodHashes);
    assert.equal(data.variant,variant);
    assert.equal(data.articles.length,3);
    for(const [i,paper] of papers.entries()){
      const d=data.articles[i];
      assert.deepEqual(selection(d),selection(paper));
      const q=ledger.quick.articles[i].cli;
      const s={variant,words:paper.words};
      if(d.cli){
        assert.equal(d.cli.rows.length,paper.windows);
        d.cli.rows.forEach(row=>verifyItem(...row));
        times(d.cli.ms);
        assert.equal(d.cli.findings,q.findings);
        s.cliMs=d.cli.ms;
      }
      if(engine!=='quick'){
        assert.equal(d.first.count,paper.windows);
        assert.equal(d.first.evaluated,d.unique);
        assert.equal(d.edit.evaluated,d.newInputs);
        assert.equal(d.unchanged.length,3);
        [...d.unchanged,d.undoMs].forEach(times);
        for(const g of [d.first,d.edit,d.omit].filter(Boolean)){
          [g.ms,g.setupMs,g.pythonMs].forEach(times);
          assert.equal(g.device,device);
          assert.equal(g.precision,device==='cpu'?'fp32':'fp16');
          assert.equal(g.revision,adapters[engine].revision);
          assert.match(g.fingerprint,/^[0-9a-f]{64}$/);
          assert.equal(g.setupMs,data.articles[0].first.setupMs);
          if(g!==d.omit){
            assert.equal(g.rows.length,g.count);
            g.rows.forEach(row=>verifyItem(...row));
          }
        }
        if(i===0){
          assert.equal(d.first.fingerprint,d.cli.fingerprint);
          s.cliAgreement=agreement(d.cli.rows,d.first.rows);
          if(device==='cuda'){
            assert.ok(d.omit.omissions>0&&d.omit.count>d.first.count);
            s.additionalMs=d.omit.ms;
            s.additionalInputs=d.omit.evaluated;
          }
        }
        Object.assign(s,{setupMs:i===0?d.first.setupMs:null,wallMs:d.first.ms,
          scoreMs:d.first.pythonMs,warmMedianMs:[...d.unchanged].sort((a,b)=>a-b)[1],
          changed:d.edit.evaluated,editMs:d.edit.ms,undoMs:d.undoMs});
        if(device==='cpu'){
          const gpu=ledger[engine+'-cuda'].articles[i];
          for(const k of ['first','edit']){
            assert.equal(gpu[k].fingerprint,d[k].fingerprint);
            s[k+'Agreement']=agreement(gpu[k].rows,d[k].rows);
          }
        }
      }
      summary.push(s);
    }
  }
  return summary;
}
function main([action,dir,dest]){
  if(action==='--measure')return measure(dir,dest);
  if(action==='--collect'){
    const ledger=Object.fromEntries(configs.map(k=>[k,read(path.join(dir,k+'.json'))]));
    const summary=summarize(ledger);
    fs.writeFileSync(dest,JSON.stringify({schema:'paper-lens-public-speed/1',ledger,summary})+'\n',{flag:'wx'});
    console.log(JSON.stringify(summary));
    return;
  }
  if(action==='--check'){
    const {schema,ledger,summary}=read(dir);
    assert.equal(schema,'paper-lens-public-speed/1');
    assert.deepEqual(summarize(ledger),summary);
    console.log('Checked archived scores, timings, input identities and CPU/GPU comparisons for',papers.map(p=>p.words).join(', '),'words.');
    return;
  }
  throw Error('Use --measure TEMP VARIANT, --collect TEMP OUTPUT, or --check RECORD.');
}
Promise.resolve().then(()=>main(process.argv.slice(2))).catch(e=>{console.error(e);process.exitCode=1;});
