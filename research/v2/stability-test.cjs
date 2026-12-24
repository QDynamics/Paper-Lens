'use strict';
const assert=require('node:assert/strict');
const {createInterface}=require('node:readline');
const {createHash}=require('node:crypto');
const {analyze}=require('../../lib/manuscript');
const {stability,prepareStability}=require('../../lib/stability');
const {parseJournal}=require('../../lib/journal');
const {selected}=require('../../lib/signals');
const {parseSource,languageView,scored}=require('../../lib/typesetting');
const {sectionScope}=require('../../lib/section-scope');
const hash=s=>createHash('sha256').update(s).digest('hex');
const slice=(t,x)=>t.slice(x.start,x.end);
function concatenate(sentences){
  const parts=[];
  let last=null;
  for(const [p,t] of sentences){
    if(parts.length)parts.push(p===last?' ':'\n\n');
    parts.push(t);last=p;
  }
  return parts.join('');
}
function alter(d,bs,t){
  const runs=[];
  for(const b of bs){
    if(b.kind==='abstract'||!b.check||b.ref!=='body'||d.sections[b.section].proof)continue;
    const old=runs.at(-1);
    if(old&&old.k===b.kind&&old.scope===b.section&&old.a+old.n===b.first)old.n+=b.n;
    else runs.push({k:b.kind,scope:b.section,a:b.first,n:b.n});
  }
  if(!runs.length)return null;
  runs.sort((a,b)=>b.n-a.n||a.a-b.a);
  const start=d.tokens[runs[0].a].start;
  return {text:t.slice(0,start)+'Specifically, '+t.slice(start),n:runs[0].n};
}
// Independent per-token association. Do not use the application's overlap
// runs, its cache of earlier scores, or the UI's classifier selector.
function indexed(raw,doc,blocks){
  const items=new Map(),seen=new Set(),tokens=[];
  for(const b of blocks){
    if(!b.check||b.clipped||b.unmatched||!b.eligible||doc.sections[b.section].proof)continue;
    for(let j=0;j<b.n;j++){
      assert(!tokens[b.first+j]);tokens[b.first+j]=b;
    }
  }
  for(const s of doc.sentences){
    const key=slice(raw,s);
    if(seen.has(key)){items.delete(key);continue;}
    seen.add(key);
    items.set(key,{s,tokens:doc.tokens.slice(s.first,s.first+s.n).map((t,i)=>({
      owner:tokens[s.first+i],pos:t.start-s.start,tail:t.end-s.start,at:t.start}))});
  }
  return items;
}
function count(a,b,old,text,product){
  let same=0,unique=0,checked=0,both=0,entered=0,left=0,changed=0;
  const flips=new Map();
  for(const [key,v] of b){
    const r=a.get(key);
    if(!r||r.tokens.length!==v.tokens.length||v.tokens.some((u,j)=>
        u.pos!==r.tokens[j].pos||u.tail!==r.tokens[j].tail))continue;
    unique++;same+=v.tokens.length;
    let any=false,diff=false;
    for(const [i,word] of v.tokens.entries()){
      const x=r.tokens[i].owner,y=word.owner;
      if(!x||!y||x.kind!==y.kind||x.role!==y.role||x.n!==y.n||x.ref!==y.ref)continue;
      assert.equal(x.check.threshold,y.check.threshold);assert.equal(x.engine,y.engine);
      checked++;any=true;
      if(x.check.above===y.check.above)continue;
      diff=true;
      if(y.check.above)entered++;else left++;
      flips.set(word.at,[x.id,y.id,x.raw,y.raw,y.check.threshold,y.check.above,word.tail+v.s.start]);
    }
    if(any)both++;
    if(diff)changed++;
  }
  for(const x of product.items){
    const t=slice(text,x.current);
    assert(t===slice(old,x.earlier)&&a.get(t).s.id===x.oldId&&b.get(t).s.id===x.sentence);
    for(const c of x.changes){
      const match=b.get(t).tokens.filter(p=>p.at>=c.at.start&&p.at<c.at.end);
      assert.equal(match.length,c.words);
      assert.equal(match[0].at,c.at.start);
      assert.equal(match.at(-1).tail+x.current.start,c.at.end);
      for(const token of match){
        const entry=flips.get(token.at);
        assert.deepEqual(entry,[c.old.id,c.current.id,c.old.raw,c.current.raw,c.cutoff,c.direction==='entered',token.tail+x.current.start]);
        assert.equal(c.current.at.start,token.owner.start);
        assert.equal(c.current.at.end,token.owner.end);
        const was=a.get(t).tokens.find(v=>v.pos===token.pos).owner;
        assert.equal(c.old.at.start,was.start);assert.equal(c.old.at.end,was.end);
        flips.delete(token.at);
      }
    }
  }
  assert.equal(flips.size,0);
  assert.deepEqual([product.sameSentences,product.sameWords,product.compared,product.paired,
    product.items.length,product.entered,product.left],[unique,same,checked,both,changed,entered,left]);
  return {sentences:unique,words:same,compared:checked,comparable:both,changed,entered,left};
}
function visit(r,archive=false){
  const real=r.group==='history';
  const old=real?concatenate(r.a):r.text,format=real?'plain':'auto';
  // Freeze the edit at its original position even if a journal reference
  // now joins two sentence fragments. Never change the pair to fit the app.
  const original=sectionScope(parseSource(old,format));
  const before=archive?original:sectionScope(parseJournal(old,format));
  const initial=scored(languageView(before,old),old,null,{});
  const edit=real?{text:concatenate(r.b)}:alter(original,
    archive?initial:scored(languageView(original,old),old,null,{}),old);
  if(!edit)return {skip:'no-region'};
  const text=edit.text;
  let result;
  if(archive){
    const doc=sectionScope(parseSource(text,format));
    const blocks=scored(languageView(doc,text),text,null,{});
    for(const b of blocks)if(doc.sections[b.section].proof){b.unmatched='proof';b.check=null;}
    const earlier=parseSource(old,format);
    result={doc,blocks,sameContext:prepareStability(doc,text,blocks,format,{prior:old},null,earlier)};
  }else result=analyze(text,format,{prior:old});
  const out={before:hash(old),after:hash(text),initial:before.tokens.length,words:result.doc.tokens.length,
    longest:edit.n,table:{}};
  if(!real)assert.equal(out.words,out.initial+1);
  for(const metric of ['contrast','edits','cross']){
    out.table[metric]={};
    for(const budget of ['p05','p01']){
      const set=blocks=>selected(blocks,null,budget,'physics','rank',metric);
      const y=set(result.blocks),x=set(initial);
      const z=stability(result.sameContext,y);
      out.table[metric][budget]=count(indexed(old,before,x),indexed(text,result.doc,y),old,text,z);
    }
  }
  return out;
}
async function run(){
  let i=0;
  for await(const line of createInterface({input:process.stdin,crlfDelay:Infinity})){
    const r=JSON.parse(line);
    const rows=[true,false].map(archive=>({id:r.id,group:r.group,version:r.version,...visit(r,archive)}));
    assert.equal(rows[0].before,rows[1].before);
    assert.equal(rows[0].after,rows[1].after);
    console.log(JSON.stringify(rows));
    if(++i%100===0)console.error(i,'pairs checked');
  }
}
if(require.main===module)run().catch(e=>{console.error(e);process.exitCode=1;});
module.exports={visit};
