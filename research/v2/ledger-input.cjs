'use strict';
const {createInterface}=require('node:readline');
const {createHash}=require('node:crypto');
const {structure,compact}=require('../../lib/structure');
const {tokenize,protect}=require('../../lib/prose');
const {windows}=require('../../lib/signals');
const hashed=x=>createHash('sha256').update(x).digest('hex');
const print=r=>console.log(JSON.stringify(r));

// Exact 18-token comparisons. Encode dictionary IDs with a reserved escape
// so even Unicode pairs and articles with unusual units stay unambiguous.
class Runs{
  constructor(){
    this.parts=Array.from({length:64},()=>new Set());
    this.keys=new Map();
  }
  screen(words,store=false){
    let start=0;
    const ids=[];
    for(let i=0;i<words.length;i++){
      const key=words[i];
      let code=this.keys.get(key);
      if(!code&&store){
        const k=this.keys.size+1;
        code=k<65535?String.fromCharCode(k):String.fromCharCode(65535,k>>>16,k&65535);
        this.keys.set(key,code);
      }
      ids.push(code);
      if(!code)start=i+1;
      if(i-start<17)continue;
      const seq=ids.slice(i-17,i+1).join('');
      const part=this.parts[(seq.charCodeAt(0)+seq.charCodeAt(5)+seq.charCodeAt(11))%64];
      if(store)part.add(seq);
      else if(part.has(seq))return true;
    }
    return false;
  }
}
const known=new Runs(),fit=new Runs();
const norm=text=>tokenize(text.toLowerCase());
const tally=list=>list.reduce((v,k)=>{v[k]++;return v;},[0,0,0,0]);
function dag(r){
  const {part,paper,text,labels,digest,locations}=r;
  const doc=structure(text),tokens=norm(doc.masked);
  const fitted=known.screen(tokens);
  const seen=part==='derive'?false:fit.screen(tokens);
  if(!fitted&&part==='derive')fit.screen(tokens,true);
  const base={part,paper,fitted,seen};
  let at=0;
  const origin=doc.tokens.map(q=>{
    while(at<locations.length&&locations[at][1]<=q.start)at++;
    const range=locations[at];
    if(!range||range[0]>q.start||range[1]<q.end||![0,1,2,3].includes(labels[at]))throw Error('Offset '+paper);
    return labels[at];
  });
  let end=0;
  const cells=[];
  for(const b of windows(doc)){
    if(b.ref!=='body')continue;
    if(b.first<end)throw Error('Overlap');
    end=b.first+b.n;
    const counts=tally(origin.slice(b.first,end));
    const row={slot:b.id,n:b.n,origin:counts,role:b.role,text:b.text};
    cells.push(row);
  }
  if(part==='derive'){
    const z=cells.filter(x=>x.n===120).map(c=>({...c,order:hashed('match:'+paper+'-'+c.slot)}))
      .sort((a,b)=>a.order.localeCompare(b.order));
    const chosen=[0,2,3].map(i=>z.find(c=>c.origin[i]===120)).filter(Boolean);
    cells.splice(0,cells.length,...chosen);
  }
  print({...base,digest,prose:tally(origin),labels:tally(labels),cells});
}
function independent(r){
  const {part,paper,domain,origin}=r,sections={};
  let fitted=false,seen=false;
  for(const name of ['abstract','introduction','conclusion']){
    const text=r[name];
    const doc=structure(text,'auto',name==='conclusion'?'results':name);
    const words=norm(doc.masked);
    fitted||=known.screen(words);
    seen||=fit.screen(words);
    if(name==='abstract')continue;
    const section=doc.sections.find(s=>s.paragraphs.length);
    let first=null,count=0;
    for(const id of section?.paragraphs||[]){
      const p=doc.paragraphs[id];
      if(p.kind==='caption')break;
      if(first==null)first=doc.sentences[p.sentences[0]].first;
      count+=p.n;
      if(count>=120)break;
    }
    const value={prose:doc.tokens.length,digest:hashed(text)};
    if(count>=120){
      const from=doc.tokens[first].start;
      let end=doc.tokens[first+119].end;
      while(end<doc.masked.length&&/[.!?,”’"')\]]/.test(doc.masked[end]))end++;
      const t=compact(doc.masked.slice(from,end));
      if((t.match(/[a-z]/gi)||[]).length>=.85*(t.match(/\p{L}/gu)||[]).length)value.text=t;
    }
    sections[name]=value;
  }
  print({part,paper,domain,origin,sections,fitted,seen});
}
async function run(){
  let count=0;
  for await(const line of createInterface({input:process.stdin,crlfDelay:Infinity})){
    const r=JSON.parse(line);
    if(r.reference){
      let words=norm(protect(r.text).text);
      if(r.reference==='dev'){
        const start=Math.floor((words.length-120)/2);
        words=words.slice(start,start+120);
      }
      known.screen(words,true);
    }else if(r.sensitivity){
      print({part:'sensitivity',id:r.id,seen:fit.screen(norm(r.text))});
    }else{
      if(r.labels)dag(r);else independent(r);
      if(++count%500===0)console.error(r.part,count,'articles');
    }
  }
}
if(require.main===module)run().catch(e=>{console.error(e);process.exitCode=1;});
module.exports={Runs,norm};
