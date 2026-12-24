'use strict';
// Keep source digests and original UTF-16 annotation positions without
// distributing extracts. Preserve these even if the live sentence parser evolves.
const {src,excerpt}=require('./reader.cjs');
const fs=require('node:fs');
const path=require('node:path');
const assert=require('node:assert/strict');
const tag=process.argv.includes('--instrument')?'instrument':process.argv.includes('--fresh')?'fresh':process.argv.includes('--strict')?'strict':'broad';
const file=path.join(__dirname,tag==='instrument'?'measurement':'','reading-'+tag+'-ranges.json');
const rows=src.map(r=>({paper:r.paper,role:r.role,digest:r.digest,spans:excerpt(r).sentences.map(s=>[s.start,s.end])}));
if(fs.existsSync(file))assert.deepEqual(rows,JSON.parse(fs.readFileSync(file,'utf8')));
else fs.writeFileSync(file,'[\n'+rows.map(r=>'  '+JSON.stringify(r)).join(',\n')+'\n]\n',{flag:'wx'});
console.log(tag,'captured',rows.length,'groups');
