'use strict';
const test=require('node:test');
const assert=require('node:assert/strict');
const {locate,findSection}=require('../lib/section-selection');
const {analyze}=require('../lib/manuscript');
const {readFileSync}=require('node:fs');
const {join}=require('node:path');
const abstract=readFileSync(join(__dirname,'../examples/abstract.txt'),'utf8').trim();

function pick(raw,cue,want,profile='abstract',format='auto'){
  const i=raw.indexOf(cue);
  assert.ok(i!==-1);
  const found=locate(raw,format,i,i+cue.length);
  assert.ok(found,cue);
  assert.equal(found.profile,profile);
  assert.equal(raw.slice(found.start,found.end),want);
  return found;
}
test('full subsection, original UTF-16 offsets, heading and following section stay intact',()=>{
  for(const eol of ['\r\n','\n']){
    const body=['🧪 As the pulse time doubles, the gain drops.','','A second paragraph.'].join(eol);
    const src=['# 🪐 Spectroscopy','','## Introduction','### Missing evidence',body,'','### A model','Separate material.'].join(eol);
    const s=pick(src,'doubles',body,'introduction');
    assert.equal(s.start,src.indexOf(body));
    assert.equal(s.end,s.start+body.length);
    assert.deepEqual(s,pick(src,'Missing evidence',body,'introduction'));
    assert.equal(src.slice(0,s.start)+'Edited.'+src.slice(s.end),src.replace(body,'Edited.'));
  }
});
test('TeX environment, inline abstract argument, labels, hidden comments and final document boundary',()=>{
  const body='A change in $x$ matters.\\cite{GH}\r\nThe sample size stays fixed.';
  const tex='\\documentclass{article}\r\n\\begin{document}\r\n\\begin{abstract}\r\n  '+body+
    ' % private comment\r\n\\end{abstract}\r\n\\section{Introduction}\r\n\\label{sec:intro}Two spins precess.\r\n\\end{document}\r\nTail.';
  assert.equal(pick(tex,'sample',body).format,'latex');
  assert.equal(locate(tex,'latex',tex.indexOf('private')),null);
  assert.equal(locate(tex,'latex',tex.indexOf('Tail')),null);
  pick(tex,'Two spins','\\label{sec:intro}Two spins precess.','introduction');
  pick('\\abstract{'+body+'}After.', 'sample',body);
  assert.equal(locate('\\begin{abstract}\nNo end.','latex',18),null);
});
test('headings and selection order do not change the detector window inputs',()=>{
  for(const [h,role] of [['Abstract','abstract'],['Introduction','introduction'],['Results','results'],['Discussion','discussion']]){
    for(const prefix of ['# '+h+'\n',h+': ',h+'\r\n\r\n','\\section*{'+h+'}\n']){
      const src=prefix+abstract+'\n\n# References\nArticle A.';
      const r=pick(src,abstract.slice(8,22),abstract,role);
      const part=analyze(abstract,r.format,{profile:r.profile});
      const fields=z=>z.blocks.map(b=>[b.n,b.kind,b.role,b.ref,b.raw,b.check?.threshold,b.check?.above]);
      assert.deepEqual(fields(part),fields(analyze(src)),prefix);
      assert.deepEqual(locate(src,'auto',0),r);
    }
  }
});
test('never guess an unlabelled section or include a proof, bibliography or another heading',()=>{
  const md=['Article preamble.','# Methods','Our circuit.','# Proofs','### Results','Only deductions.',
    '# Abstract','First line.','# Results','A gain of 6 dB.','# References','Prior art.'].join('\n');
  for(const word of ['preamble','circuit','deductions','Prior'])assert.equal(locate(md,'auto',md.indexOf(word)),null);
  assert.equal(locate(md,'auto',md.indexOf('First'),md.indexOf('gain')),null);
  assert.equal(locate(md,'auto',-1),null);
  assert.equal(locate(md,'auto',10,7),null);
  assert.equal(locate(md,'auto',NaN),null);
  for(const t of ['# Results\n$$2$$\n# Appendix','\\section{Results}\n\\begin{proof}Derivation here.\\end{proof}',
    '\\section{Discussion}\nBefore. \\input{other} After.','\\section{Results}\nStatement. \\bibliography{refs}']){
    assert.equal(locate(t,'auto',1),null);
  }
  assert.equal(locate(abstract,'auto',14),null);
});
test('the background parser gives only offsets and role for the current slice',async()=>{
  const source=['# Abstract',abstract,'# Introduction','A specific open question.'].join('\r\n');
  const index=source.indexOf('question');
  const expected={profile:'introduction',start:source.indexOf('A specific'),end:source.length,format:'auto'};
  assert.deepEqual(await findSection(source,'auto',index,index+2),expected);
  assert.deepEqual(locate(source,'auto',source.length),expected);
  assert.equal(await findSection(source,'auto',index,source.length+1),null);
});
