'use strict';
const test=require('node:test');
const assert=require('node:assert/strict');
const {protect,metrics,features,abstractRange}=require('../lib/prose');
const {review,style,model}=require('../lib/review');
const fs=require('node:fs');
const path=require('node:path');
require('./panel.cjs');
require('./detector.cjs');
require('./connector.cjs');

test('the two writing examples in the audit prompt review without inventing facts',()=>{
  const a=review('The results of our analysis highlight the importance of considering the potential impact of formatting on AI detection outcomes. In particular, a change in classification was observed in 77 out of the 13,773 pairs examined following the insertion of blank lines.');
  assert.deepEqual(a.notes.map(n=>n.kind),['evidence','evidence']);
  assert.ok(a.notes.every(n=>n.fix===null));
  const b=review('At a 1% false-positive rate, the detector demonstrated a high level of effectiveness across both the original and paraphrased abstract datasets.');
  assert.equal(b.notes[0].title,'Quantify the comparison');
  assert.deepEqual(review('We compared 13,773 pairs of passages that differed only in their paragraph breaks. In 77 pairs, the two versions received different classifications.').notes,[]);
});
test('no editorial ban on We, em dashes, significant alone or moreover',()=>{
  assert.equal(review('Moreover, we show that the bound is tight — significant at the stated level.').notes.length,0);
});
test('guard the data range and the model shape',()=>{
  for(const n of [0,1,89,90,180,250,251,501]) {
    const m=review('phase '.repeat(n));
    assert.equal(m.m.n,n);
    assert.equal(m.benchmark!==null,n>=90&&n<=250);
    if(m.benchmark)assert.ok(m.benchmark.index>=0 && m.benchmark.index<=100);
  }
  assert.deepEqual(Object.keys(features(metrics(''))),model.names);
  assert.equal(model.names.length,48);
  assert.equal(model.b.length,49);
  for(const k of ['low','high'])assert.ok(model[k].every((v,i,a)=>!i||v>a[i-1]));
});
test('no score change from spaces, wrapping or paragraph breaks in plain prose',()=>{
  const text='We measured the sensor response under a fixed reference field. '.repeat(12);
  const a=review(text),b=review('   '+text.replaceAll(' ','\r\n\r\n \t'));
  assert.deepEqual(a.benchmark,b.benchmark);
  assert.equal(a.m.n,b.m.n);
});
test('TeX math, comments, citations, macros, verbatim and CRLF offsets',()=>{
  const source=[
    '\\documentclass{article}',
    '\\title{In order to demonstrate}',
    '\\begin{document}',
    'We found $\\text{in order to}$, \\(\\text{in order to}\\), and \\cite[see {x}]{in order to}.',
    '\\begin{align*}a=\\text{in order to}\\end{align*}',
    '\\[\\text{in order to}\\]',
    '\\verb|in order to|',
    '\\ref{in order to} % in order to',
    'At 3\\% 📊, we utilized the \\emph{same} state.',
    '\\end{document}',
    'In order to'
  ].join('\r\n');
  assert.equal(protect(source).text.length,source.length);
  const {notes}=review(source);
  assert.equal(notes.length,1);
  assert.equal(notes[0].start,source.indexOf('we utilized'));
  assert.equal(source.slice(notes[0].start,notes[0].end),'we utilized');
  assert.equal(notes[0].fix,'we used');
});
test('never replace a phrase in Markdown code or a link destination',()=>{
  const source='```tex\nIn order to\n```\n`In order to` [ref](in order to)\n\nIn order to work.';
  const a=review(source);
  assert.equal(a.notes.length,1);
  assert.equal(a.notes[0].start,source.lastIndexOf('In order to'));
});
test('select only a complete abstract, protecting surrounding markup',()=>{
  const body='We tested a sensor. % \\end{abstract}\r\nIt worked.';
  const source='Introduction.\r\n \\begin{abstract}\r\n  '+body+'\r\n\\end{abstract}\r\nBody.';
  const [a,b]=abstractRange(source);
  assert.equal(source.slice(a,b),body);
  assert.equal(abstractRange('\\begin{abstract} unfinished'),null);
  assert.equal(abstractRange('% \\begin{abstract} ignored \\end{abstract}'),null);
  assert.equal(abstractRange('\\begin{abstract} \\end{abstract}'),null);
});
test('fixes are ordered, nonoverlapping, and retain determiners and case',()=>{
  const {notes}=review('The majority of the trials failed. We performed an analysis of the majority of samples in order to explain this.');
  assert.deepEqual(notes.map(n=>n.fix),['Most of','We analyzed','most','to']);
  assert.ok(notes.every((n,i)=>!i||n.start>=notes[i-1].end));
  assert.equal(review('We measured this in $A$ order to test.').notes.length,0);
});
test('common scientific abbreviations and decimals do not split a sentence',()=>{
  assert.equal(metrics('Fig. 2 shows a value of 0.235. We estimated the rate in Eq. 12.').lines.length,2);
  assert.equal(style(metrics('We tested a sample. We tested another.'))['Sentences starting with “We”'],'100.0%');
});
test('long sentences and repeated openings lead to review prompts',()=>{
  assert.equal(review('We measured one. We measured two. We measured three.').notes[0].kind,'flow');
  assert.equal(review('The sensor '+ 'recorded a value under fixed conditions '.repeat(8)+'.').notes[0].fix,null);
});
test('validation counts reconcile with the five folds and both histograms',()=>{
  const v=model.validation;
  for(const [i,k] of ['below','above'].entries()) {
    assert.equal(v.folds.reduce((s,f)=>s+f[k],0),v[k]);
    assert.equal(v.bins[i].reduce((s,n)=>s+n,0),v[k]);
  }
  assert.equal(v.bins[0].slice(5).reduce((s,n)=>s+n),v.below_scoring_50_or_more);
  assert.equal(v.bins[1].slice(0,5).reduce((s,n)=>s+n),v.above_scoring_under_50);
});
test('the HTML bundles the same model and permits only its hashed script',()=>{
  const html=fs.readFileSync(path.join(__dirname,'../dist/Paper Lens.html'),'utf8');
  assert.ok(html.includes(fs.readFileSync(path.join(__dirname,'../lib/model.json'),'utf8').trim()));
  const code=html.match(/<script>([\s\S]+?)<\/script>/)[1];
  const sha=require('node:crypto').createHash('sha256').update(code).digest('base64');
  assert.ok(html.includes("script-src 'sha256-"+sha+"'"));
  assert.doesNotMatch(code,/\b(?:fetch|XMLHttpRequest|WebSocket|localStorage|indexedDB|sendBeacon)\b/);
});
