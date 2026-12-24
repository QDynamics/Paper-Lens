'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const {analyze,compactReview}=require('../lib/manuscript');
const {createReport}=require('../lib/audit');
const {explain}=require('../lib/reading-links');
const history=require('../lib/reading-reference.json');
const result=require('../research/v2/measurement/reading-comparison.json');
const source='# Manuscript 🪶\n\n## Abstract\nWe ask whether the probes distinguish the two fields. We use repeated rotations on the sensor. We find a smaller shift than in the reference array. A second pulse cancels the static phase because it reverses the sign of the coupling. At room temperature the splitting reaches 2 kHz.\n\n## Introduction\nThe technique has attracted interest due to its broad applications. Previous studies resolved the center frequency. Whether the pump shifts the resonance remains unknown. The drive must be stable. Here we use an echo. The second pulse reverses the phase and suppresses noise.\n\n## Results\nFigure 3 shows the shift versus delay. It may be due to heating. The resonance is split by the applied field.';
const complete=analyze(source);
const section=(kind,a=complete)=>a.checks.map.find(s=>s.kind===kind);
const lookup=(kind,role)=>section(kind).questions.find(q=>q.role===role);
test('mechanism, unresolved question, restriction and earlier result have separate links',()=>{
  for(const [kind,role,id] of [['abstract','Method',1],['abstract','Baseline',2],['abstract','Mechanism',3],
    ['abstract','Quantitative result',4],['introduction','Prior work',6],['introduction','Gap',7],
    ['introduction','Limitation',8],['introduction','Contribution',9],['introduction','Mechanism',10]]){
    const x=lookup(kind,role);
    assert.equal(x.ids[0],id,role);
    assert.equal(x.clues[0].sentence,id);
    assert.ok(x.basis[0]);
  }
  assert.ok(!lookup('introduction','Mechanism').ids.some(i=>[5,7,8].includes(i)));
  assert.deepEqual(lookup('body','Causal claim').ids,[13]);
  assert.equal(lookup('body','Comparison').ids.length,0);
  assert.ok(lookup('body','Interpretation').ids.includes(12));
});
test('a noun drive does not make a causal claim, and a hypothesized cause is kept distinct',()=>{
  const input='Fig. 3 shows the microwave drive. It could be due to thermal noise. The transmitted power is strongly reduced by absorption.';
  const z=section('body',analyze(input));
  assert.deepEqual(z.questions.find(q=>q.role==='Causal claim').ids,[2]);
  assert.ok(z.questions.find(q=>q.role==='Interpretation').ids.includes(1));
});
test('cue location follows compacted text through Unicode, an earlier hidden keyword and a physical line break',()=>{
  const t='\\section{Introduction}\nAn optical signal 🪶 $\\text{is split by}$ is split\nby an alternating field.';
  const a=analyze(t);
  const cue=section('introduction',a).questions.find(q=>q.role==='Mechanism').clues[0];
  assert.equal(cue.focus,'cue');
  assert.equal(t.slice(cue.start,cue.end),'is split\nby');
  assert.equal(cue.start,t.lastIndexOf('is split'));
  const unavailable=explain('Mechanism',{start:0,end:5,id:3,text:'other'},{},'hello',{match:/hello/.exec('hello'),reason:'Check role'});
  assert.deepEqual(unavailable,{start:0,end:5,focus:'sentence',sentence:3,reason:'Check role'});
});
test('private reports include the same cue positions, sentence identifiers and actual evaluation denominators',()=>{
  const report=createReport({source,result:compactReview(complete),blocks:complete.blocks});
  const s=report.document.sentences;
  for(const {questions} of report.science.reading)for(const q of questions){
    assert.deepEqual(q.historical,history.prompts[q.role]);
    assert.equal(q.clues.length,Math.min(3,q.ids.length));
    for(const [j,c] of q.clues.entries()){
      const v=s[c.sentence];
      assert.equal(c.sentence,q.ids[j]);
      assert.ok(c.start>=v.start&&c.end<=v.end&&c.end>c.start);
      assert.equal(c.line,source.slice(0,c.start).split('\n').length);
      assert.ok(c.reason);
    }
  }
  assert.equal(result.admitted,true);
  assert.ok(Object.values(result.criteria).every(Boolean));
  assert.deepEqual(history.overall.first,[184,266]);
  assert.deepEqual(history.overall.abstain,[49,54]);
  assert.deepEqual(history.prompts['Causal claim'].first,[4,11]);
  assert.equal(report.science.readerStudy.study,history.study);
  assert.equal(result.held.pointers.wrong,0);
});
