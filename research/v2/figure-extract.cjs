'use strict';
// Figure-linked prose. Origins come only from archived per-token labels.
// The cue subset is a reading proxy; it never contributes to an AI score.
const {createInterface}=require('node:readline');
const {createHash}=require('node:crypto');
const {Runs,norm}=require('./ledger-input.cjs');
const {protect}=require('../../lib/prose');
const {structure,compact,wordPattern}=require('../../lib/structure');
const {windows}=require('../../lib/signals');
const known=new Runs(),prior=new Runs();
const hash=s=>createHash('sha256').update(s).digest('hex');
const cue=/\b(?:ris(?:e[sn]?|ing)|rose|fell|fall(?:s|ing|en)?|(?:increas|decreas|improv|enhanc|reduc|declin|chang|compar|stabili[sz])(?:e[sd]?|ing)|trend[s]?|compared with|higher|lower|slower|faster|greater|smaller|larger|better|worse|less|more than|different from|similar to|equal to|nearly constant|unchanged|consistent with|[a-z]+er than|(?:suggest|indicate|imply|implie|exceed|outperform|deviate|demonstrate|confirm|support)[sd]?|attributed to|due to|as a result of|lead(?:s|ing)? to|responsible for|account(?:s|ed)? for)\b/i;
const caption=/^\s*(?:fig(?:ure)?\.?)\s+[Ss]?\d+(?:\s*\(?[a-z]\)?)?\s*(?:[:\u2014]|\.(?:\s|$))/i;
const normalize=s=>s.replace(/([([])\s+/g,'$1').replace(/\s+([)\],:;!?%])/g,'$1')
    .replace(/\s+\.(?=\s|$)/g,'.').replace(/\b(figs?)\s+\./gi,'$1.');
const words=s=>Array.from(s.matchAll(wordPattern),e=>e[0]);
function collect(row){
  const {part,paper,digest,text,locations,labels}=row;
  const d=structure(text);
  let j=0;
  const y=d.tokens.map(t=>{
    while(j<locations.length&&locations[j][1]<=t.start)j++;
    if(j>=locations.length||locations[j][0]>t.start||locations[j][1]<t.end)throw Error('out of bounds '+paper);
    return labels[j];
  });
  const counts={all:0,eligible:0,role:0,numeric:0,caption:0,cue:0,invalid:0,original:0,paraphrase:0,other:0};
  const chosen=new Map(),audit=new Map();
  for(const b of windows(d)){
    counts.all++;
    if(!b.eligible||b.n!==120||b.ref!=='body')continue;
    counts.eligible++;
    if(b.role!=='figure120')continue;
    counts.role++;
    const linked=[];
    for(let idx=b.from;idx<=b.to;idx++){
      const s=d.sentences[idx];
      for(const ref of s.refs){
        if(ref.kind!=='figure'||!ref.number||ref.start<b.start||ref.end>b.end)continue;
        const signal=cue.test(d.masked.slice(Math.max(s.start,b.start),Math.min(s.end,b.end)));
        linked.push({signal,ref,idx});
      }
    }
    if(!!b.numberedFigure!==!!(linked.length&&!caption.test(b.text)))throw Error('Application figure eligibility changed');
    if(!linked.length)continue;
    counts.numeric++;
    if(caption.test(b.text)){counts.caption++;continue;}
    const link=linked.find(v=>v.signal)||linked[0];
    const reading=link.signal;
    counts.cue+=Number(reading);
    const tokens=d.tokens.slice(b.first,b.first+120);
    const middle=tokens.findIndex(t=>t.end>link.ref.start);
    if(middle<0)throw Error('Missing anchor token');
    const off=Math.max(0,Math.min(60,middle-30));
    const span=compact(d.masked.slice(tokens[off].start,tokens[off+59].end));
    const views=[b.text,normalize(b.text),span,normalize(span)];
    if(views.some((s,k)=>words(s).length!==(k<2?120:60))||[0,2].some(k=>words(views[k]).join(' ')!==words(views[k+1]).join(' '))){
      counts.invalid++;continue;
    }
    // Independently sample the blind inspection before reading any token labels.
    const order=hash('evidence:'+paper+'-'+b.id);
    const key=reading?'cue':'mention';
    if(!audit.has(key)||audit.get(key).order>order)audit.set(key,{order,text:b.text,slot:b.id,bucket:key});
    const labelsHere=y.slice(b.first,b.first+120);
    const arm=labelsHere.every(a=>a===0)?'original':labelsHere.every(a=>a===2)?'paraphrase':'other';
    counts[arm]++;
    if(arm==='other')continue;
    for(const group of reading?['all','cue']:['all']){
      const k=group+arm;
      if(!chosen.has(k)||chosen.get(k).order>order)chosen.set(k,{order,arm,slot:b.id,reading,views});
    }
  }
  const index=new Map();
  for(const x of chosen.values())index.set(x.slot,x);
  const records=[...index.values()].map(x=>({...x,groups:[...chosen].filter(([k,v])=>v.slot===x.slot).map(([k])=>k.slice(0,-x.arm.length))}));
  const group=[...new Set([...records.map(r=>r.views[0]),...[...audit.values()].map(r=>r.text)])].map(norm);
  const fitted=group.some(w=>known.screen(w)),seen=part==='test'&&group.some(w=>prior.screen(w));
  if(part==='cal'&&!fitted)for(const w of group)prior.screen(w,true);
  console.log(JSON.stringify({paper,part,digest,counts,fitted,seen,records,inspect:[...audit.values()]}));
}
async function run(){
  let n=0;
  for await(const line of createInterface({input:process.stdin,crlfDelay:Infinity})){
    const r=JSON.parse(line);
    if(r.reference){
      let tokens=norm(protect(r.text).text);
      if(r.reference==='dev'){
        const start=Math.floor((tokens.length-120)/2);
        tokens=tokens.slice(start,start+120);
      }
      known.screen(tokens,true);
    }else{
      collect(r);
      if(++n%400===0)console.error(n,'papers');
    }
  }
}
run().catch(e=>{console.error(e);process.exitCode=1;});
