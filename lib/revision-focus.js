'use strict';
// Hunk offsets always refer to the indicated source. Offsets on the
// earlier draft must never be used for highlights on the current draft.
const token=/\[(?:MATH|CITATION|REFERENCE)\]|\\[a-zA-Z]+\*?|\d+(?:\.\d+)?(?:[eE][+\-\u2212]?\d+)?|[\p{L}][\p{L}\p{M}\p{N}]*(?:['’]\p{L}+)*|[^\s]/gu;
const scope=/^(?:only|all|any|not|never|no|unless|except|if|when|under|without|provided|assuming|every|limited|always|must|may|might|can|cannot|could|would|some|few|several|possibly|approximately|exactly|at most|strictly|at least|finite|infinite|[≤≥≠<>≈=])$/iu;
const inference=/^(?:confirm(?:ed|s)?|prov(?:e[nsd]?|ing)|caus(?:e[sd]?|al)|suggest(?:s|ed)?|claim(?:s|ed)?|demonstrat(?:e[sd]?|ing)|impl(?:y|ies|ied)|significan(?:ce|t|tly)|evidence|explain(?:s|ed)?|measur(?:e[ds]?|ement[s]?)|observ(?:e[ds]?|ations?)|simulat(?:e[ds]?|ions?)|experiment(?:s|al|ally)?|theor(?:y|etical|etically)|predict(?:s|ed|ions?)|numerical(?:ly)?|analytic(?:al|ally)?|fit(?:s|ted)?|model(?:ed|s)?)$/i;
const comparison=/^(?:increas(?:e[sd]?|ing)|decreas(?:e[sd]?|ing)|declin(?:e[sd]?|ing)|improv(?:e[sd]?|ing)|rises?|rose|falls?|fell|higher|lower|smaller|larger|stronger|weaker|more|less|than|baseline|control|versus|relative|absolute|compared|positive|negative|zero|nonzero|maximum|minimum|peak|mean|median|error|uncertainty|deviation|percent|percentage|points?)$/i;
const refer=/^(?:fig(?:ure)?s?|panels?|table[s]?|group[s]?|sample[s]?|datasets?|devices?|references?|appendix|sections?|\\(?:[a-z]*ref|cite\w*)|\[(?:CITATION|REFERENCE)\])$/i;
function terms(s,base=0){
  return Array.from(s.matchAll(token),x=>({key:x[0],start:base+x.index,end:base+x.index+x[0].length}));
}
function cues(a,b){
  const unique=new Set();
  for(const {key} of [...a,...b]){
    if(scope.test(key))unique.add('Scope or qualification');
    if(inference.test(key))unique.add('Evidence or inference');
    if(comparison.test(key))unique.add('Comparison or statistic');
    if(refer.test(key))unique.add('Object or reference');
    if(/^\d|^[%±μ°]$/u.test(key))unique.add('Value or scale');
    if(/^(?:\[MATH\]|[+\-−=*/<>~^_≤≥≠≈$]|\\[a-zA-Z]+)$/u.test(key)&&!refer.test(key))unique.add('Notation');
  }
  return [...unique];
}
function span(items){
  return items.length?{start:items[0].start,end:items.at(-1).end,count:items.length}:null;
}
function pairChanges(before,after,oldStart=0,start=0){
  if(!Number.isSafeInteger(oldStart)||oldStart<0||!Number.isSafeInteger(start)||start<0)throw Error('Invalid draft offsets.');
  const x=terms(before,oldStart),y=terms(after,start);
  const u=x.length,v=y.length;
  if(u*v>180000||Math.max(u,v)>1600)return {skip:'length',edits:[]};
  const cols=v+1,dp=new Uint16Array((u+1)*cols);
  for(let i=u-1;i>=0;i--)for(let j=v-1;j>=0;j--){
    const k=i*cols+j;
    dp[k]=x[i].key===y[j].key?1+dp[k+cols+1]:Math.max(dp[k+cols],dp[k+1]);
  }
  const edits=[];
  let ambiguous=false;
  for(let i=0,j=0;i<u||j<v;){
    if(i<u&&j<v&&x[i].key===y[j].key){
      const k=i*cols+j;
      if(dp[k]===dp[k+cols]||dp[k]===dp[k+1])ambiguous=true;
      i++;j++;continue;
    }
    const left=i,right=j;
    while(i<u||j<v){
      if(i<u&&j<v&&x[i].key===y[j].key)break;
      const k=i*cols+j;
      if(i<u&&j<v&&dp[k]>0&&dp[k+cols]===dp[k+1]){
        // Consecutive substitutions can be traversed in either order.
        // Flag actual competing matches, not just different paths to one match.
        if(y.slice(j+1).some(w=>w.key===x[i].key)||x.slice(i+1).some(w=>w.key===y[j].key))ambiguous=true;
      }
      if(i<u&&(j===v||dp[k+cols]>dp[k+1]))i++;else j++;
    }
    const prior=x.slice(left,i),now=y.slice(right,j);
    edits.push({type:prior.length?now.length?'replaced':'removed':'added',
      prior:span(prior),now:span(now),checks:cues(prior,now)});
  }
  return {ambiguous,edits};
}
function focusRevisions(earlier,doc,revisions){
  if(!earlier||!revisions)return null;
  const items=[];
  for(const [event,v] of revisions.events.entries()){
    if(v.type!=='revised')continue;
    const x=earlier.sentences[v.oldId],y=doc.sentences[v.sentence];
    if(!x||!y||x.text!==v.old||y.start!==v.start||y.end!==v.end)throw Error('Earlier and current sentence links do not match.');
    const changes=pairChanges(x.text,y.text,x.start,y.start);
    items.push({event,previous:{start:x.start,end:x.end},current:{start:y.start,end:y.end},...changes});
  }
  return {items};
}
module.exports={pairChanges,focusRevisions,terms};
