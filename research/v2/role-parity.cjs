'use strict';
const {createInterface}=require('node:readline');
const {analyze,compactReview}=require('../../lib/manuscript');
const {createReport,indexLines}=require('../../lib/audit');
const {structure}=require('../../lib/structure');
const {science}=require('../../lib/science');
const {abstractRoles,roleReport}=require('../../lib/abstract-roles');
const {names}=require('../../lib/discourse');
const assert=require('node:assert/strict');
(async()=>{
  for await(const line of createInterface({input:process.stdin,crlfDelay:Infinity})){
    const {full}=JSON.parse(line);
    const options={profile:'abstract'};
    let groups,sequences;
    if(process.argv.includes('--archive')){
      // The earlier labels refer to the original sentence coordinates.
      const doc=structure(full,'plain','abstract');
      science(doc);
      sequences=abstractRoles(doc);
      groups=roleReport(sequences,indexLines(full))?.sections||[];
    }else{
      const r=analyze(full,'plain',options);
      sequences=compactReview(r).sequences;
      const report=createReport({source:full,options,result:r,blocks:r.blocks});
      groups=report.science.abstractRoles?.sections||[];
    }
    const found=groups.flatMap(x=>x.items);
    assert.equal(found.length,sequences.flatMap(x=>x.items).length);
    const items=found.map(t=>{
      assert.equal(t.line,full.slice(0,t.start).split(/\r\n|\r|\n/).length);
      const clue=t.clue?[t.clue.start,t.clue.end]:null;
      if(clue)assert.ok(t.start<=clue[0]&&clue[0]<clue[1]&&clue[1]<=t.end);
      assert.ok(Math.abs(Object.values(t.contributions).reduce((a,b)=>a+b,0)-t.margin)<.0001);
      return [[t.start,t.end],names.indexOf(t.leading),names.indexOf(t.alternative),Math.round(10000*t.margin),clue,!!t.role];
    });
    console.log(JSON.stringify({items,skips:groups.filter(x=>x.skip).length}));
  }
})().catch(e=>{console.error(e);process.exitCode=1;});
