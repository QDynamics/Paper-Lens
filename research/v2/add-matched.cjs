'use strict';
// Only checks IDs and usable length before locking a new fixture. No scores.
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {structure}=require('../../lib/structure');
const folder=path.join(__dirname,'results'),db=path.join(__dirname,'matched-drafts.json');
const record=JSON.parse(fs.readFileSync(0,'utf8'));
const slate=require('./results/matched-selection.json');
const files=require('./results/matched-media.json');
assert.equal(record.paper,slate.reserved[record.number-1]);
assert.equal(files[record.number-1].status,'ok');
if(fs.existsSync(path.join(folder,'matched-scores.json.gz'))||fs.existsSync(path.join(folder,'matched-lock.json')))
  throw Error('This panel is locked.');
const old=fs.existsSync(db)?JSON.parse(fs.readFileSync(db,'utf8')):[];
assert.ok(!old.some(r=>r.number===record.number||r.paper===record.paper));
const n={};
for(const role of ['abstract','introduction','figure']){
  const text=record[role];
  const doc=structure(text,'auto',role);
  n[role]=doc.tokens.length;
}
console.log(record.number,record.paper,n);
if(Object.values(n).some(x=>x<120)||n.abstract>260)throw Error('Review input length before locking the example.');
const f=slate.selection.find(x=>x.paper===record.paper);
const id=f.figure.match(/\d+/)?.[0];
assert.ok(id&&new RegExp('\\bFig(?:ure)?\\.?\\s*'+id+'(?!\\d)','i').test(record.figure.slice(0,400)),'Link to the original figure');
const value=JSON.stringify([...old,record],null,2)+'\n';
fs.writeFileSync(db+'.pending',value,{flag:'wx'});
fs.renameSync(db+'.pending',db);
