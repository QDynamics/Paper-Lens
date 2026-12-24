'use strict';
// Whole selection -> source offsets -> nested selections. Nothing is persisted here.
const assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const {createInterface}=require('node:readline');
const {analyze}=require('../../lib/manuscript');
const {parseJournal}=require('../../lib/journal');
const {sectionScope}=require('../../lib/section-scope');
const {contrast}=require('../../lib/contrast');
const profiles=require('../../lib/body-statistics.json');
const {windowSizes}=require('../../lib/signals');
const {localPayload,prepareLocal}=require('../../lib/local-sentences');
const {inspect}=require('../../lib/abstract-scan');

const sha=s=>createHash('sha256').update(s).digest('hex');
const limits={introduction:[90,150,180],figure:[90],abstract:[80]};
const budgets=['p05','p01'];
function compare(source,whole,kind,n) {
  let end=whole.tokens[n-1].end;
  while(end<whole.masked.length&&/[.!?,”’"')\]]/.test(whole.masked[end]))end++;
  const text=source.slice(0,end);
  const result=analyze(text,'auto',{profile:kind,domain:'physics'});
  const {doc,blocks}=result;
  if(doc.tex!==whole.tex||doc.tokens.length!==n)return {reason:'parse'};
  for(let i=0;i<n;i++){
    const a=whole.tokens[i],b=doc.tokens[i];
    if(a.start!==b.start||a.end!==b.end||
       whole.masked.slice(a.start,a.end)!==doc.masked.slice(b.start,b.end))return {reason:'parse'};
    const x=whole.sentences[a.sentence],y=doc.sentences[b.sentence];
    if(x.kind!==kind||y.kind!==kind||x.paragraph!==y.paragraph)return {reason:'role'};
  }
  if(blocks.some(b=>b.kind!==kind||b.section!==blocks[0].section))return {reason:'role'};
  if(blocks.some(b=>!b.eligible||b.unmatched))return {reason:'unsupported'};
  assert.deepEqual(blocks.map(b=>b.n),windowSizes(n,kind));
  const texts=localPayload(prepareLocal(result,text)).texts;
  assert.deepEqual(texts,blocks.map(b=>b.text));
  const reads=budgets.map(budget=>inspect(blocks,null,{domain:'physics',budget}));
  const spans=blocks.map((b,i)=>{
    const raw=b.raw,role=b.role;
    assert(Number.isFinite(raw));
    const codes=reads.map(bs=>bs[i].check?Number(bs[i].check.above):null);
    const row={n:b.n,role,raw,codes,hash:sha(b.text)};
    if(kind!=='abstract'&&(n===89||n===90)){
      row.both=[60,120].map(m=>contrast(b.text,profiles[m]));
      assert.equal(row.both[n===89?0:1],raw);
    }
    return row;
  });
  return {texts,value:{n,end,digest:sha(text),key:sha(JSON.stringify(texts)),spans}};
}
function group(item){
  const {meta}=item;
  const kind=meta.section;
  assert(Object.hasOwn(limits,kind));
  const source=item.text.replace(/^\ufeff/,'').replace(/\r\n?/g,'\n');
  assert.equal(sha(item.text),meta.originalDigest);
  const doc=sectionScope(parseJournal(source,'auto',kind));
  const panels={};
  const texts=[];
  for(const center of limits[kind]){
    if(meta.excluded){panels[center]='overlap';continue;}
    if(doc.tokens.length<center+1){panels[center]='short';continue;}
    const rows=Array.from({length:4},(_,k)=>compare(source,doc,kind,center-2+k));
    const fail=rows.find(x=>x.reason);
    if(fail){panels[center]=fail.reason;continue;}
    panels[center]=rows.map(x=>x.value);
    texts.push(...rows.map(x=>x.texts));
  }
  return {entry:{...meta,words:doc.tokens.length,panels},texts};
}

if(require.main===module)(async()=>{
  let count=0;
  for await(const line of createInterface({input:process.stdin,crlfDelay:Infinity})){
    const rows=JSON.parse(line).map(group);
    for(const k in rows[0].entry.panels){
      if(rows.some(x=>typeof x.entry.panels[k]==='string')){
        for(const row of rows)if(Array.isArray(row.entry.panels[k]))row.entry.panels[k]='partner';
      }
    }
    for(const {entry,texts} of rows){
      const keys=new Set(Object.values(entry.panels).filter(Array.isArray).flat().map(v=>v.key));
      const chosen=texts.filter(s=>keys.has(sha(JSON.stringify(s))));
      assert.equal(chosen.length,keys.size);
      process.stdout.write(JSON.stringify({entry,texts:chosen})+'\n');
    }
    if(++count%250===0)console.error('Checked selections from',count,'pairs');
  }
})().catch(e=>{console.error(e.stack);process.exitCode=1;});
module.exports={group};
