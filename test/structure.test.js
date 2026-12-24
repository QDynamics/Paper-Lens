'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const {structure}=require('../lib/structure');
const {protect,tokenize}=require('../lib/prose');
const {local}=require('../lib/detect');
const cases=require('./fixtures/generated.json');

function check(source,format,profile){
  const d=structure(source,format,profile);
  assert.equal(d.masked.length,source.length);
  assert.equal(d.visible.length,source.length);
  assert.deepEqual(d.tokens.map(w=>source.slice(w.start,w.end)),tokenize(d.masked));
  for(const xs of [d.tokens,d.sentences,d.paragraphs,d.sections]){
    for(const [i,row] of xs.entries()){
      assert.ok(row.start>=0&&row.end<=source.length&&row.start<row.end);
      if(i>0)assert.ok(row.start>=xs[i-1].end);
      assert.ok(source.slice(row.start,row.end).isWellFormed());
    }
  }
  assert.equal(d.sections.reduce((s,x)=>s+x.n,0),d.tokens.length);
  for(const s of d.sentences){
    assert.ok(s.n>0);
    assert.ok(s.start<=d.tokens[s.first].start&&s.end>=d.tokens[s.first+s.n-1].end);
  }
  return d;
}

test('B5 and E5 retain exactly their token sequence through extreme line breaks',()=>{
  for(const sample of cases){
    const a=local(sample.text),b=local(sample.text.replaceAll(' ','\r\n\r\n'));
    assert.deepEqual(tokenize(a.masked),tokenize(b.masked),sample.id);
    assert.equal(a.meanRank,b.meanRank,sample.id);
    check(sample.text);
  }
});
test('TeX references, nested captions and protected regions keep UTF-16 positions',()=>{
  const src=['\\documentclass{article}','\\begin{document}','% \\section{Fake}',
    '\\begin{abstract}We infer the phase from two traces.\\end{abstract}',
    '\\section*{Introduction}','📊 We compare Eq.~\\eqref{eq:echo} with Fig.~\\ref{fig:p}(b).',
    'Earlier work \\citep[see {also}][p. 4]{Jones,Chen} reports a different shift.',
    '\\begin{equation}t = u+v.\\label{eq:echo}\\end{equation}',
    '\\subsection{Two sensors}','If the pump stays off, both sensors agree.',
    '\\begin{figure*}\\includegraphics[width=.5\\linewidth]{sub/a.png}\\caption[short]{Measured \\emph{time} under fixed power.}\\label{fig:p}\\end{figure*}',
    '\\end{document}','\\section{Discard me}'].join('\r\n');
  const d=check(src);
  assert.deepEqual(d.sections.map(s=>s.kind),['abstract','introduction','introduction']);
  assert.deepEqual(d.refs.map(r=>r.key),['eq:echo','fig:p']);
  assert.equal(d.refs[1].panel,'b');
  assert.deepEqual(d.citations.filter(c=>c.key!=='p. 4').map(x=>x.key),['Jones','Chen']);
  assert.equal(d.equations[0].labels[0],'eq:echo');
  assert.equal(d.figures[0].images[0].file,'sub/a.png');
  assert.equal(d.figures[0].key,'fig:p');
  assert.equal(d.sentences.find(s=>s.text.includes('pump')).conditions.length,1);
  assert.ok(!/Fake|Discard|Jones|linewidth|png/.test(d.masked));
});
test('Markdown, plain text headings, named and numbered panels, references and code',()=>{
  const s=['# Abstract','The probe uses a reference channel.','## 1. Introduction','An earlier sensor [7] lost contrast.',
    '### Readout','We switch off the drive.','## Results','In Fig. 3(a), the peak moves to the left.',
    'Figure 3: (a) Peak height at zero field. (b) Width of the resonance.',
    '```tex','\\section{secret}','```','## References','[7] Work on sensors.'].join('\n');
  const d=check(s);
  assert.equal(d.sections.length,4);
  assert.equal(d.sections[2].kind,'introduction');
  assert.equal(d.refs[0].panel,'a');
  assert.equal(d.figures.length,1);
  assert.ok(!d.masked.includes('Work on sensors'));
  assert.equal(check('Abstract: We measured a signal.\n\nIntroduction\nPrior work was inconclusive.').sections.length,2);
  assert.equal(check('A single opening paragraph.','auto','introduction').sections[0].kind,'introduction');
});
test('dollar masking skips editorial comments and preserves subsequent sections',()=>{
  const sample='We use $x=\n\n\\alpha+\\beta$ here. % $ unmatched\nWe keep $y$ fixed. '+String.raw`\section{Data}`+' Values cost $6 and $9 each.';
  const m=protect(sample,'latex');
  assert.equal(m.text.length,sample.length);
  assert.deepEqual(tokenize(m.text),['We','use','here','We','keep','fixed','Values','cost','6','and','9','each']);
  const d=check(sample);
  assert.equal(d.equations.length,2);
});
test('single-letter sample names end sentences, but figure abbreviations and decimals do not',()=>{
  const x=check('Fig. 2 shows 3.7 ns for sample A. It shows 8.4 ns for sample B. We repeat the test.');
  assert.equal(x.sentences.length,3);
});
test('empty, fragments, unknown citation and unbalanced markup',()=>{
  for(const s of ['', ' % ignored\n','\\begin{equation}x\\end{equation}','\\section{Test}\n% no text','[1, '.repeat(500),'unfinished $G and data','\\ref{dangling} follows.','🥼💡 A sensor.'])check(s,'latex');
});

test('spaced abbreviations, dotted figure references and inline formula punctuation keep their sentence',()=>{
  const source='The source, i. e. a cavity, emits pairs. Figure. 3a shows the spectrum. We tested C. elegans twice. We insert $x. y$ here. We repeat the fit.';
  const d=check(source,'plain','results')||structure(source,'plain','results');
  assert.equal(d.sentences.length,5);
  assert.match(d.sentences[0].text,/emits pairs/);
  assert.match(d.sentences[1].text,/Figure\. 3a/);
  assert.match(d.sentences[3].text,/here\./);
});
test('two inequalities preserve intermediate prose in the scientific view',()=>{
  const d=structure('When the noise level is < 1 we retain the sample. The second level is > 3. This <em>condition</em> matters.','plain');
  assert.match(d.masked,/retain the sample/);
  assert.doesNotMatch(d.masked,/<em>/);
  assert.match(d.masked,/condition/);
  assert.equal(d.sentences.length,3);
});

test('quoted TeX terms survive inline-code protection, and dotted panel labels stay in prose',()=>{
  const q="A `signal' can refer to visibility or to a `field'. The ``echo'' in this case means a return peak. `hidden_variable` is code.";
  for(const format of ['auto','latex','plain']){
    const d=structure(q,format);
    assert.match(d.masked,/signal' can refer to visibility/);
    assert.match(d.masked,/echo'' in this case/);
    assert.ok(!d.masked.includes('hidden_variable'));
  }
  const d=structure('Figure 3.D shows a loss of coherence.\nFigure 3. (d) Ramsey fringes.');
  assert.equal(d.figures.length,1);
  assert.equal(d.sentences[0].kind,'body');
  assert.equal(d.sentences[0].refs[0].panel,'d');
  assert.equal(d.sentences[0].refs[0].number,'3');
});
