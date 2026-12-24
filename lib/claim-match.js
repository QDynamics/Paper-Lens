'use strict';
const {cues,compare,kinds}=require('./claim-strength');
// Keep the ordinary sentence diff intact. Retrieve a probable earlier context
// for each new claim using a small inverted index, even across reordered text.
const common=new Set(('all also and any are ask assume because been both but can case could compare compared contain data did does during each effect even every example experiment experimental first for from found give given has have here how however its just large many may method might more most new not now only one other our paper propose provide report result same show shown since some study such suggest system take than that their them then these they this those thus two use used using was were what when where which while will with would about above after again already always although another argument based before best between called demonstrate different either estimate find high highest improve instead large largest low made make model named obtain often possible present previous prior prove quantity recent several should simulation small still such therefore through under unless very work within without known proof indicates observe whether').split(' '));
function stem(word){
  return word.replace(/ies$/,'y').replace(/(?:sses|ches|xes)$/,(x)=>x.slice(0,-2))
    .replace(/([a-z][^usi])s$/,'$1').replace(/(?:ing|ed)$/,'').replace(/([a-z]{4})e$/,'$1');
}
function terms(s){
  const words=new Set();
  for(const m of s.toLowerCase().matchAll(/[a-z][a-z0-9]{2,}/g)){
    const key=stem(m[0]);
    if(key.length>=3&&!common.has(m[0])&&!common.has(key))words.add(key);
  }
  return words;
}
const location=s=>({start:s.start,end:s.end});
const within=(s,p)=>p&&{start:s.start+p.start,end:s.start+p.end};
function reviewStrength(before,current,revisions){
  if(!before||!revisions)return null;
  const old=before.sentences.map(s=>({s,text:before.masked.slice(s.start,s.end)}));
  const index=new Map();
  for(const row of old){
    row.terms=terms(row.text);
    for(const word of row.terms){
      if(!index.has(word))index.set(word,[]);
      index.get(word).push(row.s.id);
    }
  }
  const result={changed:0,candidates:0,compared:0,skipped:0,unmatched:0,ambiguous:0,items:[]};
  for(const event of revisions.events){
    if(!['added','revised'].includes(event.type))continue;
    const s=current.sentences[event.sentence],text=current.masked.slice(s.start,s.end);
    result.changed++;
    if(text.length>5000){result.skipped++;continue;}
    const now=cues(text);
    if(!now.spans.size&&!(now.relation?.level>=2&&!now.relation.modal))continue;
    result.candidates++;
    const tokens=terms(text),matches=new Map();
    // Bound candidate retrieval on large and repetitive documents.
    const words=[...tokens].filter(w=>index.has(w)&&index.get(w).length<=160)
      .sort((a,b)=>index.get(a).length-index.get(b).length).slice(0,24);
    for(const w of words)for(const id of index.get(w))matches.set(id,(matches.get(id)||0)+1);
    if(event.oldId!=null)matches.set(event.oldId,matches.get(event.oldId)||0);
    let best=null,next=null;
    for(const [id,overlap] of matches){
      const earlier=old[id],linked=event.oldId===id;
      if(earlier.text.length>5000)continue;
      const single=old.length===1&&current.sentences.length===1&&overlap>=1&&
        words.some(w=>w.length>=6)&&now.relation?.level>=2&&!!(earlier.cues??=cues(earlier.text)).relation;
      if(!linked&&overlap<2&&!single)continue;
      let shared=0;
      for(const word of tokens)if(earlier.terms.has(word))shared++;
      const dice=2*shared/Math.max(1,earlier.terms.size+tokens.size);
      if(shared<2&&!(linked&&shared===1&&event.similarity>=.6)&&!single)continue;
      if(!linked&&!single&&((shared<3&&dice<.32)||dice<.19))continue;
      const score=dice+(linked?.19:0)+(earlier.s.kind===s.kind?.055:0);
      const candidate={earlier,score,dice,linked,shared};
      if(!best||score>best.score){next=best;best=candidate;}
      else if(!next||score>next.score)next=candidate;
    }
    if(!best){result.unmatched++;continue;}
    if(!best.linked&&next&&best.score-next.score<.035){result.ambiguous++;continue;}
    const {earlier,linked,dice,shared}=best;
    const prev=earlier.cues??=cues(earlier.text);
    result.compared++;
    const alerts=compare(earlier.text,text,prev,now);
    if(alerts.length)result.items.push({
      previous:location(earlier.s),current:location(s),oldId:earlier.s.id,sentence:s.id,
      method:linked?'sentence alignment':'shared terms',shared,overlap:dice,
      alerts:alerts.map(a=>({key:a.key,title:kinds[a.key][0],check:kinds[a.key][1],
        cue:within(s,a.span),earlierCue:within(earlier.s,a.was)}))
    });
  }
  return result;
}
module.exports={reviewStrength};
