'use strict';
// Section 44. Exercise the actual range finder. Store hashes and counts only.
const {createInterface}=require('node:readline');
const {createHash}=require('node:crypto');
const {locate}=require('../../lib/section-selection');
const {analyze}=require('../../lib/manuscript');
const {inspect}=require('../../lib/abstract-scan');
const hash=t=>createHash('sha256').update(t).digest('hex');
const stamp=v=>hash(JSON.stringify(v));
const normalize=t=>t.replace(/\r\n?/g,'\n');
function readings(result,offset,section,budget){
  const blocks=inspect(result.blocks,null,{budget,domain:'physics'}).filter(v=>section===null||v.section===section);
  const score=blocks.filter(b=>b.check);
  const hit=score.filter(b=>b.check.above);
  return {windows:blocks.length,compared:score.length,above:hit.length,
    bounds:stamp(blocks.map(b=>[b.start-offset,b.end-offset,b.n,hash(b.text)])),
    raw:stamp(blocks.map(b=>[b.kind,b.engine,b.role,b.ref,b.eligible,b.raw])),
    threshold:stamp(blocks.map(b=>b.check&&[b.check.kind,b.check.role,b.check.n,b.check.threshold,b.check.centile])),
    flags:stamp(blocks.map(b=>b.check?.above??null))};
}
function result({text,owner,crlf}){
  const normal=normalize(text);
  const raw=crlf?normal.replace(/\n/g,'\r\n'):normal;
  const doc=analyze(normal,'auto');
  // Independent conversion between raw editor offsets and transport offsets.
  const pos=i=>crlf?i+normal.slice(0,i).split('\n').length-1:i;
  const sections={};
  for(const kind of ['abstract','introduction','results','discussion']){
    const s=doc.doc.sections.find(a=>a.kind===kind&&a.n);
    if(!s){sections[kind]={missing:true};continue;}
    const first=doc.doc.sentences[doc.doc.paragraphs[s.paragraphs[0]].sentences[0]].first;
    const tokens=doc.doc.tokens.slice(first,first+s.n);
    const loc=pos(tokens[Math.floor(tokens.length/2)].start);
    const entry=locate(raw,'auto',loc);
    const row=sections[kind]={words:s.n,section:s.id,figure:doc.doc.refs.some(
      q=>q.kind==='figure'&&q.start>=s.start&&q.end<=s.end),recognized:!!entry};
    if(!entry)continue;
    const excerpt=normalize(raw.slice(entry.start,entry.end));
    const offset=normalize(raw.slice(0,entry.start)).length;
    const sub=analyze(excerpt,entry.format,{profile:entry.profile});
    row.inRange=entry.start>=pos(s.start)&&entry.end<=pos(s.end)&&entry.start<=loc&&loc<entry.end&&
      normal.slice(offset,offset+excerpt.length)===excerpt;
    row.sameType=kind===entry.profile;
    row.content=hash(excerpt);
    row.before=stamp(tokens.map(t=>[t.start,t.end]));
    row.after=stamp(sub.doc.tokens.map(t=>[t.start+offset,t.end+offset]));
    for(const p of ['p05','p01']){
      row[p]={full:readings(doc,offset,s.id,p),part:readings(sub,0,null,p)};
    }
  }
  return {owner,source:hash(text),crlf,sections};
}
if(require.main===module)(async()=>{
  for await(const s of createInterface({input:process.stdin,crlfDelay:Infinity})){
    const r=JSON.parse(s);
    try{console.log(JSON.stringify(result(r)));}
    catch(e){console.error('Failed at',r.owner,e.message);process.exitCode=1;break;}
  }
})();
module.exports={result};
