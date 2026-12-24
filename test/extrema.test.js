'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const fixture=require('./fixtures/extrema.json');
const {check}=require('../research/v2/extrema-qa.cjs');
const {science}=require('../lib/science');
const {structure}=require('../lib/structure');
const {parseData}=require('../lib/datasets');
test('extrema: the full claim, exact spans, selected observations and abstentions',()=>{
  for(const item of fixture.tests)assert.ok(check(item).pass,item.key);
});
function details(text,items=[]){
  const rows=science(structure(text),items.length?parseData(JSON.stringify(items)):[]).findings;
  return rows.filter(x=>x.rule==='figure-comparison'||x.rule==='caption-data');
}
test('extrema: an accurate last reading is insufficient evidence of a peak',()=>{
  const text='Results\nThe voltage reaches its maximum of 3 mV at 5 ms (Fig. 16b).';
  const series={...fixture.data,points:[[5,3],[2,8],[1,2]]};
  const [v]=details(text,[series]);
  assert.equal(v.status,'conflict');
  assert.equal(text.slice(v.anchor.start,v.anchor.end),'5 ms');
  assert.deepEqual(v.evidence.filter(x=>x.external!=null).map(x=>x.point),[2,1]);
  assert.match(v.why,/sampled maximum is 8 mV at 2 ms/);
});
test('extrema: a three-point caption is checked within caption scope only',()=>{
  const text='Results\nThe voltage peaks at 2 ms in Fig. 1.\n\nFigure 1. Voltage at 1, 2 and 3 ms is 1, 4 and 3 mV, respectively.';
  const [v]=details(text);
  assert.equal(v.status,'supported');
  assert.equal(v.scope,'Caption only');
  assert.ok(v.evidence.some(r=>text.slice(r.start,r.end).includes('1, 4 and 3 mV')));
});
test('extrema: point links for data vs caption and claim vs data stay separate',()=>{
  const text='Results\nThe voltage peaks at 3 ms in Fig. 1.\n\nFigure 1. Voltage at 1, 2 and 3 ms is 1, 4 and 3 mV, respectively.';
  const [v,w]=details(text,[{...fixture.data,figure:'1',panel:'',points:[[1,1],[2,5],[3,3]]}]);
  assert.equal(v.status,'conflict');
  assert.deepEqual(v.evidence.filter(x=>x.external!=null).map(x=>x.point),[2,1]);
  assert.equal(w.rule,'caption-data');
  assert.deepEqual(w.evidence.filter(x=>x.external!=null).map(x=>x.point),[1]);
});
test('extrema: qualifier, coordinate and unit ambiguities cannot create a conflict or support',()=>{
  const data={...fixture.data,xLabel:'input voltage',xUnit:'mV'};
  const [r]=details('Results\nThe voltage peaks at 3 mV in Fig. 16b.',[data]);
  assert.equal(r.status,'insufficient');
  for(const claim of [
    'The voltage has its second peak at 3 ms',
    'The voltage is highest as the delay approaches 3 ms',
    'The voltage peak at 3 ms has a width of 8 mV',
    'The voltage reaches a maximum when the delay exceeds 3 ms',
    'In the short-delay regime the voltage is highest at 3 ms',
    'The voltage has a maximum at 3 ms under a bias of 8 mV',
    'The voltage reaches a maximum of 8 mV between pulses',
    'Below threshold, the voltage peaks at 6 ms',
    'The peak-to-peak voltage is 8 mV',
    'The voltage at its peak is about 3 mV',
    'The voltage peak at 3 ms has an uncertainty of 8 mV'
  ]){
    const [v]=details('Results\n'+claim+' (Fig. 16b).',[fixture.data]);
    assert.equal(v.status,'insufficient',claim);
  }
});
