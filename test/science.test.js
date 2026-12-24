'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const {structure}=require('../lib/structure');
const {science}=require('../lib/science');
const {parseData}=require('../lib/datasets');
const {quantities,compare}=require('../lib/quantities');
const pairs=require('./fixtures/discourse-pairs.json');
const extra=require('./fixtures/role-checks.json');
const {check}=require('../research/v2/review-qa.cjs');
for(const fixture of extra)test('independent check · '+fixture.key,()=>{
  const result=check(fixture);
  assert.ok(result.pass,JSON.stringify(result));
});
const audit=(source,data=[])=>{
  const d=structure(source);
  const result=science(d,data);
  const select=(rule)=>result.findings.filter(r=>r.rule===rule);
  for(const f of result.findings){
    assert.ok(f.title&&f.why&&f.action&&f.scope);
    assert.ok(f.rule&&f.channel&&f.status);
    assert.ok(d.sentences[f.sentence]&&d.paragraphs[f.paragraph]&&d.sections[f.section]);
    for(const r of [f.anchor,...f.evidence]){
      if(r.external!=null){assert.ok(data[r.external]);continue;}
      assert.ok(Number.isInteger(r.start)&&r.start>=0&&r.end>r.start&&r.end<=source.length&&source.slice(r.start,r.end).isWellFormed());
    }
  }
  return {...result,doc:d,select,quote:f=>source.slice(f.anchor.start,f.anchor.end)};
};
const expected=[
  ['scope-count','supported','conflict','all test cases'],
  ['antecedent',null,'review','this ambiguity'],
  ['object-order','supported','conflict','longer'],
  ['figure-comparison','supported','conflict','falls'],
  ['figure-comparison','supported','conflict','decreases'],
  ['inference-strength',null,'insufficient','confirms'],
  [null,null,null,null]
];
for(const [i,p] of pairs.entries())test(p.id+' · '+p.focus,()=>{
  const [rule,a,b,where]=expected[i];
  for(const [k,outcome] of [['a',a],['b',b]]){
    const src=p.source.replace('{{change}}',p[k]).replace('{{other}}',p['other'+k.toUpperCase()]);
    const r=audit(src);
    if(outcome===null)assert.equal(r.findings.length,0);
    else {
      const m=r.select(rule);
      assert.equal(m.length,1);
      assert.equal(m[0].status,outcome);
      if(k==='b')assert.equal(r.quote(m[0]),where);
      if(m[0].channel==='evidence')assert.ok(m[0].evidence.length);
    }
  }
});

