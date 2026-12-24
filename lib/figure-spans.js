'use strict';

// This is a reading index. Possible extensions of a reference must never
// change a numerical verdict, an AI score, or the actual citation spans.
const {resolved}=require('./figures');
const range=x=>({start:x.start,end:x.end});
const key=x=>x.number+(x.panel||'');
const keySet=refs=>[...new Set(refs.map(key))].sort().join(',');
function caption(doc,ref){
  const figs=doc.figures.filter(x=>x.kind==='figure'&&x.number===ref.number);
  const matches=figs.flatMap(f=>f.captions.filter(p=>p.panel===ref.panel));
  return matches.length===1?range(matches[0]):undefined;
}
function chain(doc,s,r){
  const label=resolved(doc,r);
  if(!r.number&&label.f?.kind!=='figure')return [];
  const number=r.number||label.f.number;
  const panel=(label.panel||r.panel||'').toLowerCase();
  if(!number||!/^s?\d+$/i.test(number)||!/^([a-z])?$/.test(panel))return [];
  const at=range(r),links=[];
  function add(number,panel,origin){
    const ref={number,panel,origin};
    links.push({...ref,at,caption:caption(doc,ref)});
  }
  let start=number,prior=panel;
  const head=doc.visible.slice(r.start,r.end);
  const plural=/^fig(?:ure)?s\b/i.test(head);
  const firstLetter=head.match(/([A-Za-z])\)?$/)?.[1];
  let rest=doc.visible.slice(at.end,Math.min(at.end+128,s.end));
  if(!r.number&&panel){
    const after=/^[\s~]*\(?([a-z])\)?(?!\w)/i.exec(rest);
    if(after&&after[1].toLowerCase()===panel){
      at.end+=after[0].length;
      rest=rest.slice(after[0].length);
    }
  }
  add(number,panel,'direct');
  // Keep the range short and explicit. A bare number after an ordinary
  // comma can be a measurement. Do not read "and a control" as panel A.
  for(let count=0;count<8;count++){
    const m=/^\s*(,?\s*(?:(?:and|or)\b|&)|,|[-\u2013\u2014]|to\b|through\b)\s*([sS]?\d+)?\s*(\(?)([a-zA-Z])\)?(?!\w)/.exec(rest);
    if(!m)break;
    const next=m[4].toLowerCase(),num=m[2]||start;
    const inclusive=/^[-\u2013\u2014]|^to$|^through$/.test(m[1]);
    if(!m[2]&&!prior||!prior&&!plural)break;
    // 3A-b can mean an inset in A.
    if(firstLetter&&/[A-Z]/.test(firstLetter)!==/[A-Z]/.test(m[4])&&!m[2]&&!m[3])break;
    if(m[2]&&/\d\s+[a-zA-Z]\b/.test(m[0])&&!plural)break;
    if(!m[2]&&next==='a'&&!m[3]&&!inclusive&&/^\s+[a-z]{2}/.test(rest.slice(m[0].length)))break;
    if(inclusive){
      if(start!==num||!prior||next<=prior||next.charCodeAt(0)-prior.charCodeAt(0)>8)break;
      for(let x=prior.charCodeAt(0)+1;x<next.charCodeAt(0);x++)add(num,String.fromCharCode(x),'range');
    }
    add(num,next,'listed');
    prior=next;start=num;
    at.end+=m[0].length;
    rest=rest.slice(m[0].length);
  }
  return links;
}
function index(doc){
  const keys=new Set(doc.figures.filter(f=>f.kind==='figure').flatMap(f=>f.labels));
  const rows=[];
  for(const p of doc.paragraphs){
    if(['caption','references','proof'].includes(p.kind)||doc.sections[p.section].proof)continue;
    const group=p.sentences.map(id=>{
      const s=doc.sentences[id];
      const refs=s.refs.filter(r=>r.kind==='figure'||keys.has(r.key)).flatMap(r=>chain(doc,s,r));
      const stop=s.refs.some(r=>r.kind==='table')||/\b(?:tables?|appendix|supporting information|supplementary material|algorithm|equation)\b/i.test(s.plain);
      const names=[...s.text.matchAll(/\bpanels?\s+\(?[a-z]\)?(?!\w)/gi)];
      const barrier=stop||/\b(?:data not shown|not shown here|unpublished|supplementary|supplemental|appendix|see also|appendices)\b/i.test(s.plain);
      const point=/^(?:this|these|such|it|they|both|thus|therefore|together|hence|we (?:also |next )?(?:find|found|show|observed?|detected|noted)|the (?:result|effect|difference|decrease|increase|same|observed|corresponding|remaining|latter|former))\b/i.test(s.plain);
      const change=/^(?:next|however|in contrast|in addition|alternatively|moreover|by contrast|to (?:determine|examine|investigate|explore|assess|test)|we (?:then|next|further|therefore) (?:tested|investigated|analyzed|examined|asked|measured))\b/i.test(s.plain);
      const named=/\bpanels?\b/i.test(s.plain);
      const only=names.length===1&&!/^panels/i.test(names[0][0])?names[0]:null;
      const local=only&&!/^\s*(?:and|or|[-\u2013\u2014]|,)\s*\(?[a-z]\b/i.test(s.text.slice(only.index+only[0].length))?
        {panel:only[0].replace(/\)$/, '').slice(-1).toLowerCase(),start:s.start+only.index,end:s.start+only.index+only[0].length}:null;
      return {id,section:s.section,paragraph:p.id,...range(s),stop,barrier,change,point,named,local,refs};
    });
    if(!group.some(x=>x.refs.length))continue;
    for(const [i,x] of group.entries()){
      if(!x.local||x.refs.length||x.barrier)continue;
      const prev=group[i-1];
      if(!prev?.refs.length||prev.barrier)continue;
      const candidates=[...prev.refs,...(group[i+1]?.refs||[])];
      const number=prev.refs[0].number;
      if(candidates.some(r=>r.number!==number))continue;
      const ref={number,panel:x.local.panel,at:prev.refs[0].at,origin:'named'};
      x.namedRef={...ref,caption:caption(doc,ref)};
    }
    rows.push(group);
  }
  return rows;
}
function adjacent(group,i,step,limit){
  for(let n=1;n<=limit;n++){
    const item=group[i+step*n];
    if(!item||item.stop)return null;
    if(item.refs.length)return item;
  }
  return null;
}
function links(rows,style='direct'){
  const out=[];
  for(const group of rows)for(const [i,x] of group.entries()){
    let anchor=x;
    if(!x.refs.length){
      if(x.stop||style==='direct')continue;
      if(x.named){
        if(x.namedRef)out.push({sentence:x.id,section:x.section,paragraph:x.paragraph,...range(x),
          anchor:group[i-1].id,distance:1,local:range(x.local),refs:[x.namedRef]});
        continue;
      }
      const left=adjacent(group,i,-1,2),right=adjacent(group,i,1,2);
      if(left&&right&&keySet(left.refs)!==keySet(right.refs)){
        if(style!=='nearest'||i===0||left.id!==x.id-1||right.id===x.id+1)continue;
      }
      anchor=left||right;
      if(!anchor||style==='near'&&Math.abs(x.id-anchor.id)>1)continue;
      if(style==='one'&&keySet(anchor.refs).includes(','))continue;
      if(['guarded','single','anaphora','next'].includes(style)){
        const delta=x.id-anchor.id;
        if(x.barrier||anchor.barrier||anchor.refs.some(r=>/^s/i.test(r.number)))continue;
        if(Math.abs(delta)>1||delta>0&&x.change)continue;
        const multiple=keySet(anchor.refs).includes(',');
        if(multiple&&(style==='single'||!x.point))continue;
        if(style==='anaphora'&&!(x.point&&delta>0||left&&right))continue;
        if(style==='next'&&delta<0)continue;
      }
    }
    out.push({sentence:x.id,section:x.section,paragraph:x.paragraph,...range(x),anchor:anchor.id,
      distance:x.id-anchor.id,refs:anchor.refs});
  }
  return out;
}
module.exports={index,links};
