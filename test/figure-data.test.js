'use strict';

const {test}=require('node:test');
const assert=require('node:assert/strict');
const {check}=require('../research/v2/figure-qa.cjs');
for(const file of ['figure-pairs','figure-transfer']){
  const panel=require('./fixtures/'+file+'.json');
  for(const item of panel.tests)test('numerical check · '+item.key,()=>{
    const seen=check(item,panel);
    assert.ok(seen.pass,JSON.stringify(seen));
  });
}
