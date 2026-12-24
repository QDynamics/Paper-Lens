'use strict';
// Reopen two actual selections. Returned lines have no text, source path or report data.
const {createInterface}=require('node:readline');
const {createHash}=require('node:crypto');
const assert=require('node:assert/strict');
const {scan,csv,locate}=require('../../ui/draft-changes');
const {analyze}=require('../../lib/manuscript');
const {prepareLocal,localPayload,readLocal}=require('../../lib/local-sentences');
const {inputDigests,createReport}=require('../../lib/audit');
const {inspect}=require('../../lib/abstract-scan');
const sha=s=>createHash('sha256').update(s).digest('hex');

async function buildReport(source,v,budget,profile,engine){
  const options={budget,profile,domain:'physics'};
  const result=analyze(source,'auto',options);
  const plan=prepareLocal(result,source);
  const request=localPayload(plan);
  assert.equal(sha(JSON.stringify(request.texts)),v.key);
  const extra=readLocal(plan,{...v.scores[engine],fingerprint:v.key},engine);
  const blocks=inspect(result.blocks,extra,options);
  const fingerprints=await inputDigests(source);
  const report=createReport({source,result,blocks,options,fingerprints,extra,imported:true});
  return JSON.parse(JSON.stringify(report));
}

function positions(r,oldSize){
  const v=r.view;
  const runs=[];
  let errors=0,range=null;
  for(let j=0;j<v.words.length;j++){
    const i=v.old[j];
    if(i<0)continue;
    const {old,current}=locate(r,j);
    assert.equal(current.first,j);assert.equal(old.first,i);
    if(i!==j||j>=oldSize||old.start!==current.start||old.end!==current.end||
       old.line!==current.line||old.column!==current.column)errors++;
    if(!range||j!==range[1]||i!==range[2]+range[1]-range[0]){
      range=[j,j,i];runs.push(range);
    }
    range[1]++;
  }
  const table=csv(v);
  const rows=table.trimEnd().split('\r\n').slice(1);
  assert.equal(rows.length,v.ranges.length);
  rows.forEach((s,i)=>{
    const cells=s.split(',');
    const {first,after,prior}=v.ranges[i];
    const [start,end]=[v.words[first][0],v.words[after-1][1]];
    assert.deepEqual(cells.slice(0,4).map(Number),[start,end,first,after]);
    for(let j=first;j<after;j++){
      assert.equal(v.old[j],prior<0?-1:prior+j-first);
      assert.equal(v.windows[j],v.windows[first]);
      if(prior>=0)assert.equal(v.oldWindows[v.old[j]],v.oldWindows[prior]);
    }
    if(prior<0)assert.deepEqual(cells.slice(4,8),['','','','']);
    else{
      const a=v.oldWords[prior][0],b=v.oldWords[prior+after-first-1][1];
      assert.deepEqual(cells.slice(4,8).map(Number),[a,b,prior,prior+after-first]);
      assert.equal(r.a.source.slice(a,b),r.c.source.slice(start,end));
    }
  });
  const codes=items=>items.map(b=>b.state==='above'?1:b.state==='at-or-below'?0:null);
  return {runs,errors,groups:rows.length,csv:sha(table),counts:v.counts,totals:v.totals,
    codes:[codes(v.oldReadings),codes(v.readings)],
    grid:v.grid?v.grid.flat().map(q=>Number(q.above)):null};
}
async function evaluate(q){
  const {idx,center,profile,spans,source}=q;
  const texts=spans.map(v=>{
    const t=source.slice(0,v.end);
    assert.equal(sha(t),v.digest);
    return t;
  });
  const modes=spans[0].scores?['desklib','luca']:['quick'];
  const results={};
  for(const engine of modes)for(const budget of engine==='quick'?['p05']:['p05','p01']){
    const reports=[];
    if(engine!=='quick')for(let i=0;i<4;i++)reports.push(await buildReport(texts[i],spans[i],budget,profile,engine));
    const steps=[];
    for(let i=0;i<3;i++){
      let r;
      try{
        r=await scan({texts:[texts[i],'',texts[i+1]],domain:'physics',budget,length:10,profile,
          priorReport:reports[i],report:reports[i+1]});
      }catch(e){
        if(!e.message.startsWith('两版各需有一段达到选定词数'))throw e;
        steps.push(null);continue;
      }
      assert.deepEqual(r.view.sizes,[spans[i].n,0,spans[i+1].n]);
      assert.equal(r.view.settings.engine,engine);
      assert.equal(r.view.settings.budget,budget);
      steps.push(positions(r,spans[i].n));
    }
    results[engine+'-'+budget]=steps;
  }
  return {idx,center,results};
}
(async()=>{
  let count=0;
  for await(const line of createInterface({input:process.stdin,crlfDelay:Infinity})){
    process.stdout.write(JSON.stringify(await evaluate(JSON.parse(line)))+'\n');
    if(++count%500===0)console.error('Compared',count,'sets of four');
  }
})().catch(e=>{console.error(e.stack);process.exitCode=1;});
