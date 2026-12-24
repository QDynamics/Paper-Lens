'use strict';
// Replay saved analysis inputs through the manuscript parser and the actual
// inspection path. Only counts and diagnostic hashes leave the local cache.
const fs=require('node:fs'),path=require('node:path'),zlib=require('node:zlib');
const {createInterface}=require('node:readline');
const {createHash}=require('node:crypto');
const {analyze,createCache}=require('../../lib/manuscript');
const {inspect}=require('../../lib/abstract-scan');
const {reference,abstractValue}=require('../../lib/signals');
const {compact}=require('../../lib/structure');
const {contrast}=require('../../lib/contrast');
const {local}=require('../../lib/detect');
const stats=require('../../lib/body-statistics.json');
const results=path.join(__dirname,'results');
const sha=s=>createHash('sha256').update(s).digest('hex');
const eq=(a,b)=>Number.isFinite(a)&&Number.isFinite(b)&&Math.abs(a-b)<1e-9;
const ledger=new Map();
for(const l of zlib.gunzipSync(fs.readFileSync(path.join(results,'phrase-scores.jsonl.gz'))).toString('utf8').trim().split('\n')){
  const v=JSON.parse(l);
  ledger.set(v.tag+'/'+v.id,v);
}
const groups={},cache=createCache(),miss=[];
function measure(row,folder){
  let profile,tag;
  const n=row.n;
  if(folder==='strict'){
    profile=row.origin;tag='strict';
    if(!['figure','introduction','abstract'].includes(profile)||profile==='abstract'&&(n<80||n>360))return;
  }else if(folder==='editing'){
    if(!['gen','apt'].includes(row.set))return;
    profile='abstract';tag='editing';
  }else if(folder==='transfer'){
    if(row.set!=='idm'||!['abstract','introduction'].includes(row.section)||row.size===60)return;
    profile=row.section;tag='idm';
  }else if(folder==='challenge'){
    if(row.part!=='abstract')return;
    profile='abstract';tag='examples';
  }else return;
  const group=tag+'-'+row.set+'-'+profile+(row.size||'');
  const metrics=groups[group]??={n:0,eligible:0,textEqual:0,rankEqual:0,rawEqual:0,cutoffUnchanged:0,aboveBefore:0,aboveAfter:0,phraseEqual:0,signalDeltaMax:0,changedReasons:{}};
  metrics.n++;
  const opts={profile,abstractMetric:'combined',budget:'p05',domain:'physics'};
  const report=analyze(row.text,'plain',opts,cache);
  const eligible=inspect(report.blocks,null,opts).filter(b=>b.eligible&&b.check);
  function note(reason,b,expected){
    metrics.changedReasons[reason]=(metrics.changedReasons[reason]||0)+1;
    if(metrics.changedReasons[reason]<=4)miss.push({group,reason,idHash:sha(row.id),n,inputHash:sha(row.text),actualN:b?.n,
      processedHash:b&&sha(b.text),expected,actual:b?.raw,delta:b&&b.raw-expected});
  }
  const abstract=profile==='abstract';
  const unit=abstract?'abstract':n===120?'body':'short';
  const role=profile+(abstract?0:n);
  const expected=abstract?abstractValue(row.text,row.rank,'combined').raw:row.contrast;
  if(abstract){
    const match=ledger.get(tag+'/'+row.id);
    if(match?.hash!==sha(row.text)||!eq(match.shift,abstractValue(row.text,row.rank,'shift').raw))throw Error('Ledger mismatch '+row.id);
  }else if(!eq(expected,contrast(row.text,stats[n])))throw Error('Body ledger mismatch '+row.id);
  const before=reference(expected,unit,abstract?'combined':'contrast','p05',role);
  if(before.above)metrics.aboveBefore++;
  if(eligible.length!==1||eligible[0].kind!==profile||eligible[0].role!==role){
    note(!eligible.length?'noMatchingWindow':'differentWindow',eligible[0],expected);return;
  }
  const b=eligible[0];
  metrics.eligible++;
  if(b.text===row.text)metrics.textEqual++;
  if(eq(b.rank,row.rank))metrics.rankEqual++;
  if(eq(b.raw,expected))metrics.rawEqual++;
  if(b.check.above)metrics.aboveAfter++;
  if(b.check.above===before.above)metrics.cutoffUnchanged++;
  if(abstract&&eq(b.phrasing.value,ledger.get(tag+'/'+row.id).shift))metrics.phraseEqual++;
  if(!eq(b.raw,expected)||b.text!==row.text){
    metrics.signalDeltaMax=Math.max(metrics.signalDeltaMax,Math.abs(b.raw-expected));
    const reason=b.n!==n?'tokenCount':b.text!==row.text?(row.text.includes(b.text)?'punctuation':'markup'):
      !eq(row.rank,local(compact(row.text),'masked').meanRank)?'legacyRepresentation':'other';
    note(reason,b,expected);
  }
}
async function main(){
  for(const folder of ['challenge','strict','editing','transfer']){
    const input=fs.createReadStream(path.join(process.argv[2],folder,'windows.jsonl'));
    for await(const line of createInterface({input,crlfDelay:Infinity}))measure(JSON.parse(line),folder);
    console.log(folder,Object.entries(groups).filter(([k])=>k.startsWith(({challenge:'examples',transfer:'idm'})[folder]||folder)).map(([k,x])=>[k,x.n,x.eligible,x.textEqual,x.rawEqual,x.cutoffUnchanged]));
  }
  const out=path.join(results,'runtime'+(process.argv.includes('--initial')?'-initial':'')+'.json');
  const bytes=JSON.stringify({groups,miss},null,2)+'\n';
  if(process.argv.includes('--check')){
    if(fs.readFileSync(out,'utf8').replace(/\r\n/g,'\n')!==bytes)throw Error('Runtime replay drifted');
  }else fs.writeFileSync(out,bytes,{flag:process.argv.includes('--initial')?'wx':'w'});
}
main().catch(e=>{console.error(e);process.exitCode=1;});
