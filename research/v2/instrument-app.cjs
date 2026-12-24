'use strict';
// Run the ordinary document and report paths. Input and output never contain
// full published texts outside this process and its caller's local pipe.
const {readFileSync}=require('node:fs');
const {createHash}=require('node:crypto');
const assert=require('node:assert/strict');
const {compact}=require('../../lib/structure');
const {analyze,compactReview}=require('../../lib/manuscript');
const {languageView,joinDecorations}=require('../../lib/typesetting');
const {noteInputs}=require('../../lib/note-comparison');
const {createReport}=require('../../lib/audit');
const {similarity,frequencies}=require('../../lib/note-pattern');
const {weights,profiles}=require('../../lib/note-reference.json');
const sha=t=>createHash('sha256').update(t).digest('hex');
const reference={noteComparison:true,domain:'physics'};
const escaped=process.argv.includes('--escaped');
const typeset=process.argv.includes('--typeset');
function run(source,profile,format,markers=null){
  const detail=analyze(source,format,{...reference,profile});
  // Section 14 used the coordinate-preserving mask for scoring. Section 33
  // later introduced a second string for the language statistics. Verify
  // both paths separately, retaining the original historical hash checks.
  const view=typeset?languageView(detail.doc,source).doc:detail.doc;
  if(!typeset)detail.noteSources=noteInputs(detail.doc,detail.blocks);
  const result=compactReview(detail);
  if(markers)markers.push(...result.warnings.map(w=>w.start));
  const report=budget=>createReport({source,result,blocks:result.blocks,options:{...reference,profile,budget}}).research;
  const a=report('p05'),b=report('p01');
  assert.deepEqual(a.summary,b.summary); // base comparison is held constant here.
  return result.noteSources.map((item,i)=>{
    const {role,state,start,end}=item;
    const p=a.noteComparison.items[i],q=b.noteComparison.items[i];
    if(state!=='ready'||p.raw==null)return {role,state:p.state};
    const part=view.masked.slice(start,end),ref=profiles[role];
    const joined=typeset&&view.layout?.decorations?joinDecorations(part,source,start):null;
    const text=joined||compact(part);
    assert.equal(text,item.text);
    assert.equal(text.replace(/\s/g,''),compact(detail.doc.masked.slice(start,end)).replace(/\s/g,''));
    assert.equal(p.start,start);assert.equal(p.end,end);
    assert.equal(source.slice(0,start).split(/\r\n?|\n/).length,p.line);
    assert.equal(p.raw,q.raw);
    assert.equal(p.threshold,ref.p05.cut);assert.equal(q.threshold,ref.p01.cut);
    assert.ok(Math.abs(p.raw-p.effects.reduce((t,e)=>t+e.contribution,p.otherContribution))<1e-12);
    return {role,state:'ready',hash:sha(text),words:p.words,start,end,raw:p.raw,
      p05:p.state==='above',p01:q.state==='above',text};
  });
}
const roles=['abstract','introduction'];
function pair(t,tex){
  if(tex)return '\\begin{abstract}\n'+insert(t.abstract)+'\n\\end{abstract}\n\\section{Introduction}\n'+insert(t.introduction);
  const wrap=s=>s.replace(/(?:\S+[ \t]+){12}/g,v=>v.trimEnd()+'\n');
  return '# Device test 🧪\n\n## Abstract\n\n'+wrap(t.abstract)+'\n\n## Introduction\n\n'+wrap(t.introduction);
}
function insert(t){
  if(escaped)t=t.replaceAll('%','\\%');
  return t.replace(/^(\s*\S+(?:\s+\S+){10})(\s+)/,'$1 \\cite{internal2001} $x_i=0$ $2');
}
const seen=new Map();
function placeholder(t){
  if(!seen.has(t)){
    try{
      const a=frequencies(t);
      seen.set(t,a.has('t/'+t.toLowerCase())?t:'word');
    }catch{seen.set(t,'word');}
  }
  return seen.get(t);
}
function contrast(t,role){
  const tokens=t.match(/[\p{L}\p{N}_]+(?:['’‐‑-][\p{L}\p{N}_]+)*/gu)||[];
  const letters=tokens.filter(v=>/^[A-Za-z]+$/.test(v)).join(' ');
  const generic=tokens.map(placeholder).join(' ');
  const calc=v=>similarity(v,role,weights).raw;
  return {letters:calc(letters),generic:calc(generic)};
}
for(const item of JSON.parse(readFileSync(0,'utf8'))){
  const {paper,arm,input}=item;
  const markers=[];
  const joined=run(pair(input,false),'auto','auto'),tex=run(pair(input,true),'auto','latex',markers);
  for(const role of roles){
    const v=run(input[role],role,'auto').find(u=>u.role===role);
    if(!v||!v.text)throw Error(paper+' '+arm+' '+role+' '+(v?.state||'absent'));
    const {text,...record}=v;
    const summary=a=>{
      const x=a.find(u=>u.role===role);
      return x?.state==='ready'?{hash:x.hash,raw:x.raw,words:x.words}:(x?.state||'missing');
    };
    const z={paper,arm,source:sha(input[role]),...record,markdown:summary(joined),latex:summary(tex),...contrast(text,role)};
    if(escaped)assert.equal(markers.length,0);
    console.log(JSON.stringify(z));
  }
}
