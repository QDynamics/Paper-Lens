'use strict';
// Reconstruct the request actually passed to each classifier, including
// the product's language-only transformations near masked punctuation.
const {createInterface}=require('node:readline');
const {compact,structure}=require('../../lib/structure');
const {scored,parseSource,languageView}=require('../../lib/typesetting');
const {sectionScope}=require('../../lib/section-scope');
const {context}=require('../../lib/context');
function request(s,long){
  const profile=long?'auto':'abstract';
  const source=long?'Abstract\n\n'+s:s;
  const doc=sectionScope(parseSource(source,'auto',profile));
  const blocks=scored(languageView(doc,source),source,null,{});
  if(blocks.length!==1||!blocks[0].eligible)throw Error('Unexpected change to eligibility');
  const b=blocks[0];
  const parts=[b.text];
  if(long){
    const lines=context(b,doc);
    for(const [i,l] of lines.entries()){
      if(l.words.length<6||b.n-l.words.length<30)continue;
      const a=l.start-b.start,c=l.end-b.start;
      const p=lines[Math.max(0,i-1)].start-b.start,q=lines[Math.min(lines.length-1,i+1)].end-b.start;
      parts.push(compact(b.view.slice(a,c)),compact(b.view.slice(p,q)),compact(b.view.slice(0,a)+' '+b.view.slice(c)));
    }
  }
  return parts;
}
async function run(){
  for await(const line of createInterface({input:process.stdin,crlfDelay:Infinity})){
    const v=JSON.parse(line);
    if(v.main){console.log(JSON.stringify(request(v.main,true)));continue;}
    const out={};
    for(const [name,value] of Object.entries(v.doc)){
      let t=value;
      if(name==='complete'){
        const d=structure(v.original,'auto','abstract');
        const p=d.sentences[Math.floor(d.sentences.length/2)-1].end;
        t=v.original.slice(0,p).trimEnd()+' '+value;
      }
      out[name]=request(t,false)[0];
    }
    console.log(JSON.stringify(out));
  }
}
run().catch(e=>{console.error(e);process.exitCode=1;});
