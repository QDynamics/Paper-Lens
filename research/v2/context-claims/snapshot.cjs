'use strict';
// Run only from a fresh research CLI process before science.js loads.
const path=require('node:path');
const fs=require('node:fs');
const {createHash}=require('node:crypto');
const assert=require('node:assert/strict');
assert.equal(require.cache[require.resolve('../../../lib/science')],undefined);
for(const [file,expected] of [
  ['claims.js','66a8df41213dc79618b46178dd08bb5424a31badc37d364f4d2c89b115c25a0b'],
  ['claim-context.js','038909e8abf11862b0f9ce08427c203570902197cb8a4629f15b1e382d6ad692']
]){
  const raw=fs.readFileSync(path.join(__dirname,file));
  const hash=data=>createHash('sha256').update(data).digest('hex');
  assert.ok([hash(raw),hash(raw.toString().replace(/\r\n/g,'\n'))].includes(expected),'Snapshot differs');
}
const current=require('../../../lib/claims');
current.checkValues=require('./claims').checkValues;
