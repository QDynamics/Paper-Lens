'use strict';
const {structure,wordPattern}=require('../../lib/structure');
const {windows}=require('../../lib/signals');
const {createInterface}=require('node:readline');
const {createHash}=require('node:crypto');
const assert=require('node:assert/strict');
const hash=s=>createHash('sha256').update(s).digest('hex');
const cue=/\b(?:ris(?:e[sn]?|ing)|rose|fell|fall(?:s|ing|en)?|(?:increas|decreas|improv|enhanc|reduc|declin|chang|compar|stabili[sz])(?:e[sd]?|ing)|trend[s]?|compared with|higher|lower|slower|faster|greater|smaller|larger|better|worse|less|more than|different from|similar to|equal to|nearly constant|unchanged|consistent with|[a-z]+er than|(?:suggest|indicate|imply|implie|exceed|outperform|deviate|demonstrate|confirm|support)[sd]?|attributed to|due to|as a result of|lead(?:s|ing)? to|responsible for|account(?:s|ed)? for)\b/i;
const normalize=s=>s.replace(/([([])\s+/g,'$1').replace(/\s+([)\],:;!?%])/g,'$1')
    .replace(/\s+\.(?=\s|$)/g,'.').replace(/\b(figs?)\s+\./gi,'$1.');
const tokens=s=>Array.from(s.matchAll(wordPattern),m=>m[0]);
function same(s){
  const t=normalize(s),a=tokens(s),b=tokens(t);
  if(a.length!==120||b.length!==120||a.some((v,i)=>b[i]!==v))return null;
  return t;
}
function signal(d,b){
  for(let i=b.from;i<=b.to;i++){
    const s=d.sentences[i];
    if(!s.refs.some(r=>r.kind==='figure'&&r.number&&r.start>=b.start&&r.end<=b.end))continue;
    const visible=d.masked.slice(Math.max(s.start,b.start),Math.min(s.end,b.end));
    if(cue.test(visible))return true;
  }
  return false;
}
function selectArticle({paper,text,locations,labels,digest,part}){
  const d=structure(text);
  assert.equal(hash(text),digest);
  const items=windows(d);
  const counts={tokens:d.tokens.length,total:items.length,eligible:0,numbered:0,invalid:0};
  const selected=[];
  let j=0;
  for(const b of items){
    if(b.eligible&&b.n===120&&b.ref==='body')counts.eligible++;
    if(!b.numberedFigure)continue;
    assert(b.eligible&&b.n===120&&b.ref==='body'&&b.role==='figure120');
    counts.numbered++;
    const clean=same(b.text);
    const mix=[0,0,0,0];
    for(let i=b.first;i<b.first+120;i++){
      const t=d.tokens[i];
      while(j<locations.length&&locations[j][1]<=t.start)j++;
      assert(j<locations.length&&locations[j][0]<=t.start&&locations[j][1]>=t.end);
      mix[labels[j]]++;
    }
    assert.equal(mix.reduce((n,a)=>n+a),120);
    const origin=mix[0]===120?'original':mix[2]===120?'paraphrase':'mixed';
    const id=b.id;
    const order=hash('evidence:'+paper+'-'+id);
    if(clean===null)counts.invalid++;
    selected.push({id,order,origin,mix,cue:signal(d,b),text:b.text,spaced:clean});
  }
  return {paper,part,digest,counts,selected};
}
function checkText(text){
  // Previously scored visible text, with no new TeX or metadata processing.
  const d=structure(text,'plain','auto'),v=windows(d);
  const eligible=v.length===1&&v[0].numberedFigure===true&&v[0].n===120;
  return {eligible,cue:eligible&&signal(d,v[0]),spaced:same(text)};
}
async function run(){
  let total=0;
  for await(const s of createInterface({input:process.stdin,crlfDelay:Infinity})){
    const r=JSON.parse(s);
    console.log(JSON.stringify(r.labels?selectArticle(r):{id:r.id,...checkText(r.text)}));
    if(++total%1000===0)console.error(total,'inputs checked');
  }
}
if(require.main===module)run().catch(e=>{console.error(e);process.exitCode=1;});
module.exports={same,normalize,checkText,selectArticle};
