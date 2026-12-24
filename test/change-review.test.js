'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs'),path=require('node:path');
const {align,scan,locate,csv,compare}=require('../ui/draft-changes');
const {readText}=require('../ui/overlap-core');
const {checkTable}=require('../scripts/change-csv.cjs');
const {isTable}=require('../scripts/draft-panel.cjs');
const sample=require('../examples/compare-demo.json');
const {run,parse}=require('../scripts/analyze.cjs');
const load=name=>fs.readFileSync(path.join(__dirname,'..','examples',name),'utf8');
const prior=load('selection-a.md'),next=load('selection-c.md');
const options=(a=prior,c=next)=>({texts:[a,'',c]});
const six='The atoms cross the beam twice';
const words=n=>Array.from({length:n},(_,j)=>'field'+(j+1)).join(' ');
const pair=(a,c,k=6)=>align(readText(a),readText(c),k);
const statuses=v=>v.grid.map(row=>row.map(a=>a.above));

test('one word at 89/90 changes an entire window, with both cross-readings kept separate',async()=>{
  const r=await scan(options()),v=r.view;
  assert.deepEqual(v.sizes,[89,0,90]);
  assert.deepEqual(v.counts,[2,88,0,0,0,0]);
  assert.deepEqual(statuses(v),[[false,true],[false,true]]);
  assert.equal(v.totals[7],88);
  assert.equal(v.oldSummary.alertWords,0);assert.equal(v.summary.alertWords,90);
  assert.equal(v.oldReadings[0].raw,v.grid[0][0].raw);
  assert.equal(v.readings[0].raw,v.grid[1][1].raw);
  assert.notEqual(v.grid[0][0].raw,v.grid[0][1].raw);
  assert.equal(v.oldReadings[0].threshold,v.grid[1][0].cutoff);
  assert.equal(locate(r,88).old,null);
  const v2=(await scan(options(next,prior))).view;
  assert.deepEqual(v2.counts,[1,0,88,0,0,0]);
  assert.deepEqual(statuses(v2),[[true,false],[true,false]]);
});

test('a hidden third reference and independently exported quick reports leave the matches intact',async()=>{
  const v=(await scan(options())).view;
  const o=options();o.texts[1]=null;
  assert.deepEqual((await scan(o)).view,v);
  const report=await run(parse(['examples/selection-c.md']));
  const priorReport=await run(parse(['examples/selection-a.md']));
  const q=(await scan({...o,report,priorReport})).view;
  assert.deepEqual(q.readings,v.readings);assert.deepEqual(q.oldReadings,v.oldReadings);
  assert.deepEqual(q.grid,v.grid);assert.deepEqual(q.old,v.old);
  assert.equal(v.report,false);assert.equal(q.report,true);
});

test('both records required, corresponding fingerprints, settings, and threshold checks on both drafts',async()=>{
  const opt=options(sample.source,sample.source);
  await assert.rejects(scan({...opt,report:sample.a}),/同时/);
  await assert.rejects(scan({...opt,priorReport:sample.a}),/同时/);
  await assert.rejects(scan({...opt,report:sample.b,priorReport:sample.a}),/相同/);
  for(const key of ['report','priorReport']){
    const p={...opt,report:sample.b,priorReport:sample.b};
    const stale=options(sample.source,sample.source);
    stale.texts[key==='priorReport'?0:2]+=' Different.';
    await assert.rejects(scan({...p,...stale}),/指纹/);
    for(const mutate of [r=>r.start++,r=>r.reference.threshold+=.00001,r=>{r.raw+=.01;r.reference.raw=r.raw;}]){
      const bad=structuredClone(sample.b);mutate(bad.research.windows[0]);
      await assert.rejects(scan({...p,[key]:bad}));
    }
  }
});

test('unscored words, different roles and missing alignments are distinct states',async()=>{
  const v=(await scan({...options(six,six),length:6})).view;
  assert.equal(v.matched,6);assert.equal(v.paired,0);assert.equal(v.counts[5],6);
  assert.equal(v.summary.coverage,null);assert.ok(checkTable(csv(v)));
  const a='## Introduction\n\n'+words(74),c='## Results\n\n'+words(74);
  const q=(await scan(options(a,c))).view;
  assert.equal(q.totals[5],74);assert.equal(q.counts[5],74);
  const p=await scan(options(words(75),words(75).replaceAll('field','time')));
  assert.equal(p.view.matched,0);assert.equal(p.view.counts[5],0);
  assert.equal(locate(p,33).reason,'unmatched');
});

