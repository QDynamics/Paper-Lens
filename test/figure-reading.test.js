'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const {structure}=require('../lib/structure');
const {readings}=require('../lib/figure-reading');
const {analyze,compactReview,makeRunner}=require('../lib/manuscript');
const {createReport}=require('../lib/audit');
const scan=(text,format='auto')=>readings(structure(text,format,'auto'));
const first=s=>scan(s)[0]?.choices[0];
test('focus links a Unicode source sentence to a separate figure reference and its caption',()=>{
  const t='Δ 🧪 Fig. 2b plots the transmitted intensity. The red trace rises\nby 8 mV near the crossing.\n\nFigure 2. Signal versus delay.';
  const a=first(t),r=a.references[0];
  assert.equal(a.distance,1);
  assert.equal(a.role,'trend');
  assert.equal(t.slice(a.focus.start,a.focus.end),'rises');
  assert.equal(t.slice(r.start,r.end),'Fig. 2b');
  assert.equal(r.panel,'b');
  assert.equal(t.slice(r.caption.start,r.caption.end),'Signal versus delay.');
  assert.ok(t.slice(a.start,a.end).startsWith('The red trace'));
});
test('statement can point forward to a figure only with a linking phrase',()=>{
  const t='Both samples have a strong peak at resonance. This is illustrated in Figure 7.';
  const c=first(t);
  assert.equal(c.distance,-1);
  assert.equal(c.references[0].figure,null);
  assert.equal(scan(t.replace('This is illustrated in Figure 7.','Figure 7 depicts the apparatus.')).length,0);
});
test('stop at paragraph, table, and figure boundaries',()=>{
  for(const t of ['Figure 4 plots the signal.\n\nThe loss increases with temperature.',
    'Figure 4 lists the selected delays. Table 2 confirms that the error grows. The peak falls.',
    'The rate falls near zero.\n\nThe probe in Fig. 1 is a single spin.',
    'Figure 9. The rates fall with delay.','Table 3 shows that the rates rise.',
    'The schematic in Fig. 4 shows the detector. We assume the field rises linearly.',
    'The solid markers in Fig. 2 correspond to the higher than expected count.',
    'Fig. 3 illustrates our calculation. We chose the frequency due to noise in the reference.']){
    assert.deepEqual(scan(t),[],t);
  }
  const a=first('Fig. 4 plots the power. Figure 8 shows that the peak is unchanged.');
  assert.equal(a.references[0].number,'8');
});
test('three possible readings give two navigable links and retain conditions for review',()=>{
  const t='Figure 6 shows the fluorescence. We observe that both signals remain constant. The rate then rises. Our results suggest that cooling matters.';
  const r=scan(t)[0];
  assert.equal(r.choices.length,2);
  assert.equal(r.choices[0].sentence,1);
  assert.equal(r.choices[1].role,'inference');
  for(const v of r.choices){
    assert.ok(v.review&&v.focus.start>=v.start&&v.focus.end<=v.end);
    assert.ok(!('weight' in v)&&!('probability' in v)&&!('score' in v));
  }
});
test('TeX labels link the source without inventing a number or interpreting an image',()=>{
  const t=String.raw`\section{Results}
For both samples, Fig.~\ref{fig:delay} shows that the signal decays. % the loss is higher
\begin{figure}
\caption{Amplitude and time.}\label{fig:delay}
\end{figure}`;
  const a=scan(t,'latex')[0].choices[0];
  assert.equal(a.references[0].key,'fig:delay');
  assert.equal(a.references[0].figure,0);
  assert.ok(a.end<=t.indexOf('%'));
  assert.ok(!first('A rise is expected (Fig. 5).'));
});
test('an ambiguous reference never opens an arbitrary caption',()=>{
  const t='Fig. 3 shows that leakage rises.\n\nFigure 3. First measurement.\n\nFigure 3. Second measurement.';
  const x=first(t).references[0];
  assert.equal(x.figure,null);
  assert.equal(x.ambiguous,true);
  assert.ok(!x.caption);
});
test('web worker refreshes after edits and reports matching evidence without stale excerpts',()=>{
  const source='Results\nFigure 3 plots both lines. The blue trace % PRIVATE_GLOSS\n rises by 3 mV at the last sample.\n\nFigure 3. Delay scan.';
  const runner=makeRunner();
  const {result}=runner({id:10,text:source,format:'latex',options:{}});
  const r=result.figureReadings[0].choices[0];
  assert.equal(r.distance,1);
  assert.ok(result.figureExcerpts[r.sentence].includes('rises'));
  assert.ok(!JSON.stringify(result.figureExcerpts).includes('PRIVATE_GLOSS'));
  const rep=createReport({source,result,blocks:result.blocks});
  const v=rep.science.figureReadings[0].choices[0];
  assert.equal(v.line,2);
  assert.equal(v.focus.line,3);
  assert.equal(v.references[0].caption.line,5);
  assert.ok(!JSON.stringify(rep).includes('PRIVATE_GLOSS'));
  assert.ok(!JSON.stringify(rep.science.figureReadings).includes('blue trace'));
  assert.equal(rep.science.figureReadingStudy.located,23);
  const later=runner({id:11,text:source.replace('Figure 3 plots both lines.','Two lines.'),format:'latex',options:{}});
  assert.equal(later.result.figureReadings.length,0);
  assert.deepEqual(later.result.figureExcerpts,{});
});
test('a figure reading does not change the output of the provenance classifier',()=>{
  const source='The line in Fig. 2 rises. '+('The trace was sampled for four repetitions. '.repeat(15));
  const normal=compactReview(analyze(source));
  const clean=createReport({source,result:normal,blocks:normal.blocks});
  normal.figureReadings=[];
  const hidden=createReport({source,result:normal,blocks:normal.blocks});
  assert.deepEqual(hidden.research,clean.research);
  assert.deepEqual(hidden.archive,clean.archive);
  assert.ok(clean.science.figureReadings.length);
});
