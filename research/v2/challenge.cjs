'use strict';
const fs=require('node:fs');
const path=require('node:path');
const {analyze}=require('../../lib/manuscript');
const {contrast}=require('../../lib/contrast');
const stats=require('../../lib/body-statistics.json');
const {compact}=require('../../lib/structure');
const {compareDrafts}=require('../../lib/revision');
const stories=require('../../test/fixtures/physics-notes.json');
const dir=path.resolve(process.argv[2],'challenge');
fs.mkdirSync(dir,{recursive:true});
const rows=[];
const changes=[];
for(const sample of stories){
  const reverse=sample.introduction.split('\n\n').reverse().join('\n\n');
  const report=compareDrafts(sample.introduction,reverse);
  changes.push({id:sample.paper,counts:report.counts,original:report.original});
  for(const [role,raw] of Object.entries({abstract:sample.abstract,introduction:sample.introduction,
      reordered:reverse,caption:sample.figure,interpretation:sample.interpretation})){
    const profile=role==='reordered'?'introduction':role==='interpretation'?'results':role;
    const r=analyze(raw,'auto',{profile});
    const text=compact(r.doc.masked),n=r.doc.tokens.length;
    if(!text)throw Error(sample.paper+' '+role);
    const ref=role==='abstract'?'abstract':role==='caption'?null:n<90?'short':'body';
    rows.push({set:'notes',id:sample.paper+'-'+role,paper:sample.paper,part:role,origin:'gpt-6.3-astra',text,n,ref,
      rank:r.legacy.meanRank,coverage:r.legacy.score,
      contrast:ref==='abstract'||!ref?null:contrast(text,stats[n<90?'60':'120'])});
  }
}
const data=rows.map(r=>JSON.stringify(r)).join('\n')+'\n';
const target=path.join(dir,'windows.jsonl');
if(fs.existsSync(target)&&fs.readFileSync(target,'utf8')!==data)throw Error('Preprocessing changed. Use a different folder.');
fs.writeFileSync(target,data);
fs.writeFileSync(path.join(dir,'changes.json'),JSON.stringify(changes,null,2)+'\n');
console.log(rows.length,'versions and',changes.length,'order controls');
