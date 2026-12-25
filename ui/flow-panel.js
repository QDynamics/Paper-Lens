'use strict';
const {compareSections}=require('../lib/section-review');
const study=require('./references/intro-mean.json');
const fixed=(x,d=3)=>Number.isFinite(x)?x.toFixed(d):'—';
const percent=(n,d)=>fixed(100*n/d,2)+'%';
function mountReview({overview,blocks,options,snapshot,extra,el,button,para,goto,inspect,sourceText}){
  const flow=snapshot.flow;
  const profiles=compareSections(blocks,options);
  if(!profiles.length&&!flow?.paragraphs.length)return;
  const panel=el('div','flowReview');
  overview.append(panel);
  const fold=(title,tag)=>{
    const box=el('details','flowFold');
    const header=el('summary','',title);
    header.append(el('span','',tag));
    box.append(header);panel.append(box);
    return box;
  };
  const nav=(target,list,render)=>{
    const strip=el('div','flowNav'),view=el('div','flowBody');
    let i=0;
    const info=el('strong','');
    const back=button('‹','step',()=>update(i-1)),next=button('›','step',()=>update(i+1));
    back.setAttribute('aria-label','Previous item');
    next.setAttribute('aria-label','Next item');
    if(list.length>1){
      strip.append(back,info,next);target.append(strip);
    }
    target.append(view);
    function update(n){
      i=Math.max(0,Math.min(list.length-1,n));back.disabled=i===0;next.disabled=i===list.length-1;
      info.textContent=(i+1)+' / '+list.length;
      view.replaceChildren();
      render(view,list[i]);
    }
    update(0);
  };
  if(profiles.length){
    const flips=profiles.reduce((n,r)=>n+r.changes.length,0);
    const banner=profiles.find(r=>r.mean);
    if(banner){
      const m=banner.mean,card=el('div','flowMean'+(m.above?' flowAlert':''));
      card.append(el('b','','Introduction · '+(m.above?'above':'at or below')+' experimental line'),
        el('div','','Mean percentile '+fixed(m.score,2)+' / '+fixed(m.threshold,2)));
      if(banner.coverage?.swing.length&&Math.abs(banner.coverage.gapPP)<0.1)
        card.append(el('div','','Near the coverage cutoff · '+fixed(banner.coverage.gapPP,4)+' pp'));
      if(profiles.filter(p=>p.mean).length>1)card.append(el('small','','First eligible introduction · see all sections below'));
      panel.append(card);
    }
    const box=fold('Reference sensitivity',flips?flips+' changed':'Same decisions');
    if(flips)box.classList.add('sensitive');
    nav(box,profiles,(v,r)=>{
      v.append(el('b','',snapshot.doc.sections[r.section].title||'Section '+(r.section+1)));
      for(const [key,label,n] of [['body','Body',r.body],['introduction','Introduction',r.intro]]){
        const line=el('div','flowLine'+(key===r.active?' chosen':''));
        const rail=el('div','flowRail'),fill=el('div','');
        fill.style.width=percent(n,r.words);rail.append(fill);
        line.append(el('span','',label+(key===r.active?' ✓':'')),rail,el('strong','',percent(n,r.words)));
        v.append(line);
      }
      para(v,'Same raw scores · '+r.words+' comparable words. The selected reference (✓) controls highlights.'+
        (r.skipped?' '+r.skipped+' other windows excluded.':'')+
        (r.active==='body'?' For a pasted introduction, select Introduction in the section menu.':''));
      if(r.coverage){
        const c=r.coverage;
        para(v,'Coverage '+fixed(100*r.intro/r.words,4)+'% · line '+fixed(100*c.threshold,4)+'% · gap '+
          (c.gapPP>0?'+':'')+fixed(c.gapPP,4)+' percentage points.'+(c.swing.length?
          ' Changing the decision for one window could reverse the section result.':''),'caution');
      }
      if(r.mean){
        const m=r.mean,q=study.quantum?.[m.method]?.[options.budget];
        para(v,'Experimental mean '+fixed(m.score,4)+' / '+fixed(m.threshold,4)+' · '+
          (m.above?'above':'at or below')+'. Word-weighted percentiles retain variation below the window cutoffs. No change to highlights.');
        if(q)para(v,'Retrospective quantum check · '+q.original+'/'+q.n+' originals and '+q.rewrite+'/'+q.n+
          ' rewrites above the mean cutoff. An alert cannot identify an author.');
      }
      const list=el('details','flowTable');
      list.append(el('summary','','Window scores and cutoffs'));
      list.ontoggle=()=>{
        if(!list.open||list.childElementCount>1)return;
        para(list,'Window   /   Raw   /   Body line   /   Intro line');
        for(const b of r.rows){
          const jump=button('W'+(b.id+1)+'   '+[b.raw,b.body,b.introduction].map(x=>fixed(x,4)).join('   ')+
            (b.changed?'   ↕':''),'flowScore'+(b.changed?' switched':''),()=>inspect(b.id));
          jump.title=b.changed?'Different decisions · inspect this window':'Inspect this window';
          list.append(jump);
        }
      };
      v.append(list);
    });
  }
  if(!flow?.paragraphs.length)return;
  const review=fold('Argument & context',flow.paragraphs.length+' ¶');
  const links=new Map(flow.links.map(l=>[l.to,l]));
  nav(review,flow.paragraphs,(v,p)=>{
    const link=links.get(p.paragraph);
    const heading=button('¶ '+(p.paragraph+1)+' · '+p.kind+' · '+flow.rows[p.whole].n+' words','link',()=>goto(p));
    v.append(heading);
    const cues=el('div','flowCues');
    for(const c of p.cues)cues.append(button(c.label,'softButton',()=>goto(c)));
    if(!p.cues.length)para(cues,'No explicit argument cues found.');
    v.append(cues);
    if(link){
      const q=el('div','flowLink');
      q.append(button('¶ '+(link.from+1)+' → '+(link.to+1),'link',()=>goto(flow.rows[link.row])));
      para(q,link.question);
      for(const s of link.shared){
        const term=sourceText(s.left);
        q.append(button(term+' ↔','softButton',()=>goto({start:s.left.start,end:s.right.end})));
      }
      v.append(q);
    }
    if(p.formulae.length){
      const math=el('div','flowCues');
      para(math,'Masked in language scores · inspect symbols in the source.');
      for(const [i,f] of p.formulae.slice(0,16).entries()){
        const formula=sourceText(f);
        const safe=formula.length<=30&&!/[%\r\n]/.test(formula);
        math.append(button(safe?formula:'Formula '+(i+1),'softButton',()=>goto(f)));
      }
      if(p.formulae.length>16)math.append(button('All '+p.formulae.length+' · view paragraph','link',()=>goto(p)));
      v.append(math);
    }
    const scores=[p.whole,...p.groups,...(link?[link.row]:[])];
    para(v,'Raw context scores · '+(extra?.flow?extra.engine:'offline contrast')+'. No cutoff or authorship label. Cues are reading prompts.');
    for(const id of scores){
      const r=flow.rows[id],local=extra?.flow?.[id];
      const label={paragraph:'Whole paragraph',sentences:'Sentences',bridge:'Across paragraphs'}[r.kind];
      const line=el('div','flowLine rawLine');
      line.append(button(label+' · S'+(r.first+1)+'–'+(r.last+1),'link',()=>goto(r)),
        el('span','fine',r.n+'w'),el('b','',r.reason||(local?.clipped?'clipped':fixed(local?local.raw:r.quick))));
      v.append(line);
      if(r.text){
        const input=el('details','flowInput');
        input.append(el('summary','','Scored text'),el('p','',r.text));
        v.append(input);
      }
    }
  });
}
module.exports={mountReview};
