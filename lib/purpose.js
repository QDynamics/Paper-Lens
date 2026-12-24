'use strict';
// Navigation aids for two narrow reading questions. Evidence here means
// the wording a reader can check. A citation alone does not verify a claim.
const aim=/\b(?:(?:we|they) (?:aim|seek|intend|attempt|set out|propose) to|our (?:primary |main )?(?:aim|goal|objective|intention|purpose)|(?:aim|purpose|scope|objective|goal|focus|subject)s? of (?:the |our )?(?:present|current|this|our) (?:work|study|article|report|paper|investigation)|for this purpose|to this end|in (?:an|our) effort to|in order to)\b/i;
const own=/\b(?:(?:the )?(?:this|present|current|our) (?:work|study|research|paper|investigation|article|contribution|report)|here(?:in)?[,\s]+we|our approach)\b/i;
const work=/\bwe (?:have |also |now |first |here |systematically |specifically )?(?:investigat\w*|examin\w*|stud\w+|explor\w+|address\w*|appl\w+|develop\w*|present\w*|introduc\w*|compar\w*|test\w*|report\w*|propos\w*|estimat\w*|measur\w*|demonstrat\w*|show\w*|analy[sz]\w*|discuss\w*|combin\w*|focus\w*|consider\w*|employ\w*|use[sd]?)\b/i;
const old=/\b(?:(?:previous|prior|earlier|past|recent|published) (?:work|results?|reports?|stud(?:y|ies)|experiments?|investigations?|research|attempts?|publications?)|(?:was|were|has been|have been) (?:(?:previously|recently|also|already) )?(?:reported|shown|proposed|demonstrated|developed|found|studied|observed|investigated)|previously (?:shown|described|published|reported|studied)|in the literature|et al[.]?)/i;
const claim=/\b(?:studied|reported|demonstrated|developed|investigated|indicated|showed|found|observed|analy[sz]ed|achieved|determined|suggested|proposed|pointed out|established|introduced|discussed)\b/i;
const importance=/\b(?:necessary|needed|important|highly desirable|desirable|of great interest|urgent|strong demand|essential|crucial|require[sd]?|motivated|demand for)\b/i;
const unmet=/\b(?:the literature lacks|there (?:is|remains) (?:still )?a need|(?:is|are) urgently needed|remains? (?:unclear|unexplored|unknown|an open question)|has not (?:yet )?been (?:reported|explored|investigated|established))\b/i;
function candidates(s,i,n){
  const t=s.text;
  const a=aim.exec(t),b=own.exec(t),c=work.exec(t),d=old.exec(t),e=claim.exec(t),f=importance.exec(t);
  const cited=s.citations[0];
  const early=i<.65*n,late=i>=.65*n;
  const holds=/\b(?:our (?:previous|earlier|recent|prior)|(?:we|our group) (?:previously|already|recently)|future work|in the future)\b/i.test(t);
  const explicit=!!(a||b||c);
  const link=(m,why)=>m?{start:s.start+m.index,end:s.start+m.index+m[0].length,why}:
    {start:cited.start,end:cited.end,why:'Citation marker'};
  const need=unmet.exec(t);
  const generic=a&&/^in order/i.test(a[0])&&!b&&!c;
  const purpose=a||b||c||f||need?{
    ...link(a||b||c||f||need,a?'Statement of purpose':b?'Present study':c?'Author action':'Reason to act'),
    plain:(a?5:0)+(b?5:0)+(c?3:0)+(f&&!explicit?1:0),
    anchor:(b?2:0)-(generic?3:0)+(!explicit&&need?3:0),
    support:+late*2-Number(!!(cited||d))*2-Number(holds)*6,explicit}:null;
  const prior=d||cited?{
    ...link(d,d&&/^et al/i.test(d[0])?'Named authors':'Reference to earlier research'),
    plain:(d?4:0)+(cited?2:0),support:+early+Number(!!e)*2-Number(explicit&&!holds)*3,anchor:0,
    explicit:!!(d||e)}:null;
  return {id:s.id,purpose,prior,late};
}
function rank(lines,mode){
  const pool=lines.map((s,i)=>candidates(s,i,lines.length));
  const result={};
  for(const name of ['purpose','prior']){
    const items=[];
    for(const x of pool){
      const f=x[name];
      if(!f||mode==='strict'&&!f.explicit||mode!=='anchored'&&!f.plain)continue;
      if(mode==='anchored'&&name==='purpose'&&!f.explicit&&f.anchor<=0)continue;
      const weight=f.plain+(mode==='explicit'?0:f.support)+(mode==='late'&&name==='purpose'&&x.late?3:0)+
        (mode==='anchored'?f.anchor:0);
      if(weight<(mode==='strict'?5:2))continue;
      items.push({id:x.id,weight,cue:{start:f.start,end:f.end,why:f.why}});
    }
    items.sort((a,b)=>b.weight-a.weight||a.id-b.id);
    result[name]=items.slice(0,3);
  }
  return result;
}
module.exports={rank};
