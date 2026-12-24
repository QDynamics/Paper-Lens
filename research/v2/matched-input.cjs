'use strict';
// Every main result has a 120-token alignment and a product-window counterpart.
// Keep one result per paper, origin, role and input path, even when unavailable.
const {readFileSync}=require('node:fs');
const {createHash}=require('node:crypto');
const assert=require('node:assert/strict');
const {norm}=require('./ledger-input.cjs');
const {structure,compact}=require('../../lib/structure');
const {score,selected,reference,abstractValue,bodyValue}=require('../../lib/signals');
const {local}=require('../../lib/detect');
const {contrast}=require('../../lib/contrast');
const profiles=require('../../lib/body-statistics.json');
const roles=['abstract','introduction','figure'];
const sha=t=>createHash('sha256').update(t).digest('hex');
const refKey=r=>r==='abstract'?'abstract0':r+'120';
function runs(t){
  const tokens=norm(structure(t,'plain').masked),set=new Set();
  for(let i=11;i<tokens.length;i++)set.add(tokens.slice(i-11,i+1).join(' '));
  return set;
}
function overlap(r){
  const material=['title','note','caption'].map(k=>runs(r.material[k]));
  const original=roles.map(k=>runs(r.original[k]));
  const generated=roles.map(k=>runs(r.generated[k]));
  const compare=(set,targets)=>[...set].filter(z=>targets.some(b=>b.has(z))).map(sha).sort();
  return Object.fromEntries(roles.map((k,i)=>[k,{target:compare(generated[i],original),
    prompt:compare(generated[i],material),sharedPromptOriginal:compare(original[i],material)}]));
}
function refs(kind,role){
  const row={};
  for(const engine of [...(kind==='abstract'?['rank','combined']:['contrast','edits']),'desklib','luca']){
    const pair={};
    for(const budget of ['p05','p01']){
      const z=reference(0,kind,engine,budget,role);
      if(!z||z.role!==role)throw Error('Unknown role '+role);
      pair[budget]=z.threshold;pair.n=z.n;pair[budget+'Base']=z.base;pair[budget+'Role']=z.roleCutoff;
    }
    row[engine]=pair;
  }
  return row;
}
function head(d,role){
  const n=d.tokens.length;
  if(n<120)return {status:'short',n};
  const view=d.masked.slice(d.tokens[0].start,d.tokens[119].end),text=compact(view);
  const letters=text.match(/\p{L}/gu)||[];
  if(!letters.length||(text.match(/[a-z]/gi)||[]).length/letters.length<.85)return {status:'language',n:120};
  const raw=role==='abstract'?local(text,'masked').meanRank:contrast(text,profiles['120'],true).value;
  const more=role==='abstract'?abstractValue(view,raw,'combined'):bodyValue(view,raw);
  return {text,n:120,role:refKey(role),status:'ok',base:raw,phrase:more?.raw??null};
}
function first(source,role){
  const doc=structure(source,'auto',role==='figure'?'results':role);
  const group=score(doc),b=group[0];
  const expected=role==='abstract'?'abstract':'body';
  const lengths={whole:doc.tokens.length,windows:group.length,
    eligible:group.reduce((v,x)=>v+(x.eligible?x.n:0),0),
    checked:group.reduce((v,x)=>v+(x.check?x.n:0),0),
    inRole:group.reduce((v,x)=>v+(x.check&&x.ref===expected&&x.role===refKey(role)?x.n:0),0)};
  if(!b)return {lengths,status:'empty',n:0};
  const meta={lengths,n:b.n,role:b.role,kind:b.kind,ref:b.ref,transferred:b.transferred};
  if(!b.eligible)return {...meta,status:'language'};
  if(b.ref!==expected||b.role!==refKey(role))return {...meta,status:'different role or length'};
  const more=selected([b],null,'p05','physics','combined','edits')[0];
  return {...meta,text:b.text,status:'ok',base:b.raw,phrase:more.engine===b.engine?null:more.raw};
}
const bounds=Object.fromEntries(roles.map(role=>[role,refs(role==='abstract'?'abstract':'body',refKey(role))]));
const results=[];
for(const r of JSON.parse(readFileSync(0,'utf8'))){
  const paper=r.material.paper;
  assert.equal(paper,r.generated.paper);
  const cells=[],shared=overlap(r);
  for(const role of roles)for(const origin of ['original','generated']){
    const source=r[origin][role];
    const d=structure(source,'plain',role);
    if(origin==='generated')assert.ok(d.tokens.length>=120);
    for(const [path,value] of [['equal',head(d,role)],['app',first(source,role)]]){
      const id=[paper,role,origin,path].join('-');
      if(value.status==='ok'){
        assert.equal(value.role,refKey(role));assert.ok(Number.isFinite(value.base));
        value.hash=sha(value.text);
      }
      cells.push({paper,origin,target:role,path,id,source:sha(source),words:d.tokens.length,...value});
    }
  }
  results.push({paper,shared,cells});
}
process.stdout.write(JSON.stringify({bounds,results}));
