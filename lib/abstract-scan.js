'use strict';
// Optional local context around *one* eligible abstract. A score refers to
// its full 60 words. The shorter target is used only for navigation/counting.
const refs=require('./context-thresholds.json');
const {contextSlices,values}=require('./neighborhood');
const {selected}=require('./signals');
const {validEnvelope}=require('./adapters');
const {attachParagraphs,validateParagraphs}=require('./paragraph-scan');
const field=require('./field-checks.json');
const {temporal}=require('./temporal');
const numbered=require('./figure-reference.json');
const expert=require('./references/figure-summary.json');
const matched=require('./matched-reference.json');
const cross=require('./cross-reference.json');
const bodyHistory=require('./body-language.json').historical;
function empirical(role,method,budget,domain){
  const history=method==='cross'?cross.historical:method==='edits'?bodyHistory:null;
  const counts=history?history[role]?.[budget]?.[domain]:field[role]?.[method]?.[budget]?.[domain];
  if(!Array.isArray(counts))return null;
  const [alerts,n,fraction,low,high]=counts;
  return {alerts,n,fraction,low,high,role,method,budget,domain};
}

function layout(blocks,enabled,sources=null){
  const texts=blocks.filter(b=>b.eligible).map(b=>b.text);
  const base=texts.length;
  const groups=[];
  if(enabled)for(const b of blocks){
    if(!b.eligible||b.unmatched||b.ref!=='abstract')continue;
    const spans=contextSlices(b.view,b.start);
    if(!spans.length||spans.reduce((s,x)=>s+x.hi-x.lo,0)!==b.n)continue;
    groups.push({block:b.id,start:texts.length,spans});
    for(const span of spans)texts.push(span.text);
  }
  const plan={texts,base,groups};
  if(sources!=null)plan.paragraphs=attachParagraphs(texts,sources);
  return plan;
}
function inspect(blocks,extra=null,options={}){
  const {budget='p05',domain='physics',neighborhood=false}=options;
  if(!['p05','p01'].includes(budget)||!['physics','general'].includes(domain))throw Error('Unknown reference settings.');
  const plan=layout(blocks,neighborhood,options.paragraphs?options.paragraphSources:null);
  if(options.paragraphs&&!plan.paragraphs)throw Error('Missing paragraph inputs.');
  validateParagraphs(plan,extra,options);
  if(extra&&!validEnvelope(extra,plan.texts.length))throw Error('Detector output does not match this scan. Check the window settings and score again.');
  const primary=selected(blocks,extra?{...extra,rows:extra.rows.slice(0,plan.base)}:null,budget,domain,options.abstractMetric,options.bodyMetric);
  const openings=new Set();
  for(const b of primary){
    const isFirst=!openings.has(b.section);
    openings.add(b.section);
    if(b.temporal)delete b.temporal;
    if(b.figureStudy)delete b.figureStudy;
    if(b.expertStudy)delete b.expertStudy;
    if(b.matchedStudy)delete b.matchedStudy;
    if(b.validation)delete b.validation;
    if(!b.check||!b.role)continue;
    b.validation=empirical(b.role,b.engine,budget,domain);
    const expertSet=expert[b.role]?.[b.engine]?.[domain+'-'+budget];
    if(expertSet&&!b.transferred&&!b.clipped&&b.eligible&&b.check.threshold===expertSet.threshold){
      b.expertStudy={...expertSet,corpus:'AnaFig',scope:'standalone-expert-summary',words:b.n,domain,budget,method:b.engine};
    }
    const sensitivity=temporal(b,domain);
    if(sensitivity)b.temporal=sensitivity;
    const anchor=b.role==='abstract0'||(b.n===120&&(b.role==='introduction120'&&isFirst||
      b.role==='figure120'&&b.numberedFigure));
    if(domain==='physics'&&anchor&&b.check.role===b.role&&b.eligible&&!b.clipped&&!b.transferred){
      const row=b.engine==='cross'?cross.matched[b.role]?.[budget]:matched[b.role]?.[b.engine]?.[budget];
      if(row&&row.threshold===b.check.threshold){
        b.matchedStudy={...row,role:b.role,method:b.engine,budget,
          source:'matched-drafts',scope:b.role==='abstract0'?'whole-abstract':'first-120-words',
          generator:'gpt-6.3-astra',independent:false};
      }
    }
    if(domain==='physics'&&b.numberedFigure&&b.role==='figure120'&&b.check.role===b.role&&
        b.n===120&&!b.clipped&&b.eligible&&!b.transferred){
      const values=b.engine==='cross'?cross.figure[budget]:numbered[b.engine]?.[budget];
      if(values&&values.threshold===b.check.threshold){
        b.figureStudy={...values,corpus:'DAGPap24',comparison:'same-paper-different-passages',method:b.engine,budget};
      }
    }
  }
  const method=extra?.engine||'rank';
  for(const group of plan.groups){
    const b=primary[group.block];
    const {physics,general}=refs.dense[method];
    const cutoff=domain==='physics'?Math.max(physics[budget],general[budget]):general[budget];
    const rows=group.spans.map((x,j)=>{
      const r=extra?.rows[group.start+j];
      return {...x,raw:r?r.margin:values(x.text).rank,clipped:!!r?.clipped};
    });
    const complete=!b.clipped&&rows.every(r=>!r.clipped);
    for(const r of rows)r.above=complete&&r.raw>cutoff;
    b.neighborhood={method,complete,rows,cutoff,budget,domain,validation:empirical('abstractContext',method,budget,domain),general:general[budget],generalN:general.n,
      physics:physics[budget],physicsN:physics.n,max:complete?Math.max(...rows.map(r=>r.raw)):null,
      count:complete?rows.filter(r=>r.above).length:null,
      words:complete?rows.filter(r=>r.above).reduce((n,r)=>n+r.hi-r.lo,0):null};
  }
  return primary;
}
module.exports={layout,inspect,empirical};
