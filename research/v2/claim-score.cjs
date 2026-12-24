'use strict';
const readline=require('node:readline');
const {structure}=require('../../lib/structure');
const {compareDrafts,sensitive}=require('../../lib/revision');
const {reviewStrength}=require('../../lib/claim-match');
const {compare,inference}=require('../../lib/claim-strength');
const {createHash}=require('node:crypto');
const hash=s=>createHash('sha256').update(s).digest('hex');
const compact=a=>a?[a.start,a.end]:null;
const causal=key=>key==='cause'||key==='certainty';
function score(row){
  const {x,y}=row;
  const a=structure(x,'plain'),b=structure(y,'plain');
  const revision=compareDrafts(a,b);
  const {items, ...counts}=reviewStrength(a,b,revision);
  const claims=items.flatMap(t=>t.alerts.map(z=>[z.key,t.oldId,t.sentence,compact(z.cue),compact(z.earlierCue),t.method==='shared terms']));
  for(const [key,old,now,cue,prior] of claims){
    const left=a.sentences[old],right=b.sentences[now];
    if(!key||cue[0]<right.start||cue[1]>right.end||cue[0]>=cue[1]||
       prior&&(prior[0]<left.start||prior[1]>left.end||prior[0]>=prior[1]))throw Error('Invalid anchor');
  }
  const generic=revision.events.filter(e=>e.checks.includes('Scope or interpretation')).map(e=>e.sentence);
  const record={id:row.id,version:row.version,n:b.tokens.length,source:hash(x),draft:hash(y),
    generic,counts,claims,matchedCause:claims.some(w=>causal(w[0]))};
  if(row.press){
    const earlier=inference(a.masked),now=inference(b.masked);
    record.before=earlier?.level??null;
    record.after=now?.level??null;
    record.priorCheck=sensitive(x,y).includes('Scope or interpretation');
    record.afterOnly=(now?.level||0)>=2&&!now.modal;
    record.givenPair=compare(a.masked,b.masked).some(w=>causal(w.key));
  }
  return record;
}
(async()=>{
  for await(const row of readline.createInterface({input:process.stdin,crlfDelay:Infinity}))
    console.log(JSON.stringify(score(JSON.parse(row))));
})().catch(err=>{console.error(err);process.exitCode=1;});
