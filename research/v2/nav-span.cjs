'use strict';
// No annotated figures, links or clause IDs enter the document parser.
const {createInterface}=require('node:readline');
const {parseSource}=require('../../lib/typesetting');
const {sectionScope}=require('../../lib/section-scope');
const {index,links}=require('../../lib/figure-spans');
const assert=require('node:assert/strict');
function evaluate(text){
  const d=sectionScope(parseSource(text,'plain'));
  const listing=index(d);
  const settings=['direct','near','one','both','nearest','guarded','single','anaphora','next'];
  const pool=Object.fromEntries(settings.map(mode=>[mode,links(listing,mode)]));
  const results=d.sentences.map(s=>({start:s.start,end:s.end,explicit:[],previous:[]}));
  for(const p of d.paragraphs){
    if(['caption','proof','references'].includes(p.kind)||d.sections[p.section].proof)continue;
    let last=null;
    for(const id of p.sentences){
      const r=results[id],s=d.sentences[id];
      r.explicit=s.refs.filter(a=>a.kind==='figure'&&a.number).map(a=>a.number+a.panel);
      if(r.explicit.length)last=id;
      if(last!==null&&id-last<=2)r.previous=results[last].explicit;
    }
  }
  for(const [mode,items] of Object.entries(pool)){
    for(const r of results)r[mode]=[];
    for(const x of items){
      assert(Math.abs(x.distance)<=2);
      const s=d.sentences[x.anchor];
      assert.equal(s.paragraph,x.paragraph);
      assert.equal(x.start,results[x.sentence].start);
      assert.equal(x.end,results[x.sentence].end);
      if(x.local)assert.match(text.slice(x.local.start,x.local.end),/^panel\s/i);
      for(const v of x.refs){
        assert(v.at.start>=s.start&&v.at.end<=s.end&&v.at.start<v.at.end);
        assert(text.slice(v.at.start,v.at.end).match(/fig|ref/i));
        results[x.sentence][mode].push(v.number+v.panel);
      }
    }
  }
  return results;
}
async function run(){
  for await(const line of createInterface({input:process.stdin,crlfDelay:Infinity}))
    console.log(JSON.stringify(evaluate(JSON.parse(line))));
}
if(require.main===module)run().catch(e=>{console.error(e);process.exitCode=1;});
module.exports={evaluate};
