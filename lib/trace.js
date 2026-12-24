'use strict';

// This is a navigation aid only. No candidate produced here can feed an
// authorship score or a verification decision. IDs address the current draft.
const common=new Set(('the of in to we and for is with by at from on as an were was or be which that are it its this these can into our may under than other over between across as there their when they such each both has have had been were also only all where use using used uses show shown shows found find observe observed compared reported compare result results data above below several without more most less one two three depicts indicates figures figure figs fig tables table tab panel panels demonstrate within case cases present study previous paper here will later before after each either through about could would should same first last respectively give given following further well some very thus but while there then when see text therefore since however both made obtained other between corresponding method methods value values different experiments experimental experiment numerical measured measurement measurements analysis simulations simulation simulated reference described section new possible does not now was than need larger smaller higher lower along order chosen together also which zero again respectively whose onto what whether unlike take takes shown terms about curve curves statement plots plot plotted dashed dotted solid lines noted').split(' '));
function stem(w){
  if(w.length<5)return w;
  return w.replace(/ies$/,'y').replace(/(ss|sh|ch|x|z)es$/,'$1').replace(/(?<![siu])s$/,'').replace(/(?:ing|ed)$/,'').replace(/e$/,'');
}
function lexical(text){
  const terms=new Map(),pairs=new Set();
  const base=text.normalize('NFKC').replace(/\b(?:fig(?:ure)?s?|eqs?|tab(?:le)?s?)\.?\s*~?\s*\d+(?:\s*\(?[a-z]\)?)?(?!\w)/gi,' ');
  let last=null,n=0;
  for(const match of base.matchAll(/[A-Za-z\u0370-\u03ff][A-Za-z\u0370-\u03ff0-9]*/gu)){
    const w=match[0],lower=w.toLowerCase();
    if(w.length>70||common.has(lower)||w.length<3&&!/^(?:[A-Z]{2}|[\u0370-\u03ff])$/u.test(w))continue;
    const key=stem(lower);
    if(key.length<2&&!/[\u0370-\u03ff]/u.test(key))continue;
    const entry=terms.get(key);
    if(entry)entry.count++;
    else terms.set(key,{word:w,count:1});
    if(last)pairs.add(last+' '+key);
    last=key;
    n++;
  }
  return {terms,pairs,n};
}
function makeIndex(texts){
  const features=texts.map(lexical),lookup=new Map(),df=new Map();
  let n=0;
  for(const [id,f] of features.entries()){
    n+=f.n;
    for(const t of f.terms.keys()){
      if(!lookup.has(t))lookup.set(t,[]);
      lookup.get(t).push(id);
    }
  }
  for(const [key,set] of lookup)df.set(key,Math.log(1+(features.length-set.length+.5)/(set.length+.5)));
  return {features,df,lookup,average:Math.max(1,n/Math.max(1,features.length))};
}
function retrieve(index,query,omit=()=>false){
  const {features,df,lookup,average}=index;
  const items=new Map();
  const terms=[...query.terms.keys()].filter(t=>df.has(t)).sort((a,b)=>df.get(b)-df.get(a)).slice(0,160);
  for(const term of terms){
    const mass=df.get(term);
    for(const id of lookup.get(term)){
      if(omit(id))continue;
      if(!items.has(id))items.set(id,{id,score:0,shared:[],phrases:[]});
      const row=items.get(id),target=features[id],{count,word}=target.terms.get(term);
      row.score+=mass*2.2*count/(count+1.2*(.45+.55*target.n/average));
      row.shared.push(word);
    }
  }
  const pairs=[...query.pairs].slice(0,240);
  for(const row of items.values()){
    if(row.shared.length<2)continue;
    const target=features[row.id];
    for(const pair of pairs)if(target.pairs.has(pair)){
      const [a,b]=pair.split(' ');
      row.score+=.9*(df.get(a)+df.get(b));
      row.phrases.push(target.terms.get(a).word+' · '+target.terms.get(b).word);
    }
  }
  return [...items.values()].sort((a,b)=>b.score-a.score||a.id-b.id);
}
function plausible(x){return x.shared.length>=3||x.shared.length>=2&&!!x.phrases.length;}
function distinct(rows,available){
  if(!rows.length||available<2)return false;
  const first=rows[0];
  return first.shared.length>=3&&first.phrases.length>=2&&first.score>=3*(rows[1]?.score||0);
}
// Build a bounded overview. A long methods section must not crowd out the
// abstract or the conclusion. Each matching sentence remains addressable
// through its paragraph. Links to captions have their own search space.
function trace(doc){
  const ps=doc.paragraphs,ss=doc.sentences;
  if(ps.length<2)return {routes:[],available:ps.length,omitted:0};
  const prose=p=>p.sentences.map(i=>ss[i].plain).join(' ');
  const proseById=ps.map(prose);
  const groups=new Map();
  for(const p of ps)if(p.float!=null){
    if(!groups.has(p.float))groups.set(p.float,[]);
    groups.get(p.float).push(p);
  }
  const floats=[...groups.entries()].map(([id,parts])=>({object:doc.figures[id],parts}));
  const caps=floats.filter(f=>f.object?.kind==='figure');
  const capIndex=makeIndex(caps.map(x=>x.parts.map(p=>proseById[p.id]).join(' ')));
  const index=makeIndex(proseById);
  const anchors=ps.filter(p=>p.kind!=='caption');
  const refs=p=>p.sentences.flatMap(s=>ss[s].refs).filter(r=>['figure','table','reference'].includes(r.kind));
  const priority=p=>p.kind==='abstract'?0:p.kind==='introduction'?1:refs(p).length?2:
    ['discussion','conclusion'].includes(p.kind)?3:p.kind==='results'?4:5;
  const chosen=anchors.map(p=>({p,rank:priority(p)})).sort((a,b)=>a.rank-b.rank||a.p.id-b.p.id)
    .slice(0,96).map(x=>x.p).sort((a,b)=>a.id-b.id);
  const label=p=>['introduction','abstract'].includes(p.kind)?p.kind:'body';
  const routes=[];
  for(const p of chosen){
    const q=index.features[p.id];
    const matches=[];
    const count=new Map();
    const lexicalLink=(target,row,how,figure)=>({target:target.id,how,figure,
      words:row.shared.slice(0,6),pairs:row.phrases.slice(0,3)});
    const same=(i)=>ps[i].section===p.section||ps[i].kind==='caption';
    for(const row of retrieve(index,q,same)){
      if(!plausible(row))continue;
      const to=ps[row.id],key=label(to);
      const n=count.get(key)||0;
      if(n>=2)continue;
      matches.push(lexicalLink(to,row,'wording'));
      count.set(key,n+1);
      if(matches.length>=6)break;
    }
    const references=refs(p);
    const unresolved=[];
    const direct=[];
    for(const r of references){
      const found=floats.filter(x=>x.object&&(x.object.labels.includes(r.key)||x.object.key===r.key||
        r.number&&r.number===x.object.number&&r.kind===x.object.kind));
      if(found.length!==1){
        if(r.kind!=='reference')unresolved.push(r.key);
        continue;
      }
      const {parts,object}=found[0];
      const panel=r.panel||object.labelPanels.find(x=>x.key===r.key)?.panel||'';
      const part=parts.find(t=>panel&&t.panel===panel)||parts[0];
      if(!direct.some(t=>t.target===part.id&&t.panel===panel))
        direct.push({target:part.id,how:'reference',figure:object.id,panel,key:r.key,words:[],pairs:[]});
    }
    if(!references.length&&caps.length>=2){
      const ranked=retrieve(capIndex,q);
      if(distinct(ranked,caps.length)){
        const row=ranked[0],candidate=caps[row.id];
        const best=candidate.parts.find(t=>!t.panel)||candidate.parts[0];
        matches.push(lexicalLink(best,row,'caption candidate',candidate.object.id));
      }
    }
    routes.push({source:p.id,matches:[...direct,...matches],unresolved:[...new Set(unresolved)]});
  }
  return {routes,available:anchors.length,omitted:anchors.length-chosen.length};
}
module.exports={lexical,makeIndex,retrieve,plausible,distinct,trace};
