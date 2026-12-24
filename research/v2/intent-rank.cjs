'use strict';
// A candidate ordering for revisions, evaluated separately from literal
// text differences. No label or article context enters the rule.
const {terms}=require('../../lib/revision-focus');
const filler=new Set(('a an the any another is are be am been was were has have had to and or for nor if so as that this these those which we they he she it its their there here them i our his her by in on of at from into between through with about toward towards both each such via can could will would shall should do does did given may also other same possible different moreover therefore hence thus where due e g i example case cases following only let paper work section present fig figure table figures tables show shows shown see using used use results study respectively now then simply very well first more much one further however but while all note compare new order some previously discussed fact important often latter former particular mainly corresponding result obtain obtained consider considered analysis describe described calculate calculated because relation consider clearly larger smaller typical mainly assumed obtained find found many method model approach proposed problem without based equation equations').split(' '));
function updatePriority(before,after,edits){
  const termsBefore=terms(before),termsAfter=terms(after);
  const seen=arr=>new Set(arr.map(x=>x.key.toLowerCase()));
  const old=seen(termsBefore),recent=seen(termsAfter);
  const meaningful=(key,opposite)=>!opposite.has(key)&&!filler.has(key)&&
    !/^(?:\\|\[)/.test(key)&&/[\p{L}\p{N}]/u.test(key);
  let total=0,longest=0;
  for(const edit of edits){
    const unique=new Set();
    for(const [side,arr,other] of [['prior',termsBefore,recent],['now',termsAfter,old]]){
      if(!edit[side])continue;
      for(const x of arr){
        if(x.start<edit[side].start||x.end>edit[side].end)continue;
        const k=x.key.toLowerCase();
        if(meaningful(k,other))unique.add(k);
      }
    }
    longest=Math.max(longest,unique.size);
    total+=unique.size;
  }
  return 2*longest+total;
}
module.exports={updatePriority};
