'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const {check}=require('../research/v2/quantity-qa.cjs');
for(const row of require('./fixtures/quantity-checks.json')){
  test('Abstract evidence • '+row[0],()=>{
    const verdict=check(row);
    assert.equal(verdict.pass,true,JSON.stringify(verdict));
  });
}

const {quantities,compare}=require('../lib/quantities');
test('References, orientations, spin labels and group names are not measurements',()=>{
  for(const s of ['Fig. 12 and 15', 'SO(4) and U(1)', '(331)B', 'panel 17','2021', '3-level atom','T 2 and X 42 line','1/f noise','X/3','spin-2','7-nitro derivative','(4) the second device']){
    assert.deepEqual(quantities(s),[],s);
  }
});
test('Compound units, uncertainty digits, offset and grouped thousands stay intact',()=>{
  const text='🔍 at 0.0036(3) μT/√Hz and 3.6 ± 0.3 nT/√Hz, with 75,000 counts at 6% ± 2%.';
  const q=quantities(text,41);
  for(const p of q)assert.equal(text.slice(p.start-41,p.end-41),p.raw);
  assert.equal(q.length,4);
  assert.equal(compare(q[0],q[1]),0);
  assert.equal(q[0].dim,'field spectral amplitude');
  assert.ok(Math.abs(q[0].error-.0003)<1e-11);
  assert.equal(q[2].value,75000);
  assert.equal(q[3].unit,'%');
  assert.equal(q[3].error,2);
  assert.equal(compare(...quantities('6 km and 6000 m')),0);
  assert.equal(compare(...quantities('4.8 meV and 4800 μeV')),0);
  assert.equal(compare(...quantities('3.6 m/s and 3.6 m')),null);
  assert.equal(compare(...quantities('2 μm² and 2 μm')),null);
});
test('A projection and an observation cannot confirm each other',()=>{
  for(const [a,b,q] of [
    ['The oscillator ideally has a linewidth of 11 Hz.','The measured oscillator linewidth was 13 Hz.','11 Hz'],
    ['For spin echo the decay time is 9 ms.','The measured decay time is 9 ms.','9 ms'],
    ['We reach a runtime of 12 s on GPU hardware.','The measured runtime for training was 12 s.','12 s']
  ]){
    const r=check(['scope',a,b,q,'insufficient',b]);
    assert.equal(r.actual,'insufficient',JSON.stringify(r));
  }
});

test('Scientific notation and phase names keep scale and location',()=>{
  const text=String.raw`A (4.3 ± 0.2) × 10−3 V bias and 4.3 mV, with 2.1 \times 10^{4} Hz at the 1T phase.`;
  const q=quantities(text);
  assert.equal(q.length,3);
  assert.equal(q[0].raw,'(4.3 ± 0.2) × 10−3 V');
  assert.equal(compare(q[0],q[1]),0);
  assert.equal(q[2].value,21000);
});
test('Agreement on magnitude is separate from support from the passage',()=>{
  const a='Abstract\nAt low magnetic field the resonator lifetime was 50 ms.\n\nResults\nThe resonator lifetime was 0.05 s.';
  const r=require('../lib/science').science(require('../lib/structure').structure(a)).findings.find(f=>f.rule==='abstract-value');
  assert.equal(r.arithmetic,'matching central values');
  assert.equal(r.status,'insufficient');
});
