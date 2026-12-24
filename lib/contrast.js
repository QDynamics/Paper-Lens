'use strict';

const {shortFeatures}=require('./passages');

// Deterministic aggregate statistics for equal-length body extracts. Do not
// feed in topics, TeX control words, document roles, or the evidence checks.
function measurements(text){
  const flat=text.replace(/\s+/g,' ').trim();
  const base=shortFeatures(flat);
  const lower=flat.toLowerCase();
  const tokens=lower.match(/[\p{L}\p{N}]+(?:['’][\p{L}\p{N}]+)*/gu)||[];
  const n=tokens.length||1;
  const rate=re=>100*(lower.match(re)||[]).length/n;
  const lens=tokens.map(x=>x.length);
  const avg=lens.reduce((s,k)=>s+k,0)/n;
  const freq=new Map();
  for(const word of tokens)freq.set(word,1+(freq.get(word)||0));
  let near=0;
  for(let i=5;i<n;i++)if(tokens.slice(i-5,i).includes(tokens[i]))near++;
  return {...base,
    'Word length spread':Math.sqrt(lens.reduce((s,k)=>s+(k-avg)**2,0)/n),
    'Short function words':rate(/\b(?:of|a|to|as|at|by|if|in|for|on|with|from|an|or|and|the|is|be|it|we|are)\b/g),
    'Linking verbs':rate(/\b(?:be|is|are|was|were|being|been|has|have|had)\b/g),
    'Prepositions':rate(/\b(?:in|for|by|to|of|from|on|at|into|with|through|within|across|without|above|below|upon|between|against|among|as|via|beyond|about)\b/g),
    'Relative adverbs':rate(/\b(?:where|why|when|how|while)\b/g),
    'Present participle phrases':rate(/,\s+\w{3,}ing\b/g),
    'Result framing':rate(/\b(?:these|this|such|our|the)\s+(?:work|investigation|paper|study|analysis|finding|result|observation|insight|approach|method)s?\b/g),
    'Enumerators':rate(/\b(?:first|second|third|finally|initially|subsequently|next|firstly|secondly|lastly)\b/g),
    'Frequent function pairs':rate(/\b(?:of the|in the|to the|for the|that the|to be|it is|by the|is the|on the|in this|and the|as a|of a|is a|we can|with the|as the)\b/g),
    'Exposition verbs':rate(/\b(?:mean|consider|call|see|obtain|take|note|expect|follow|recall|observe|know|choose|write|point|indicate|find|assume|refer|argue|require|tell|suppose)s?\b/g),
    'Noun modifiers':rate(/\b\w{3,}(?:ive|al|ous|ic|able|ary|ful|ent|ant|ible)\b/g),
    'Directional words':rate(/\b(?:again|up|down|out|here|there|above|below|back|left|right|also|same|only|instead|even|still|now|already|just|too|earlier|later|again|rather|indeed)\b/g),
    'Rare terms':100*[...freq.values()].filter(k=>k===1).length/n,
    'Nearby repetition':near/n
  };
}

function contrast(text,profile,details=false){
  const x=measurements(text);
  const pieces=profile.names.map((name,i)=>{
    const z=Math.min(4,Math.max(-4,(x[name]-profile.center[i])/profile.scale[i]));
    return {name,value:z*profile.axis[i]};
  });
  const value=pieces.reduce((s,x)=>s+x.value,0);
  if(!Number.isFinite(value))throw new Error('Incompatible contrast statistics');
  if(!details)return value;
  pieces.sort((a,b)=>Math.abs(b.value)-Math.abs(a.value));
  return {value,effects:pieces.slice(0,5)};
}
module.exports={measurements,contrast};
