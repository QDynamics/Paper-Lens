'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const {parseJournal,protectedEnds}=require('../lib/journal');
const {parseSource}=require('../lib/typesetting');
const {analyze,compactReview}=require('../lib/manuscript');
const {createReport}=require('../lib/audit');
const {windows}=require('../lib/signals');
const {compact}=require('../lib/structure');
const journal='\\textit{Phys. Rev. Lett.} \\textbf{123}, 098765 (2019)';
const intro='Under this condition the simulated signal follows the estimate [';
const tail='] for delay times below the pulse width, whereas the reference remains stable as shown in Fig. 2(a) [7].';
const next='We then test the predicted reversal in three other settings.';
const manuscript=intro+journal+tail+' '+next;
test('journal abbreviations with a volume and page or year keep reference offsets and clauses',()=>{
  for(const ref of [journal,'J. Math. Phys. 11 (1993) 122','Phys. Lett. B 92, R112 (1975)',
    'Mod. Phys. Lett. A 11, 7654 (1997)','J. Chem.\nPhys. 45 (1999), 53','Opt. Commun. 105 1234 (2000)']){
    const text=intro+ref+tail+' '+next;
    const old=parseSource(text),doc=parseJournal(text);
    assert.equal(doc.sentences.length,2,ref);
    assert.equal(doc.sentences[0].n+doc.sentences[1].n,doc.tokens.length);
    assert.equal(doc.sentences[0].end,text.indexOf(next)-1);
    assert.equal(doc.sentences[0].clauses.length,2);
    assert.equal(doc.sentences[0].refs[0].panel,'a');
    assert.equal(doc.sentences[0].citations[0].key,'7');
    assert.equal(doc.sentences[1].plain,next);
    for(const s of doc.sentences){
      assert.equal(s.text,doc.visible.slice(s.start,s.end));
      assert.equal(s.plain,compact(doc.masked.slice(s.start,s.end)));
      assert.ok(doc.tokens.slice(s.first,s.first+s.n).every(v=>v.sentence===s.id));
    }
    for(const k of ['visible','masked','citations','refs','labels','figures','equations'])assert.deepEqual(doc[k],old[k]);
    const chunks=d=>windows(d).map(w=>[w.start,w.end,w.text]);
    assert.deepEqual(chunks(doc),chunks(old));
  }
});
test('protect two inline references without merging paragraphs or eating math and selection offsets',()=>{
  const source='🧪 '+intro+journal+'; J. Opt. Soc. 130, 204] and $1.3\\pi$ gives a peak.\r\n\r\n'+next;
  const doc=parseJournal(source);
  assert.equal(doc.sentences.length,2);
  assert.deepEqual(doc.paragraphs.map(p=>p.sentences),[[0],[1]]);
  assert.equal(doc.sentences[1].start,source.indexOf(next));
  assert.ok(doc.layout.journalStops.length>=2);
  for(const at of doc.layout.journalStops)assert.equal(source[at],'.');
  assert.equal(doc.equations.length,1);
});
test('retain actual sentence boundaries, named samples, initials, missing volume details and paragraph breaks',()=>{
  for(const text of ['We spoke to Dr. J. Adams. 30, 40 and 50 were the three readings.',
    'We measured the Small Magellanic Cloud. 3 million spectra were obtained.',
    'They analysed dataset J. Next. 12 (1995) is a code.',
    'The samples are from the HEFT. 3) Spin of a new resonance.',
    'We measured sample A. 4 sensors failed.',
    'See the previous issue of Phys. Rev. Lett. 3 devices failed.',
    'See Phys. Rev. Lett.\n\n21, 24, and 25 are the new values.',
    'See Fig. 4. In Fig. 5 the signal decays.','We tried option C. 18 measurements remain.']){
    assert.equal(protectedEnds(text).size,0,text);
    assert.deepEqual(parseJournal(text),parseSource(text));
  }
});
test('plain and formatted citations preserve version identity and current raw scoring inputs',()=>{
  for(const profile of ['auto','abstract','introduction']){
    const options={profile,prior:manuscript};
    const result=analyze(manuscript,'auto',options);
    assert.equal(result.doc.sentences.length,2);
    assert.equal(result.sameContext.identical,2);
    assert.equal(result.revisions.events.length,0);
    const compact=compactReview(result);
    const r=createReport({source:manuscript,result:compact,blocks:result.blocks,options});
    assert.equal(r.document.sentences.length,2);
    assert.deepEqual(r.inputs.typesetting.journalStops,[manuscript.indexOf('Lett.')+4]);
    assert.equal(manuscript.slice(r.document.sentences[1].start,r.document.sentences[1].end),next);
  }
});
