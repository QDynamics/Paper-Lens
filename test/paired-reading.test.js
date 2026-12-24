'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const {analyze,compactReview,createCache}=require('../lib/manuscript');
const {indexLines}=require('../lib/audit');
const {inspectionReport}=require('../lib/inspection');
const {inspectPair,limit}=require('../lib/pair-reading');
const policy=require('../lib/pair-policy');

function exercise(x,a,b){
  const result=compactReview(analyze(x));
  const r=result.inspection[0];
  const text=t=>x.slice(t.start,t.end);
  assert.ok(r);
  for(const [side,term] of [[r.abstract,a],[r.body,b]]){
    assert.equal(text(side.focus),term);
    assert.ok(side.cues.length<=limit);
    for(const c of side.cues){
      assert.ok(c.start>=side.start&&c.end<=side.end&&c.end>c.start);
      assert.ok(c.end<=side.focus.start||c.start>=side.focus.end);
    }
    if(!policy.enabled)assert.equal(side.cues.length,0);
  }
  const json=inspectionReport(result.inspection,indexLines(x));
  assert.equal(json.items[0].abstract.focus.line,x.slice(0,r.abstract.focus.start).split(/\r\n?|\n/).length);
  assert.equal(json.items[0].finding,r.finding);
  return {r,json,text,result};
}
test('identical measurements retain distinct source offsets and the original qualifier review',()=>{
  const x='## Abstract\r\nThe measured loss was 5 percent per cycle.\r\n\r\n## Results\r\nThe measured loss was 5 percent per pulse.';
  const {r,json,result,text}=exercise(x,'5 percent','5 percent');
  assert.notEqual(r.abstract.focus.start,r.body.focus.start);
  assert.match(text(r.abstract),/cycle/);
  assert.match(text(r.body),/pulse/);
  assert.equal(result.checks.findings[r.finding].status,'insufficient');
  assert.doesNotMatch(JSON.stringify(json),/per cycle|measured loss|5 percent/);
});
test('comments, supplementary characters, edits and changing sections preserve current positions',()=>{
  const x='\\begin{abstract}\nThe optical % PRIVATE COMMENT\n loss was 5 percent per cycle.\\end{abstract}\n\\section{Results}\nThe optical loss was 5 percent per pulse.';
  const {r,json}=exercise(x,'5 percent','5 percent');
  assert.ok(r.abstract.omitted.some(t=>x.slice(t.start,t.end).includes('PRIVATE COMMENT')));
  assert.doesNotMatch(JSON.stringify(json),/PRIVATE|optical/);
  const cache=createCache();
  const prefix='🔭 A note\n\n';
  const first=analyze(x,'auto',{},cache);
  const second=analyze(prefix+x,'auto',{},cache);
  assert.equal(second.inspection[0].body.focus.start,first.inspection[0].body.focus.start+prefix.length);
  assert.deepEqual(analyze(x.split('\\section')[0],'auto',{},cache).inspection,[]);
});
test('candidate words keep boundaries, repeated units and Unicode labels separate from the measurement',()=>{
  const a={start:4,text:'The external efficiency of sample B increased to 12 percent after cooling.'};
  const b={start:241,text:'For sample C we measured an external efficiency of 12 percent at room temperature.'};
  for(const s of [a,b])s.end=s.start+s.text.length;
  const anchor=s=>{const start=s.start+s.text.indexOf('12');return {start,end:start+'12 percent'.length};};
  assert.equal(inspectPair(a,anchor(b),b,anchor(b)),null);
  const x=inspectPair(a,anchor(a),b,anchor(b));
  for(const [s,arr] of [[a,x.abstract],[b,x.body]]){
    assert.ok(arr.length<=limit);
    assert.ok(arr.some(t=>t.shared&&s.text.slice(t.start-s.start,t.end-s.start)==='efficiency'));
    assert.ok(arr.every(t=>t.end<=anchor(s).start||t.start>=anchor(s).end));
  }
});
test('a caption or unreconciled abstract alone cannot produce a second numerical statement',()=>{
  for(const item of ['## Abstract\nThe visibility was 90 percent.','## Results\nThe efficiency was 22 percent.','Figure 3. The input energy was 15 mJ.']){
    assert.deepEqual(analyze(item).inspection,[]);
  }
});