test('new sample size, inclusive limit, explicit denominator and an incomplete list',()=>{
  const source='Abstract\nIn COUNT devices the absolute detuning is at most 4 kHz.\n\nResults\nThe detuning values for the four devices were 3.5, 4, 4.6 and 8.1 kHz.';
  for(const [word,expected] of [['two of the four','supported'],['every','conflict'],['all','conflict'],['three','conflict']]){
    const a=audit(source.replace('COUNT',word)).select('scope-count')[0];
    assert.equal(a.status,expected);
    assert.match(a.why,/2 of 4/);
  }
  assert.equal(audit(source.replace('COUNT','all').replace('4.6 and 8.1','4.6')).select('scope-count')[0].status,'insufficient');
});
test('missing body, changed range and type of physical evidence',()=>{
  const abstract='Abstract\nWe experimentally demonstrate a stable phase estimate for all pulse widths.';
  assert.equal(audit(abstract).select('abstract-alone')[0].status,'insufficient');
  const r=audit(abstract+'\n\nResults\nThe stable phase estimate holds only for weak driving in numerical simulations only. No hardware was tested.');
  assert.equal(r.select('evidence-type')[0].status,'conflict');
  assert.equal(r.select('scope-omission')[0].status,'conflict');
  assert.equal(r.map[0].kind,'abstract');
  assert.ok(r.map[0].questions.some(x=>x.ids.length));
});
test('valid reordered contribution first, and reference to a missing premise',()=>{
  const s='# Introduction\nWe present a pulse sequence that isolates magnetic drift. Earlier work measured only total drift [4]. The unresolved question is how to distinguish magnetic drift from laser drift. Alternating the pulse order cancels the laser drift.';
  const a=audit(s);
  assert.equal(a.findings.length,0);
  assert.equal(a.map[0].questions.find(x=>x.role==='Prior work').ids[0],1);
  const broken=audit(s.replace('We present','To address this limitation, we present'));
  assert.ok(broken.select('antecedent').length);
});
test('two named objects, SI conversion, missing order in error bounds and separated measurements',()=>{
  const pair='Results\nDevice X had a lifetime of 0.008 ms and device Y had a lifetime of 12 μs. Device Y had a longer lifetime than device X.';
  assert.equal(audit(pair).select('object-order')[0]?.status,'supported');
  assert.equal(audit(pair.replace('longer','shorter')).select('object-order')[0]?.status,'conflict');
  assert.equal(audit(pair.replace('0.008','0.008 ± 0.006')).select('object-order')[0]?.status,'insufficient');
  const a=audit('Results\nThe times for sample L and sample R were 9 and 6 ns, respectively. Sample R was slower than sample L.');
  assert.equal(a.select('object-order')[0]?.status,'conflict');
  const q=quantities('At 0.003 ms the mean was 3 μs. We find 12 ± 3 ns at 2.5 MHz.');
  assert.equal(q.length,4);
  assert.equal(compare(q[0],q[1]),0);
  assert.equal(compare(q[1],q[3]),null);
});
test('one unresolved confound and a properly qualified interpretation',()=>{
  const line='Discussion\nThe measured rate rose with the laser power. This proves that heating caused the loss. We cannot exclude charge drift.';
  assert.equal(audit(line).select('inference-strength')[0].status,'insufficient');
  assert.equal(audit(line.replace('proves','suggests')).select('inference-strength').length,0);
  assert.equal(audit(line.replace('This proves','This does not prove')).select('inference-strength').length,0);
});
test('named panel stays attached through reordered captions, unknown panel abstains',()=>{
  const doc='## Results\nAs Fig. 7(b) shows, visibility drops with temperature.\nFigure 7: (b) Visibility falls from 0.6 to 0.4. (a) Visibility rises from 0.4 to 0.6.';
  const a=audit(doc).select('figure-comparison')[0];
  assert.equal(a.status,'supported');
  assert.equal(a.panel,'b');
  assert.equal(a.scope,'Caption only');
  assert.equal(audit(doc.replace('7(b)','7(a)')).select('figure-comparison')[0]?.status,'conflict');
  assert.equal(audit(doc.replace('7(b)','7(c)')).select('figure-link')[0].status,'insufficient');
});
test('mixed trends, schematic and missing data must not certify a trend',()=>{
  const doc='Results\nThe signal rises in Fig. 4.\nFigure 4: Signal values are 2, 8 and 5.';
  assert.equal(audit(doc).select('figure-comparison')[0]?.status,'insufficient');
  assert.equal(audit(doc.replace('rises','rises monotonically')).select('figure-comparison')[0]?.status,'conflict');
  assert.equal(audit(doc.split('Figure 4:')[0]).select('figure-link')[0]?.status,'insufficient');
  assert.equal(audit(doc.replace('Signal values','Schematic. Signal values')).select('figure-link')[0]?.status,'insufficient');
});
const csv='figure,panel,series,x,y,error,xLabel,xUnit,yLabel,yUnit,xScale,yScale\n2,a,cold,1,20,0.3,delay,ms,power,mW,linear,linear\n2,a,cold,3,30,0.3,delay,ms,power,mW,linear,linear';
test('CSV comparison knows units, panel, legend, display scale and uncertainties',()=>{
  const a=parseData(csv);
  const doc='Results\nIn Fig. 2(a), the cold power rises from 20 to 30 mW.';
  assert.equal(audit(doc,a).select('figure-comparison')[0]?.status,'supported');
  assert.equal(audit(doc.replace('30 mW','30 ms'),a).select('figure-comparison')[0]?.status,'conflict');
  assert.equal(audit(doc.replace('cold','logarithmic y-axis cold'),a).select('figure-comparison')[0]?.status,'conflict');
  assert.equal(audit(doc,parseData(csv.replaceAll('0.3,delay','7,delay'))).select('figure-comparison')[0]?.status,'insufficient');
  const ambiguous=parseData(csv+'\n'+csv.split('\n').slice(1).join('\n').replaceAll('cold','warm'));
  assert.equal(audit(doc,ambiguous).select('figure-comparison')[0].status,'supported');
  assert.equal(audit(doc.replace('cold','plotted'),ambiguous).select('figure-link')[0].status,'insufficient');
});
test('linked LaTeX table, parsed columns and actual numerical support',()=>{
  const doc=String.raw`\section{Results}
The power falls as the delay increases in Table~\ref{tab:sweep}.
\begin{table}\caption{Power versus delay.}\label{tab:sweep}
\begin{tabular}{cc}
Delay (ns) & Power (mW)\\
1 & 6\\
4 & 3\\
\end{tabular}\end{table}`;
  const r=audit(doc).select('figure-comparison')[0];
  assert.equal(r?.scope,'LaTeX table');
  assert.equal(r?.status,'supported');
});
test('relative change, absolute points and panel/data conflicts remain distinct',()=>{
  const data=parseData(JSON.stringify({figure:'fig:decay',xUnit:'ns',yUnit:'%',yLabel:'Contrast',points:[[1,80],[3,60]]}));
  const doc=String.raw`\section{Results}
As Fig.~\ref{fig:decay} shows, contrast falls by 25 percent.
\begin{figure}\caption{Contrast at 1 and 3 ns is 80 and 55 percent, respectively.}\label{fig:decay}\end{figure}`;
  const a=audit(doc,data);
  assert.equal(a.select('figure-comparison')[0].status,'supported');
  assert.equal(a.select('caption-data')[0].status,'conflict');
  assert.equal(audit(doc.replace('25 percent','20 percentage points'),data).select('figure-comparison')[0].status,'supported');
  assert.equal(audit(doc.replace('25 percent','20 percent'),data).select('figure-comparison')[0].status,'conflict');
});
test('reject malformed or inconsistent evidence without applying a partial result',()=>{
  for(const bad of ['[]','{}','{','a,b\nx,y',csv.replace('20,0.3',',0.3'),csv.replace('20,0.3','20,-1'),csv.replace('3,30','1,30'),csv.replace('mW','dB'),csv.replace('20,','=1+1,'),csv.replace('delay','"delay')])assert.throws(()=>parseData(bad),bad);
});
