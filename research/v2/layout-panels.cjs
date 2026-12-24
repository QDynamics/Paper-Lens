'use strict';
// Each entry is a deterministic typesetting transformation of one previously
// scored historical sample. No editing of public files or external services.
const {structure,wordPattern}=require('../../lib/structure');
const {windows}=require('../../lib/signals');
const {createHash}=require('node:crypto');
const {createInterface}=require('node:readline');
const sha=t=>createHash('sha256').update(t).digest('hex');
const forms=['wrap','emphasis','link','color','cite','citeOption','math','mathWrap'];
function transform(t){
  const out={};
  let z=0;
  out.wrap=t.replace(/\s+/g,ws=>++z%11===0?'\r\n':ws);
  const match=t.match(/\b[A-Za-z]{6,}(?=\s)/);
  if(match)for(const [k,prefix] of [['link','\\href{https://example.invalid/paper}'],['color','\\colorbox{cyan}']])
    out[k]=t.slice(0,match.index)+prefix+'{'+match[0]+'}'+t.slice(match.index+match[0].length);
  const punctuation=/\b[A-Za-z]{4,}([.!?])(?=\s+[A-Z])/g.exec(t);
  if(punctuation){
    const stop=punctuation.index+punctuation[0].length;
    out.emphasis=t.slice(0,punctuation.index)+'\\emph{'+punctuation[0]+'}'+t.slice(stop);
  }
  const point=t.match(/[A-Za-z]{3,}(?=[,;.!?]\s)/);
  if(point){
    const at=point.index+point[0].length;
    for(const [k,v] of Object.entries({cite:'~\\cite{QSample2017}',citeOption:'~\\cite[see][p.~2]\n{QSample2017}',
        math:' $q=2\\pi/\\tau$',mathWrap:' \\(q=2\\pi/\n\\tau\\)'}))out[k]=t.slice(0,at)+v+t.slice(at);
  }
  return out;
}
function read(t,role,modern=false){
  const doc=modern?require('../../lib/typesetting').parseSource(t,'latex',role):structure(t,'latex',role);
  const bs=windows(doc);
  if(bs.length!==1||!bs[0].eligible||!bs[0].ref||bs[0].n!==doc.tokens.length)return {skip:'scope'};
  const b=bs[0];
  if(modern)require('../../lib/typesetting').formatBlock(b,t,doc);
  const original=doc.tokens.map(w=>t.slice(w.start,w.end));
  const value=b.text;
  const seq=[...value.matchAll(wordPattern)].map(m=>m[0]);
  if(JSON.stringify(seq)!==JSON.stringify(original))throw Error('Word positions do not reconstruct input');
  return {value,terms:sha(JSON.stringify(seq)),n:seq.length,breaks:doc.sentences.map(s=>s.n),
          cites:doc.citations.length,eq:doc.equations.length,ref:b.ref,role:b.role};
}
function panel(t,k,modern){
  const base=read(t,k);
  const versions=transform(t);
  const out={base};
  if(modern)out.plain=read(t,k,true);
  if(!base.skip)for(const [name,u] of Object.entries(versions)){
    out[name]=read(u,k);
    if(modern)out['new-'+name]=read(u,k,true);
  }
  return out;
}
async function run(){
  const modern=process.argv[2]==='both';
  for await(const row of createInterface({input:process.stdin,crlfDelay:Infinity})){
    const {text,kind}=JSON.parse(row);
    console.log(JSON.stringify(panel(text,kind,modern)));
  }
}
if(require.main===module)run().catch(e=>{console.error(e);process.exitCode=1;});
module.exports={transform,forms,read,panel};
