'use strict';

const {sentences,metrics,features}=require('./prose');
const MIN=30, MAX=89, TARGET=56;

// Each prose token belongs to exactly one passage. Work on same-length masked
// UTF-16 text. Physical line wraps are deliberately irrelevant.
function partition(text) {
  const words=Array.from(text.matchAll(/[\p{L}\p{N}]+(?:['’][\p{L}\p{N}]+)*/gu),m=>({a:m.index,b:m.index+m[0].length}));
  const n=words.length;
  if(n<MIN)return [];
  const boundaries=new Set();
  let k=0;
  for(const s of sentences(text.replace(/\s/g,' '))) {
    k+=s.words.length;
    boundaries.add(k);
  }
  // Dynamic programming favors sentence ends, while handling a very long
  // sentence and never stranding a short tail. No duplicated padding.
  const loss=new Float64Array(n+1).fill(Infinity),prev=new Int32Array(n+1);
  loss[0]=0;
  for(let i=MIN;i<=n;i++) {
    const penalty=boundaries.has(i)?0:5;
    for(let j=Math.max(0,i-MAX);j<=i-MIN;j++){
      const cost=loss[j]+((i-j-TARGET)/TARGET)**2+.03+penalty;
      if(cost<loss[i]){loss[i]=cost;prev[i]=j;}
    }
  }
  const parts=[];
  for(let i=n;i>0;i=prev[i]){
    const start=words[prev[i]].a;
    let end=words[i-1].b;
    while(end<text.length && /[.!?,”’"')\]]/.test(text[end]))end++;
    parts.push({start,end,n:i-prev[i]});
  }
  return parts.reverse();
}

// Extracted identically at training and inference. These are relative
// measurements of prose, with neither raw layout nor subject identifiers.
function shortFeatures(prose) {
  const m=metrics(prose);
  const f=features(m);
  const t=m.clean.toLowerCase();
  const rate=pattern=>(t.match(pattern)||[]).length*100/(m.n||1);
  return {...f,
    'Stock introductory phrases':rate(/\b(?:in (?:this|the present) (?:paper|work|article|study|research)|in recent years|the (?:aim|purpose|objective) of (?:this|our)|herein|in the field of|in an effort to|the growing)\b/g),
    'Broad claims':rate(/\b(?:enhanc\w+|leverag\w+|play\w* (?:a|an) \w+ role|valuable|effectivenes\w*|comprehensive|insight\w*|utiliz\w+|pav\w+ the way|wide range|in-depth|shed\w* light|state-of-the-art|promis\w+|better understand\w*)\b/g),
    'Result summaries':rate(/\b(?:our (?:research|results|analysis|findings|approach|study|work)|this (?:paper|study|research) (?:aims|presents|examines|offers|provides|investigates|explores)|the results (?:show|indicate|suggest|demonstrate)|these (?:results|findings) (?:show|indicate|suggest|highlight|demonstrate))\b/g),
    'Direct statements':rate(/\b(?:let|suppose|given|indeed|thus|hence|since|then|namely|denote|therefore|assume|unless|holds|implies|yields|iff|show|prove|exists|equal|every|only|below|above)\b/g),
    'Process verbs':rate(/\b(?:propos\w+|investigat\w+|examin\w+|discuss\w+|present\w*|demonstrat\w+|employ\w+|explor\w+|analy[zs]\w+|focus\w*|conduct\w+|provid\w+)\b/g),
    'Repeated sentence starts':m.lines.length?1-new Set(m.lines.map(s=>s.words[0].toLowerCase())).size/m.lines.length:0
  };
}
module.exports={partition,shortFeatures,MIN,MAX,TARGET};