test('unique on both sides, with changes in a gap between two exact runs left out',async()=>{
  const t=words(16),double=t+'\n\n'+t;
  for(const [a,c] of [[t,double],[double,t],[double,double]]){
    const y=pair(a,c);
    assert.ok(y.old.every(w=>w===-1));assert.ok(y.why.every(w=>w===1));
  }
  for(const gap of [' < ','\t',' $p=0$ ']){
    const a=t.replace('8 field9','8'+gap+'field9'),b=t.replace('8 field9','8 > field9');
    const z=pair(a,b);
    assert.equal(z.matched,14);
    assert.deepEqual([...z.old],Array.from({length:16},(_,i)=>i===7||i===8?-1:i));
    assert.equal(z.why[7],2);assert.equal(z.why[8],2);
    const result=await scan({...options(a,b),length:6});
    for(const r of result.view.ranges)if(r.prior>=0){
      const {oldWords:w,words:t}=result.view;
      assert.equal(a.slice(w[r.prior][0],w[r.prior+r.after-r.first-1][1]),b.slice(t[r.first][0],t[r.after-1][1]));
    }
  }
});

test('incompatible anchors are not resolved by picking a convenient occurrence',()=>{
  const source='Zero Red green blue black brown yellow. Red green blue black brown white.';
  const target='Zero Red green blue black brown white.';
  const m=pair(source,target);
  assert.ok(m.why.includes(3));assert.ok(m.old.slice(1,6).every(v=>v===-1));
  const rev=pair(target,source);
  assert.ok(rev.why.includes(3));assert.equal(rev.matched,m.matched);
});

test('same term in different neighbors, moved paragraphs, BOM, CRLF and astral characters',async()=>{
  const x='🔬 '+words(30)+'.',y='📄 '+words(35).replaceAll('field','gate')+'.';
  const a=x+'\n\n'+y,c=y+'\n\n'+x;
  const q=await scan(options('\ufeff'+a.replaceAll('\n','\r\n'),c));
  assert.equal(q.view.matched,65);
  const d=locate(q,36);
  assert.equal(d.current.line,3);assert.equal(d.old.line,1);
  assert.equal(a.slice(d.old.start,d.old.end),c.slice(d.current.start,d.current.end));
  assert.equal(d.current.column,11);assert.equal(d.old.column,11);
  assert.ok(checkTable(csv(q.view)));
});

test('one-word extension from 149 to 150 splits the previous window without double counting',async()=>{
  const q=await scan(options(words(149),words(150))),v=q.view;
  assert.equal(v.oldReadings.length,1);assert.equal(v.readings.length,2);
  assert.equal(v.matched,149);assert.equal(v.paired,149);
  assert.equal(v.totals[7],149);assert.equal(v.grid,null);
  assert.deepEqual(v.ranges.map(z=>[z.first,z.after]),[[0,75],[75,149],[149,150]]);
  assert.equal(v.summary.checked,150);
  assert.ok(checkTable(csv(v)));
});

test('abstract eligibility across 79/80 is a missing reading and figure selections use actual figure references',async()=>{
  const o=options(words(79),words(80));
  const v=(await scan({...o,profile:'abstract'})).view;
  assert.equal(v.counts[5],79);assert.equal(v.summary.checked,80);assert.equal(v.oldSummary.checked,0);
  assert.equal(v.grid,null);
  const f=(await scan({...options(words(89),words(90)),profile:'figure'})).view;
  assert.equal(f.oldReadings[0].role,'figure60');assert.equal(f.readings[0].role,'figure120');
  assert.equal(f.grid.length,2);
  assert.equal(f.totals[7],89);
});

test('change table is numeric or allowlisted and covers every current token exactly once',async()=>{
  const rows=csv((await scan(options())).view);
  assert.ok(isTable(rows));assert.ok(checkTable(rows));assert.ok(!rows.includes('Photon'));
  const failed=['=17','-1','D:\\x','0\r\n+,1','NaN','<b></b>'];
  const parts=rows.split('\r\n');
  for(let i=0;i<23;i++)for(const fake of failed){
    const a=parts[1].split(',');a[i]=fake;
    if((i===14||i===15||i===19||i===20)&&fake==='-1')continue;
    const bad=[parts[0],a.join(','),...parts.slice(2)].join('\r\n');
    assert.equal(isTable(bad),false,'column '+i);
  }
  for(const t of [rows.replace('entered','left'),rows.replace('above','no-reference'),rows.replace('entered','not_aligned'),
    rows+parts[1]+'\r\n',rows.slice(0,-1),parts[0]+'\r\n\r\n',null])assert.equal(isTable(t),false);
});

test('mixed methods and identical inputs with differing margins get distinct explanations',()=>{
  const a={id:0,first:0,after:70,state:'above',engine:'desklib',ref:'short',role:'figure60',raw:2,threshold:1};
  const sample={measured:[{text:'same window'}]};
  assert.deepEqual(compare(a,{...a,engine:'contrast'},sample,sample),[5,6]);
  assert.deepEqual(compare(a,{...a,raw:1,state:'at-or-below'},sample,sample),[2,10]);
  assert.deepEqual(compare(a,a,sample,sample),[3,11]);
  assert.deepEqual(compare(a,{...a,after:73},sample,sample),[3,8]);
});

test('invalid options and empty inputs are rejected before analysis',async()=>{
  for(const override of [{domain:'opt'},{profile:'root'},{length:3},{budget:'p10'},{texts:[prior,null,'']},
      {texts:['\0',null,next]},{texts:['\udc00',null,next]},{texts:[]}])await assert.rejects(scan({...options(),...override}));
});
