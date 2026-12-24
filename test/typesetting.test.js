'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const {analyze,makeRunner,createCache}=require('../lib/manuscript');
const {parseSource,languageView}=require('../lib/typesetting');
const {layout}=require('../lib/abstract-scan');
const {createReport}=require('../lib/audit');
const {wordPattern}=require('../lib/structure');
const {selected}=require('../lib/signals');
const sentence='The experiment gave estimates of the fields at two fixed delays. ';
function tokens(s){return [...s.matchAll(wordPattern)].map(x=>x[0]);}

test('TeX decorations preserve display text, even across sentence stops or compound words',()=>{
  const sample=sentence.repeat(8);
  const v1=sample+'The non-linear feature fades. The colour signal survives.';
  const v2=sample+'The non-\\href{https://example.invalid/private/key}{linear} feature \\emph{fades.} The '+
    '\\colorbox{Cyan}{\\textbf{colour}} signal \\textcolor[rgb]{0.1,0.2,0.3}{survives}.';
  for(const profile of ['abstract','introduction','figure']){
    const old=analyze(v1,'latex',{profile}),now=analyze(v2,'latex',{profile});
    const a=old.blocks[0],b=now.blocks[0];
    assert.equal(b.text,a.text);
    for(const key of ['n','rank','raw','margin','effects','check'])assert.deepEqual(b[key],a[key]);
    assert.equal(b.view.length,b.end-b.start);
    assert.equal(b.end,v2.length);
    assert.deepEqual(now.doc.tokens.map(t=>v2.slice(t.start,t.end)),tokens(a.text));
    assert.deepEqual(now.doc.sentences.map(v=>v.n),old.doc.sentences.map(v=>v.n));
    assert.doesNotMatch(now.doc.visible,/private|Cyan/);
    const queue=layout(now.blocks,false,now.paragraphSources);
    assert.equal(queue.texts[0],a.text);
    if(profile!=='abstract'){
      assert.equal(now.paragraphSources[0].text,a.text);
      assert.equal(now.paragraphSources[0].parts[0].text,a.text);
    }
    for(const k of ['contrast','edits','cross']){
      const aa=selected(old.blocks,null,'p05','physics','combined',k)[0];
      const bb=selected(now.blocks,null,'p05','physics','combined',k)[0];
      assert.equal(aa.raw,bb.raw);
      for(const m of bb.phrasing?.items||[])assert.ok(v2.slice(m.start,m.end).trim());
    }
  }
});
test('normalization does not remove citations, equations or numeric source positions',()=>{
  const text='🧲 '+sentence.repeat(9)+'We followed a calibration~\\cite[see][p. 9]\n{Cal2020}. '+
      'The delay was 15 ms, with gain \\(g=1\\). The reference fell by 3\\%.';
  const r=analyze(text,'latex',{profile:'introduction'});
  assert.ok(r.doc.citations.some(c=>c.key==='Cal2020'&&text.slice(c.start,c.end).endsWith('{Cal2020}')));
  assert.ok(r.doc.equations.some(e=>text.slice(e.start,e.end)==='\\(g=1\\)'));
  const b=r.blocks[0];
  assert.match(b.text,/calibration\. The delay was 15 ms, with gain\. The reference fell by 3\./);
  assert.equal(b.view.length,b.end-b.start);
  assert.ok(b.typeset>=3);
  for(const q of r.doc.sentences.flatMap(s=>s.quantities))assert.ok(text.slice(q.start,q.end).length);
  assert.equal(r.warnings.length,0);
});
test('a wrapped reference stays prose while a caption remains separate',()=>{
  const source='\\section{Results}\r\nWang et\r\nal. report the two traces in\r\nFig. 1. The result is finite.\r\n\r\nFigure 1. Fitted power and phase.';
  const doc=parseSource(source,'latex');
  assert.equal(doc.figures.length,1);
  assert.equal(doc.figures[0].start,source.indexOf('Figure 1'));
  assert.equal(doc.sentences.length,3);
  assert.ok(doc.sentences[0].text.includes('al. report'));
  assert.ok(doc.sentences[0].refs.some(r=>r.number==='1'));
  assert.ok(!JSON.stringify(doc).includes('\uE204'));
  const comment='A method is shown in % notes for the author\nFig. 7. Signal comparison.';
  const visible=parseSource(comment,'latex').visible;
  assert.doesNotMatch(visible,/notes for the author/);
  assert.match(visible,/Signal comparison/);
});
test('blank reference placeholders do not count as references, wrapped numeric lists do',()=>{
  for(const format of ['plain','latex','auto']){
    const x=parseSource('Noise [,\n] is low [3,\n 5]. The contrast [, –] falls [12].',format);
    assert.deepEqual(x.citations.map(c=>c.key),['3, 5','12']);
    assert.deepEqual(x.sentences.map(s=>s.citations.length),[1,1]);
  }
});
test('opaque TeX, comments, code and broken wrappers never become new scored words',()=>{
  const t='\\begin{document}\nThe \\emph{peak} moved. % \\textbf{secret}\n'+
    '\\begin{verbatim}\n\\href{https://private.invalid/}{sensitive}\n\\end{verbatim}\n'+
    'The baseline stayed.\\textbf{ Incomplete command';
  const d=parseSource(t,'latex');
  assert.doesNotMatch(languageView(d,t).doc.masked,/secret|sensitive|private/);
  assert.match(d.masked,/Incomplete command/);
  assert.equal(d.visible.length,t.length);
});
test('incremental layout changes cannot leak into subsequent scores or raw-only comparisons',()=>{
  const cache=createCache();
  const t=sentence.repeat(10)+'The field increased~\\cite{Surface}.';
  const plain=t.replace('~\\cite{Surface}','');
  const v=analyze(t,'latex',{profile:'abstract'},cache);
  const z=analyze(plain,'latex',{profile:'abstract'},cache);
  assert.deepEqual(v.blocks.map(b=>b.raw),z.blocks.map(b=>b.raw));
  assert.ok(v.blocks[0].typeset);
  assert.equal(z.blocks[0].typeset,undefined);
  const x=analyze(t,'latex',{rawOnly:true},cache);
  assert.ok(x.blocks.every(b=>b.check==null));
  const compact=makeRunner()({text:t,format:'latex',id:1,options:{profile:'abstract'}}).result;
  assert.equal(compact.doc.layout.punctuation,1);
  const report=createReport({source:t,blocks:compact.blocks,result:compact,options:{profile:'abstract'}});
  assert.equal(report.inputs.typesetting.punctuation,1);
});
test('language view keeps raw punctuation in the source, along with terminal coverage',()=>{
  const t=Array.from({length:240},(_,i)=>'signal'+i+(i===119?'~\\cite{Q}.':'')).join(' ');
  const r=analyze(t,'latex',{targets:true});
  assert.equal(r.blocks.length,2);
  const dot=t.indexOf('}.')+1;
  assert.equal(r.doc.masked[dot],'.');
  assert.equal(r.blocks[0].end,dot+1);
  assert.ok(r.blocks[0].text.endsWith('signal119.'));
  assert.equal(r.blocks[0].view.length,r.blocks[0].end-r.blocks[0].start);
  assert.equal(r.blocks[1].start,t.indexOf('signal120'));
  assert.equal(r.summary.total,240);
  assert.equal(r.summary.assessed,240);
});
