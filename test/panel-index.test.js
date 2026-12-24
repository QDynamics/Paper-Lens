'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const {analyze,compactReview,makeRunner}=require('../lib/manuscript');
const {createReport}=require('../lib/audit');
const {inspect}=require('../lib/abstract-scan');
const {parseSource}=require('../lib/typesetting');
const {panelIndex}=require('../lib/panel-index');
const fixture=fs.readFileSync(path.join(__dirname,'../examples/panels.md'),'utf8');
const references=s=>panelIndex(parseSource(s,'auto'));
const take=(s,r)=>s.slice(r.start,r.end);
test('figure lists and ranges retain every panel and the exact caption',()=>{
  const rows=references(fixture);
  assert.equal(rows.length,7);
  const pair=rows.filter(r=>r.group==='main:2:b');
  assert.deepEqual(pair.map(r=>r.origin),['named','listed']);
  assert.equal(take(fixture,pair[0].numberSource),'Fig. 2(a)');
  assert.equal(take(fixture,pair[0].reference),'Panel B');
  assert.equal(pair[0].caption,undefined);
  assert.equal(take(fixture,pair[1].reference),'Fig. 2(a) and (b)');
  assert.match(take(fixture,pair[1].caption),/^Background counts/);
  assert.match(take(fixture,pair[0].after),/^With no drive/);
  const b=rows.find(r=>r.group==='main:3:b');
  assert.equal(b.origin,'range');
  assert.equal(take(fixture,b.reference),'Fig. 3(a–c)');
  assert.match(take(fixture,b.caption),/^Coincidences at the second/);
});
test('only explicit panel mentions can carry an earlier unambiguous number',()=>{
  for(const s of [
    'See Fig. 2a. The blue curve is brighter.',
    'See Fig. 2a. Panel B has a dip. See Fig. 3a.',
    'See Fig. 2a.\n\nPanel B has a dip.',
    'See Fig. 2a and Table 1. Panel B has a dip.',
    'See Fig. 2a. Panels B and D have a peak.',
    'See Fig. 2a. Panel B and C are red.',
    'See Fig. 2a and Fig. 3c. Panel B has a dip.'
  ])assert.ok(!references(s).some(r=>r.numberSource||r.sentence===1),s);
  const one=references('See Fig. 2a. The curve in panel B is steeper.');
  assert.equal(one[1].panel,'b');
  assert.equal(one[1].check,true);
});
test('no automatic caption on ambiguous references or supplementary numbering',()=>{
  const t='See Fig. 2(a).\n\nSee Supplementary Fig. 2(a).\n\nFigure 2(a): Main trace.';
  const m=references(t);
  assert.equal(m[0].group,'main:2:a');assert.ok(m[0].caption);
  assert.equal(m[1].group,'supplement:2:a');assert.equal(m[1].caption,undefined);
  assert.ok(references(t+'\n\nFigure 2(a): Repeated trace.').every(r=>!r.caption));
});
test('a label inside a subfigure follows its own caption and skips comments',()=>{
  const t=String.raw`% Fig. 12a
\section{Results}
See Fig.~\ref{fig:probe} for the echo. The amplitude decays.
\begin{figure}
\begin{subfigure}{0.4\linewidth}\caption{Drive on}\label{fig:drive}\end{subfigure}
\begin{subfigure}{0.4\linewidth}\caption{Drive off}\label{fig:probe}\end{subfigure}
\caption{Both detectors}\label{fig:both}
\end{figure}`;
  const m=references(t);
  assert.equal(m.length,1);assert.equal(m[0].panel,'b');
  assert.equal(take(t,m[0].caption),'Drive off');
  assert.equal(take(t,m[0].reference),'\\ref{fig:probe}');
  assert.equal(m[0].check,true);
});
test('insufficient cards deep-link matching panels without implying a numerical result',()=>{
  const x=analyze(fixture,'auto').checks.findings.filter(r=>r.rule==='figure-link');
  assert.deepEqual(x.map(r=>r.status),Array(3).fill('insufficient'));
  assert.deepEqual(x.map(r=>r.evidence.length),[1,2,1]);
  assert.match(take(fixture,x[0].evidence[0]),/^Coincidences per interval/);
  assert.equal(take(fixture,x[2].anchor),'Fig. 3(a–c)');
  assert.match(x[2].evidence[0].label,/3\(b\)/);
  const s='In Fig. 3(a) the estimate doubles.\n\nFigure 3(b): An unrelated run.';
  assert.equal(analyze(s,'auto').checks.findings.find(r=>r.rule==='figure-link').evidence.length,0);
});
test('guard a measurement, a determiner, and a mixed-case inset from turning into extra panels',()=>{
  for(const t of ['In Fig. 2b, a peak appears.','In Fig. 2A-c the loss changes.','We used Fig. 2(a) and 2 ms pulses.','In Fig. 3a and a control we saw no signal.']){
    assert.equal(references(t).length,1,t);
  }
  const l=references('Figs. 1(a), (b) and 2(c) also show the distribution.');
  assert.deepEqual(l.map(x=>x.number+x.panel),['1a','1b','2c']);
});
test('the worker and audit agree on UTF-16 offsets and reset stale mentions',()=>{
  const t='# \u{1F52C} Title\r\n\r\n'+fixture.replace(/\r?\n/g,'\r\n');
  const result=analyze(t,'auto'),run=makeRunner(),worker=run({id:6,text:t,format:'auto'}).result;
  assert.deepEqual(result.panelMentions,worker.panelMentions);
  assert.deepEqual(run({id:7,text:'No marker.',format:'auto'}).result.panelMentions,[]);
  const b=inspect(result.blocks);
  for(const view of [result,compactReview(result)]){
    const m=createReport({source:t,blocks:b,result:view}).science.panelMentions;
    assert.equal(m.entries.length,7);
    assert.doesNotMatch(JSON.stringify(m),/counts per interval|drive|temperature/);
    for(const r of m.entries){
      assert.equal(t.slice(0,r.reference.start).split('\n').length,r.reference.line);
      assert.ok(r.reference.start>=r.start&&r.reference.end<=r.end);
    }
  }
});
