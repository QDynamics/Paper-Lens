'use strict';
const fs=require('node:fs');
const path=require('node:path');
const {structure,compact}=require('../../lib/structure');
const src=JSON.parse(fs.readFileSync(path.join(process.argv[2],process.argv.includes('--instrument')?'reading-instrument.json':process.argv.includes('--fresh')?'reading-fresh.json':process.argv.includes('--strict')?'reading-strict.json':'reading.json'),'utf8'));
function excerpt(r){
 const initial=structure(r.text,'plain',r.role);
 const end=initial.sentences.slice(0,{abstract:999,introduction:8,figure:6}[r.role]).at(-1).end;
 return structure(r.text.slice(0,end),'plain',r.role);
}
if(require.main===module){
 const rows=src.filter(x=>x.role===process.argv[3]).slice(Number(process.argv[4])||0,Number(process.argv[5])||10);
 for(const r of rows){
   const doc=excerpt(r);
   console.log(r.paper,r.role);
   for(const s of doc.sentences)console.log(s.id+1,compact(s.text));
 }
}
module.exports={src,excerpt};
