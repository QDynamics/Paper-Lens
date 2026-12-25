'use strict';
const {compareSections}=require('./section-review');
const {flowReport}=require('./flow');
const {panelReport}=require('./panel-index');
const {omissions}=require('./omissions');
const {measured}=require('./local-sentences');
const {inspectionReport}=require('./inspection');
const {roleReport}=require('./abstract-roles');
const observationStudy=require('./observation-policy');
// Shared JSON report for the HTML, webview and CLI. Do not spread a full
// snapshot: text, old manuscript, data points and images stay out of it.
const {summarize}=require('./signals');
const {grouped}=require('./aggregate');
const {locality}=require('./locality');
const {targetsView}=require('./quarters');
const {noteComparison}=require('./note-comparison');
const {compareSubject}=require('./subject-comparison');
const {layout}=require('./abstract-scan');
const {paragraphView}=require('./paragraph-scan');
const {inspectThree}=require('./triple');
const {versionView}=require('./version-comparison');
const {stability}=require('./stability');
const versionTransfer=require('./version-transfer');
const readingReference=require('./reading-reference.json');
const figureReadingStudy=require('./references/figure-reading.json');
const {sources,describe}=require('./project');

function indexLines(text,project=null){
  const offsets=[0];
  for(const m of text.matchAll(/\r\n?|\n/g))offsets.push(m.index+m[0].length);
  return r=>{
    if(!r||!Number.isSafeInteger(r.start)||!Number.isSafeInteger(r.end)||
      r.start<0||r.end<r.start||r.end>text.length)return undefined;
    let lo=0,hi=offsets.length;
    while(lo+1<hi){
      const mid=(lo+hi)>>>1;
      if(offsets[mid]<=r.start)lo=mid;else hi=mid;
    }
    const position={start:r.start,end:r.end,line:lo+1,column:r.start-offsets[lo]+1};
    if(project)position.sources=sources(project,r.start,r.end);
    return position;
  };
}
async function fingerprint(text){
  if(!globalThis.crypto?.subtle)throw Error('This environment cannot fingerprint local inputs.');
  const digest=await globalThis.crypto.subtle.digest('SHA-256',new TextEncoder().encode(text));
  return Array.from(new Uint8Array(digest),v=>v.toString(16).padStart(2,'0')).join('');
}
function inputDigests(source,prior='',data=[]){
  return Promise.all([fingerprint(source),prior.trim()?fingerprint(prior):null,data.length?fingerprint(JSON.stringify(data)):null])
    .then(([draft,previous,evidence])=>({draft,previous,evidence}));
}
function createReport({source,result,blocks,options={},data=[],fingerprints,extra=null,imported=false,version='2.1.0',project=null}){
  const position=indexLines(source,project),d=result.doc;
  const words=d.words??d.tokens.length;
  const bySection=new Map(),byParagraph=new Map();
  for(const b of blocks){
    if(!bySection.has(b.section))bySection.set(b.section,[]);
    bySection.get(b.section).push(b);
    for(let p=b.paragraph;p<=d.sentences[b.to].paragraph;p++){
      if(!byParagraph.has(p))byParagraph.set(p,[]);
      byParagraph.get(p).push(b.id);
    }
  }
  const link=r=>r.external!=null?{series:r.external,point:r.point,label:r.label}:{...position(r),label:r.label};
  const summary=summarize(blocks,words);
  const notes=noteComparison(result.noteSources,options,position);
  const subject=compareSubject(d,result.blocks,options,position);
  const paragraphs=options.paragraphs?paragraphView(layout(result.blocks,options.neighborhood,result.paragraphSources),extra,options,position):null;
  const versions=versionView(result.versionPair,options,position,options.prior?indexLines(options.prior):undefined);
  if(versions?.available)versions.transfer={study:versionTransfer.study,historicalOnly:versionTransfer.historicalOnly,
    limits:versionTransfer.limits,use:versionTransfer.use,results:versionTransfer[versions.budget]};
  const {legacy}=result;
  const windows=blocks.map(b=>{
    const base={id:b.id,...position(b),section:b.section,kind:b.kind,words:b.n,role:b.role,
      firstSentence:b.from,lastSentence:b.to,firstParagraph:b.paragraph,lastParagraph:d.sentences[b.to].paragraph};
    if(!b.eligible)return {...base,state:'unsupported-language'};
    const group=b.neighborhood;
    const contexts=group&&{method:group.method,complete:group.complete,max:group.max,threshold:group.cutoff,
      historical:group.validation,above:group.count,aboveWords:group.words,
      rows:group.rows.map(r=>({target:position(r),context:position({start:r.contextStart,end:r.contextEnd}),raw:r.raw,
        clipped:r.clipped,above:group.complete?r.above:null}))};
    const state=b.clipped?'clipped':!b.check?'no-reference':b.check.above?'above':'at-or-below';
    return {...base,state,engine:b.engine,raw:b.raw,rawChannels:b.channels,archiveRank:b.rank,archiveMargin:b.margin,
      approximateLength:b.transferred,reference:b.check,historical:b.validation,temporal:b.temporal,figureStudy:b.figureStudy,
      typesetting:b.typeset||b.joined?{punctuation:b.typeset||0,rejoined:!!b.joined}:undefined,
      matchedStudy:b.matchedStudy,expertStudy:b.expertStudy,withheld:b.unmatched,
      effects:b.effects,passageRank:b.influence,
      sentenceEffects:extra?measured(extra,b,position):(options.sentenceEffects===true||options.sentenceWindow===b.id)?
        omissions(b,d,position,source):undefined,
      phrasing:b.phrasing&&{...b.phrasing,items:b.phrasing.items.map(r=>({...r,...position(r)}))},contexts};
  });
  // Evidence is a separate analytical channel. Do not turn a finding into
  // a classification or infer provenance for an individual sentence.
  const findings=result.checks.findings.map(f=>({...f,anchor:position(f.anchor),evidence:f.evidence.map(link),
    ...(f.contextReview?{contextReview:{...f.contextReview,
      shared:f.contextReview.shared.map(v=>({abstract:position(v.abstract),body:position(v.body)}))}}:{}),
    ...(f.arithmetic?{requiresManualComparison:true,verification:'Numerical relationship only. Confirm the object, conditions, statistic and units in both statements.'}:{})}));
  const affected=result.affected;
  const earlier=options.prior?indexLines(options.prior):()=>undefined;
  const strength=result.claimStrength;
  const revisions=result.revisions&&{...result.revisions,
    sameText:stability(result.sameContext,blocks,{extra:!!extra,position,previous:earlier}),
    strength:strength&&{...strength,
      scope:'Possible change of claim strength. Wording prompts only. Check the match, claim and evidence separately. No source inference.',
      items:strength.items.map(x=>({...x,previous:earlier(x.previous),current:position(x.current),
        alerts:x.alerts.map(a=>({...a,cue:position(a.cue),earlierCue:earlier(a.earlierCue)}))}))},
    literal:result.revisionFocus&&{
      scope:'Only linked revisions. Earlier offsets refer to previous. Current positions refer to draft. UTF-16 half-open ranges. No attribution.',
      items:result.revisionFocus.items.map(r=>({
        event:r.event,earlier:{start:r.previous.start,end:r.previous.end},current:position(r.current),
        ambiguous:r.ambiguous,skip:r.skip,
        edits:r.edits.map(e=>({type:e.type,checks:e.checks,earlier:e.prior&&{start:e.prior.start,end:e.prior.end},
          current:position(e.now)||null}))
      }))},
    affected:affected&&{
      scope:'Current sentences with changes or no match. Includes retained words. Check alignment before interpreting. No source inference.',
      markedWords:affected.changed,reviewWords:affected.review,unmatchedWords:affected.unaligned,totalWords:affected.words,
      sentences:affected.items.map(r=>({anchor:position(r),sentence:r.sentence,paragraph:r.paragraph,section:r.section,
        words:r.words,markedWords:r.marked,paired:r.paired,moved:r.moved}))},
    suggestions:result.revisions.suggestions.map(r=>({
    type:r.type,oldSentence:r.oldId,sentence:r.sentence,anchor:position(r),neighbor:r.neighbor,related:position(r.related),similarity:r.similarity})),
    events:result.revisions.events.map(r=>({
    type:r.type,moved:r.moved,oldSentence:r.oldId,sentence:r.sentence,anchor:position(r),checks:r.checks,
    similarity:r.similarity,method:r.method,changes:r.changes.map(position)}))};
  const reading=result.checks.map.map(section=>({...section,questions:section.questions.map(q=>({...q,
    clues:q.clues?.map(c=>({...c,...position(c)})),historical:readingReference.prompts[q.role]}))}));
  const figureLink=r=>({...r,...position(r),caption:position(r.caption)});
  const figureReadings=(result.figureReadings||[]).map(r=>({...r,mentions:r.mentions.map(figureLink),
    choices:r.choices.map(v=>({...v,...position(v),focus:position(v.focus),references:v.references.map(figureLink)}))}));
  const report={
    schema:'paper-lens-review/2',version,
    inputs:{sha256:fingerprints,characters:source.length,project:describe(project),typesetting:d.layout,
      formatWarnings:(result.warnings||[]).map(w=>({...position(w),rule:w.rule,
        reason:'A bare percent sign after a number starts a TeX comment. Check the visible text or use \\% for a percentage.'})),
      convention:'UTF-8 text with LF line endings. Half-open UTF-16 offsets. Lines and columns start at 1. IDs, sorted series and point indices start at 0.',
      scope:'Current local text or selection. The numerical evidence hash covers the parsed, sorted series. No image interpretation.'},
    settings:{profile:result.standalone?'figure-summary':options.profile||'auto',tex:d.tex,domain:options.domain||'physics',budget:options.budget||'p05',
      abstractMetric:extra?null:options.abstractMetric||'rank',contexts:!!options.neighborhood,flowScores:!!extra?.flow,rawOnly:!!options.rawOnly||!!result.standalone,
      bodyMetric:extra?null:options.bodyMetric||'contrast',paragraphs:!!paragraphs,three:options.three||null,versionCheck:!!versions,targets:!!result.targetStudy,noteComparison:!!notes,subject:subject?.subject||'off',
      detector:extra?{engine:extra.engine,revision:extra.revision,precision:extra.precision,device:extra.device,
        source:imported?'imported-unverified':'local',fingerprint:extra.fingerprint,comparedInputs:extra.comparedInputs} : {engine:'quick'}},
    limits:['A reference rank or coverage is not an authorship probability. The budget applies to a window on its reference distribution.',
      ...(result.standalone?['Standalone figure summaries have no matched cutoff. Raw signals only.']:[]),
      'A missing comparison is unevaluated. An alert cannot establish the author of a word, sentence or passage.',
      'Evidence checks apply only to stated comparisons. Suggested reading roles need review. Visual inspection and citation verification are external to this report.',
      'Check both numerical observations. None of 16 remaining abstract-value warnings could be confirmed in a developer review of 164 pairs. Four of 31 simulated differences previously caught were downgraded.',
      'This file can include project filenames, short quotations, headings, scientific terms, numerical claims and evidence labels. Treat it as sensitive.'],
    research:{summary,sectionReview:compareSections(blocks,options),flow:flowReport(result.flow,extra,position),groups:grouped(blocks,options),windows,adjacent:locality(blocks,options.budget),noteComparison:notes,subjectComparison:subject,
      paragraphs,versions,three:inspectThree(source,result,options,position),targets:targetsView(result.targetStudy,options.budget,position)},
    archive:{words:legacy.total,marked:legacy.marked,coverage:legacy.score,rank:legacy.meanRank,margin:legacy.meanMargin,withheld:legacy.withheld,
      passages:legacy.chunks.map(r=>({...position(r),words:r.n,level:r.level,rank:r.index,margin:r.margin}))},
    document:{
      sections:d.sections.map(s=>({id:s.id,parent:s.parent,title:s.title,kind:s.kind,heading:position(s.heading),
        parentHeading:position(s.parentHeading),
        ...position(s),paragraphs:s.paragraphs,summary:summarize(bySection.get(s.id)||[],s.n)})),
      paragraphs:d.paragraphs.map(p=>({id:p.id,section:p.section,...position(p),kind:p.kind,words:p.n,sentences:p.sentences,windows:byParagraph.get(p.id)||[]})),
      sentences:d.sentences.map(s=>({id:s.id,...position(s),paragraph:s.paragraph,section:s.section,words:s.n,roles:s.roles,
        conditions:s.conditions.map(position),clauses:s.clauses.map(position),references:s.refs,citations:s.citations})),
      figures:d.figures.map(f=>({id:f.id,...position(f),kind:f.kind,key:f.key,number:f.number,labels:f.labels,
        panels:f.labelPanels,captions:f.captions.map(x=>({...position(x),panel:x.panel})),images:f.images.length})),
      equations:d.equations.map(e=>({...position(e),kind:e.kind,labels:e.labels})),
      series:data.map(({points,...meta})=>({...meta,count:points.length}))},
    science:{findings,abstractRoles:roleReport(result.sequences,position),observationStudy,comparisons:inspectionReport(result.inspection,position),reading,readerStudy:{papers:readingReference.papers,study:readingReference.study,
      description:'Single developer session. First and top three refer to questions with an answer. Abstentions refer to questions without one.'},
      panelMentions:panelReport(result.panelMentions,position),
      figureReadings,figureReadingStudy:{...figureReadingStudy,
        scope:'Candidate sentences near figure references. Links may be incorrect. A single developer labeled the test. No image was analyzed.'},
      relatedParagraphs:result.checks.trace},revisions,
    editorial:result.editorial.notes.map(n=>({...position(n),kind:n.kind,title:n.title,reason:n.reason}))
  };
  return report;
}
module.exports={createReport,fingerprint,inputDigests,indexLines};
