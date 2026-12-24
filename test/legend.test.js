'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs'),path=require('node:path');
const {parseData}=require('../lib/datasets');
const {science}=require('../lib/science');
const {structure}=require('../lib/structure');
const {check}=require('../research/v2/legend-qa.cjs');
const cases=require('./fixtures/figure-keys.json');
const from=name=>fs.readFileSync(path.join(__dirname,'../examples',name),'utf8');
const analyze=(t,rows=cases.data)=>science(structure(t),parseData(JSON.stringify(rows))).findings;
for(const t of cases.tests)test('axis and symbol check · '+t.key,()=>{
  const result=check(t);
  assert.ok(result.passed,JSON.stringify(result));
});
test('legend input supports both tabular files and JSON with conservative validation',()=>{
  const csv=from('legend.csv'),json=parseData(JSON.stringify(cases.data));
  assert.deepEqual(parseData(csv),json);
  assert.deepEqual(parseData(csv.replaceAll(',','\t')),json);
  assert.deepEqual(parseData(csv.replaceAll('square','SQUARE')),json);
  assert.throws(()=>parseData(csv.replace('left','right')),/within one series/);
  for(const [k,value] of [['marker','round?<svg>'],['color','url(x)'],['yAxis','bottom'],['lineStyle','arrow']])
    assert.throws(()=>parseData(JSON.stringify({...cases.data[0],[k]:value})),new RegExp(k));
  assert.equal(parseData(JSON.stringify({...cases.data[0],color:'Grey'}))[0].color,'gray');
});
test('legend example preserves references to the caption, the reported point and the two adjacent readings',()=>{
  const src=from('legend.md');
  const rows=analyze(src);
  const issues=rows.filter(r=>r.status==='conflict');
  assert.deepEqual(issues.map(r=>src.slice(r.anchor.start,r.anchor.end)),['right axis','rises','Red']);
  assert.equal(issues[2].rule,'caption-legend');
  assert.equal(issues[2].panel,'b');
  assert.equal(issues[2].evidence[0].external,0);
  assert.deepEqual(issues[1].evidence.filter(e=>e.external!=null).map(e=>e.point),[1,2]);
  assert.equal(rows.filter(r=>r.status==='supported').length,4);
  assert.ok(rows.find(r=>r.title==='Point value agrees').evidence.some(e=>e.external===1&&e.point===2));
});
test('same legend label in another panel is not a basis for disagreement',()=>{
  const src='Results\nFigure 9: (a) Red circles show the cavity voltage. (b) Blue circles show the cavity voltage.';
  assert.equal(analyze(src).filter(f=>f.rule==='caption-legend').length,0);
  assert.equal(analyze(src.replace('Blue','Green')).filter(f=>f.rule==='caption-legend').length,1);
});
test('axis, uncertainty and control labels must survive a change of names, units, panel and input order',()=>{
  for(const [k,[color,shape]] of [['green','triangle'],['black','diamond'],['purple','square'],['orange','circle']].entries()){
    const data=cases.data.map((r,i)=>({...r,series:i?'second trace':'sensor',figure:'27',panel:'e',xUnit:'µs',
      yAxis:i?'left':'right',color:i?'navy':color,marker:i?'star':shape,points:r.points.map(([x,y])=>[1000*x,y]).reverse()})).reverse();
    const src='Results\n🧪 At 2 ms in Figure 27e the '+color+' '+shape+'s give a voltage of 27 mV.';
    const found=analyze(src,data).find(r=>r.rule==='figure-comparison');
    assert.equal(found?.status,'supported');
    assert.equal(src.slice(found.anchor.start,found.anchor.end),'27 mV');
    assert.equal(found.evidence[0].external,1);
    assert.equal(found.evidence[0].point,1);
    assert.equal(analyze(src.replace('27 mV','26 mV'),data).find(r=>r.rule==='figure-comparison')?.status,'conflict');
    assert.equal(analyze(src.replace('2 ms','2.5 ms'),data).find(r=>r.rule==='figure-comparison')?.status,'insufficient');
    assert.equal(analyze(src.replace(color,'navy'),data).find(r=>r.rule==='figure-link')?.status,'insufficient');
  }
});
test('paired inequalities validate both marker identities and require equal physical quantities',()=>{
  const data=cases.data.map(x=>({...x,yLabel:'power',yUnit:'mW'}));
  const t='Results\nIn Fig. 9(b) the blue circles are above the red squares at all measured delays.';
  assert.equal(analyze(t,data).find(r=>r.rule==='figure-comparison').status,'supported');
  assert.equal(analyze(t,cases.data).find(r=>r.rule==='figure-comparison').status,'insufficient');
  assert.equal(analyze(t.replace('red squares','red circles'),data).find(r=>r.rule==='figure-comparison').status,'insufficient');
});
