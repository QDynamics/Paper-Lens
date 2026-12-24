'use strict';
// Ask only whether each draft meets the writing brief. No target lookup or scoring.
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {structure}=require('../../lib/structure');
const fixed=JSON.parse(fs.readFileSync(path.join(__dirname,'measurement','assignment.json'),'utf8'));
const rows=JSON.parse(fs.readFileSync(process.argv[2]||path.join(__dirname,'measurement','drafts.json'),'utf8'));
const items=new Map(fixed.items.map(r=>[r.paper,r]));
if(!process.argv.includes('--subset'))assert.deepEqual(rows.map(r=>r.paper),fixed.picked);
let errors=0;
for(const r of rows){
  const f=items.get(r.paper);
  assert.equal(fixed.picked[r.number-1],r.paper);
  assert.equal(f.intent,r.intent);
  assert.ok(r.scope.trim());
  const k=f.figure.match(/\d+/)[0];
  const line=[r.number,r.paper];
  for(const role of ['abstract','introduction','figure']){
    const s=r[role];
    assert.equal(s.trim(),s);
    assert.ok(!/[\r\n\uFFFD\u0000-\u001f]/u.test(s));
    const d=structure(s,'plain',role);
    const n=d.tokens.length;
    const head=s.slice(0,d.tokens[119]?.end);
    const valid=n>=120&&(role!=='figure'||new RegExp('\\bFig(?:ure)?\\.?\\s*'+k+'(?!\\d)','i').test(head));
    if(!valid)errors++;
    line.push(n+(valid?'':' INVALID'));
  }
  if(!process.argv.includes('--quiet')||line.some(x=>String(x).includes('INVALID')))console.log(...line);
}
console.log(rows.length,'papers',errors,'errors');
if(errors)process.exitCode=1;
