'use strict';
// Local, user-supplied UI summaries only. No account or network access.
const {createHash}=require('node:crypto');
const fs=require('node:fs');
const {imported}=require('../lib/report');
function compare(text,review,sidebar){
  const source=text.replace(/^\uFEFF/,'').replace(/\r\n?/g,'\n');
  const hash=s=>createHash('sha256').update(s).digest('hex');
  if(review?.schema!=='paper-lens-review/2'||review.inputs?.sha256?.draft!==hash(source)||
      review.inputs.characters!==source.length)throw Error('Paper Lens draft fingerprint mismatch.');
  const g=imported(source,sidebar);
  if(!Number.isFinite(g.score))throw Error('Missing Grammarly sidebar percentage.');
  const w=review.research.windows.filter(b=>b.state==='above'||b.state==='at-or-below');
  const checked=w.reduce((sum,b)=>sum+b.words,0);
  const highlighted=w.reduce((sum,b)=>sum+(b.state==='above'?b.words:0),0);
  const anchors=g.flagged.map(({start,end,partial,level})=>({start,end,partial,level,
    windows:w.filter(b=>b.start<end&&b.end>start).map(b=>({id:b.id,state:b.state}))}));
  return {draft:hash(source),sidebar:hash(sidebar),version:review.version,
    paperLens:{engine:review.settings.detector.engine,profile:review.settings.profile,checked,highlighted,
      percent:checked?100*highlighted/checked:null},
    grammarly:{percent:g.score,reported:g.reported,previews:g.previews,anchors},
    scope:'Manual sidebar. Confirm the same revision and selection. An excerpt only locates text. Coverage denominators differ. No accuracy estimate.'};
}
if(require.main===module){
  try{
    const args=process.argv.slice(2);
    if(args.length!==3)throw Error('Usage: node scripts/compare-grammarly.cjs source.tex review.json sidebar.txt');
    const [source,review,sidebar]=args.map(x=>fs.readFileSync(x,'utf8'));
    console.log(JSON.stringify(compare(source,JSON.parse(review),sidebar),null,2));
  }catch(e){console.error(e instanceof SyntaxError?'Invalid review JSON.':e.message);process.exitCode=1;}
}
module.exports={compare};
