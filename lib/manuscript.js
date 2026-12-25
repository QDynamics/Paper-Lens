'use strict';

const {languageView,scored,joinDecorations}=require('./typesetting');
const {buildFlow}=require('./flow');
const {parseJournal:parseSource}=require('./journal');
const {sectionScope}=require('./section-scope');
const {science}=require('./science');
const {reviseObservations}=require('./observation');
const observationStudy=require('./observation-policy');
const {local}=require('./detect');
const {review}=require('./review');
const {summarize}=require('./signals');
const {compareDrafts}=require('./revision');
const {focusRevisions}=require('./revision-focus');
const {revisionScope}=require('./revision-scope');
const {reviewStrength}=require('./claim-match');
const {abstractRoles}=require('./abstract-roles');
const {prepareTargets}=require('./quarters');
const {noteInputs}=require('./note-comparison');
const {comparisons}=require('./inspection');
const {readings}=require('./figure-reading');
const {panelIndex,attachCaptions}=require('./panel-index');
const {prepareParagraphs}=require('./paragraph-scan');
const {prepareVersions}=require('./version-comparison');
const {prepareStability}=require('./stability');
const figureReadingStudy=require('./references/figure-reading.json');

// In TeX a bare % starts a comment. Alert only on a preceding visible
// number. Never undo the comment, include its text in a report, or score it.
function formatWarnings(source,doc){
  const out=[];
  if(doc.tex)for(const m of source.matchAll(/\d[ \t]*%/g)){
    const start=m.index+m[0].length-1;
    if(doc.visible[m.index]!==m[0][0]||doc.visible[start]!==' ')continue;
    out.push({rule:'tex-number-comment',start,end:start+1});
  }
  return out;
}
function createCache(){
  return {passages:new Map(),units:new Map(),targetScores:new Map()};
}
// Offsets are relative to this exact source revision. Re-index every edit,
// caching only features that are pure functions of the relevant text.
function analyze(text,format='auto',options={},cache=createCache()){
  const t=performance.now();
  const standalone=options.profile==='figure-summary';
  if(standalone)options={...options,profile:'figure',rawOnly:true,targets:false};
  const doc=sectionScope(parseSource(text,format,options.profile||'auto'));
  const warnings=formatWarnings(text,doc);
  const rawChecks=science(doc,options.data||[]);
  const sequences=abstractRoles(doc);
  const checks=observationStudy.enabled?reviseObservations(doc,rawChecks):rawChecks;
  const inspection=comparisons(doc,checks.findings,text);
  const figureReadings=figureReadingStudy.enabled?readings(doc):[];
  const panelMentions=panelIndex(doc);
  attachCaptions(doc,checks.findings,panelMentions);
  const lang=languageView(doc,text);
  const blocks=scored(lang,text,cache,options);
  for(const b of blocks)if(!options.rawOnly&&doc.sections[b.section].proof){
    b.unmatched='proof';b.check=null;
  }
  const summary=summarize(blocks,doc.tokens.length);
  const targetStudy=options.targets?prepareTargets(blocks,cache.targetScores):null;
  const legacy=local(text,format,cache.passages);
  // Historical archive chunks can cross section boundaries. Withhold that
  // whole highlighter when the input includes explicitly unsupported text.
  if(options.rawOnly||blocks.some(b=>b.unmatched)){
    legacy.withheld=options.rawOnly?'raw-only':'proof';
    legacy.flagged=[];legacy.marked=null;legacy.score=null;
    for(const c of legacy.chunks)c.level=null;
  }
  const editorial=review(text,format);
  const earlier=options.prior?.trim()?parseSource(options.prior,format):null;
  const versionPair=prepareVersions(earlier,doc,blocks,format,options);
  const revisions=earlier?compareDrafts(earlier,doc,format):null;
  const revisionFocus=focusRevisions(earlier,doc,revisions);
  const affected=revisionScope(doc,revisions);
  const claimStrength=reviewStrength(earlier,doc,revisions);
  // A forced profile normally causes the previous text to be parsed again.
  // Keep the same inline citation boundaries on both sides in that case.
  let previous=earlier,contextOptions=options;
  if(earlier?.layout?.journalStops&&options.profile&&options.profile!=='auto'){
    previous=parseSource(options.prior,format,options.profile);
    contextOptions={...options,profile:'auto'};
  }
  const sameContext=prepareStability(doc,text,blocks,format,contextOptions,cache,previous);
  const noteSources=options.rawOnly?[]:noteInputs(lang.doc,blocks);
  const paragraphSources=options.rawOnly?[]:prepareParagraphs(lang.doc);
  if(lang.moves.length||doc.layout?.decorations){
    const harmonize=item=>{
      if(!item.text||!doc.layout?.decorations)return;
      const joined=joinDecorations(lang.doc.masked.slice(item.start,item.end),text,item.start);
      if(joined)item.text=joined;
    };
    for(const item of noteSources)harmonize(item);
    const byFirst=new Map(blocks.map(b=>[b.start,b]));
    for(const item of paragraphSources){
      harmonize(item);
      if(!item.parts)continue;
      // Parts have no view field. Reuse the original primary boundary
      // when the two segmentations agree.
      for(const part of item.parts){
        const match=byFirst.get(part.start);
        const primary=match?.n===part.words?match:null;
        if(primary?.typeset||primary?.joined){part.end=primary.end;part.text=primary.text;}
        else harmonize(part);
      }
    }
    doc.layout={...doc.layout,punctuation:lang.moves.length,
      compared:blocks.filter(b=>b.typeset||b.joined).map(b=>b.id)};
  }
  const flow=buildFlow(lang.doc,text,blocks);
  const elapsed=performance.now()-t;
  return {doc,flow,warnings,checks,sequences,inspection,figureReadings,panelMentions,blocks,summary,legacy,editorial,revisions,revisionFocus,claimStrength,versionPair,sameContext,affected,targetStudy,noteSources,paragraphSources,standalone,elapsed};
}
// Do not send token arrays or repeated intermediate strings to the UI.
function compactReview(r){
  const doc={...r.doc,words:r.doc.tokens.length};
  for(const k of ['tokens','visible','masked'])delete doc[k];
  const excerpts=new Map();
  for(const c of r.panelMentions||[])
    excerpts.set(c.sentence,r.doc.sentences[c.sentence].text.replace(/\s+/g,' ').trim().slice(0,260));
  for(const group of r.figureReadings||[])for(const c of group.choices)
    excerpts.set(c.sentence,r.doc.sentences[c.sentence].text.replace(/\s+/g,' ').trim().slice(0,260));
  doc.sentences=doc.sentences.map(({keys,plain,text,...s})=>s);
  const editorial={...r.editorial,m:{...r.editorial.m}};
  delete editorial.m.original;
  delete editorial.m.clean;
  return {...r,doc,editorial,figureExcerpts:Object.fromEntries(excerpts)};
}
function makeRunner(){
  let cache=createCache();
  return message=>{
    const {id,text,format,options}=message;
    if(message.reset)cache=createCache();
    const result=compactReview(analyze(text,format,options,cache));
    return {id,result};
  };
}
module.exports={analyze,createCache,makeRunner,compactReview};
