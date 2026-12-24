'use strict';
// No historical label, topic, upstream task, generator or section enters a score.
const {createInterface}=require('node:readline');
const {structure,compact}=require('../../lib/structure');
const {windows}=require('../../lib/signals');
// Identical screening subset to figure-extract.cjs. Descriptive strata only.
const cue=/\b(?:ris(?:e[sn]?|ing)|rose|fell|fall(?:s|ing|en)?|(?:increas|decreas|improv|enhanc|reduc|declin|chang|compar|stabili[sz])(?:e[sd]?|ing)|trend[s]?|compared with|higher|lower|slower|faster|greater|smaller|larger|better|worse|less|more than|different from|similar to|equal to|nearly constant|unchanged|consistent with|[a-z]+er than|(?:suggest|indicate|imply|implie|exceed|outperform|deviate|demonstrate|confirm|support)[sd]?|attributed to|due to|as a result of|lead(?:s|ing)? to|responsible for|account(?:s|ed)? for)\b/i;
function units(text){
  const doc=structure(text,'auto','auto');
  const figure=doc.sentences.filter(s=>s.refs.some(r=>r.kind==='figure'&&r.number));
  const result={n:doc.tokens.length,latex:doc.tex,figure:!!figure.length,cue:figure.some(s=>cue.test(s.plain))};
  const skip=reason=>({...result,skip:reason});
  if(doc.sections.length!==1||doc.sections[0].heading?.end)return skip('section');
  if(doc.paragraphs.length!==1)return skip('paragraphs');
  const p=doc.paragraphs[0];
  if(['abstract','caption'].includes(p.kind))return skip('role');
  if(p.n<90||p.n>360||p.n!==result.n)return skip('length');
  const segments=windows(doc);
  if(!segments.length||segments.some(s=>!s.eligible))return skip('language');
  if(segments.some(s=>s.unmatched||!['short','body'].includes(s.ref))||
     segments.reduce((v,s)=>v+s.n,0)!==p.n)return skip('scope');
  const full=compact(doc.masked.slice(p.start,p.end));
  const inputs=[{n:p.n,text:full},...segments.map(s=>({text:s.text,n:s.n,ref:s.ref,role:s.role}))];
  return {...result,inputs};
}
async function run(){
  let n=0;
  for await(const line of createInterface({input:process.stdin,crlfDelay:Infinity})){
    const {id,text}=JSON.parse(line);
    console.log(JSON.stringify({id,...units(text)}));
    if(++n%10000===0)console.error(n,'paragraph candidates');
  }
}
if(require.main===module)run().catch(e=>{console.error(e);process.exitCode=1;});
module.exports={units};
