'use strict';
// Short plain text for the author. Derive it from the same report as the JSON,
// never from DOM state or a second scan. Never insert markup or whole drafts.
const {engines}=require('./signals');
const {coverageNote}=require('./coverage-note');
const clean=(s,n=140)=>{
  const t=String(s??'').replace(/[\x00-\x1f\x7f-\x9f\u061c\u200e\u200f\u202a-\u202e\u2066-\u2069]/g,' ').replace(/\s+/gu,' ').trim();
  return t.length<=n?t:Array.from(t).slice(0,n-1).join('')+'…';
};
const number=(x,n=3)=>Number.isFinite(x)?String(Number(x.toFixed(n))):'n/a';
const count=(x,one,many=one+'s')=>x+' '+(x===1?one:many);
const label=(id,values)=>Object.hasOwn(values,id)?values[id]:clean(id,50);
const name=k=>label(k,engines);
const flags={conflict:'Conflict to check',insufficient:'Evidence incomplete',review:'Review',supported:'Matched evidence'};
const unavailable={'unsupported-language':'language outside the profile',clipped:'detector input truncated','no-reference':'no comparison applied'};
const exactTag=(w)=>{
  const t=w.reference?.threshold;
  if(!Number.isFinite(t))return 'Raw '+number(w.raw);
  // Do not print rounded ties as unequal values.
  const same=number(w.raw)===number(t);
  return 'Raw '+(same?String(w.raw):number(w.raw))+' / cutoff '+(same?String(t):number(t));
};
function textReview(report){
  if(report?.schema!=='paper-lens-review/2'||!/^[0-9a-f]{64}$/.test(report.inputs?.sha256?.draft))
    throw Error('This review lacks a valid draft identifier.');
  const {inputs,settings:s,research,science,document:doc,revisions}=report;
  const {summary:v,windows}=research;
  const lines=[];
  const add=s=>lines.push(s);
  const section=s=>{add('');add(s);add('─'.repeat(s.length));};
  function take(xs,n,fn){
    xs.slice(0,n).forEach(fn);
    if(xs.length>n)add('  … '+(xs.length-n)+' more in the JSON report.');
  }
  function place(a){
    if(a?.series!=null)return 'Series '+(a.series+1)+(a.point!=null?' · point '+(a.point+1):'');
    const ref=p=>'L'+p.line+' C'+p.column;
    if(a?.sources?.length){
      const p=a.sources[0];
      return clean(inputs.project?.files?.[p.file]?.name||'File '+(p.file+1),90)+' · '+ref(p)+
        (a.sources.length>1?' + '+count(a.sources.length-1,'more range'):'');
    }
    if(!a?.line||!a.column)return 'Location unavailable';
    return (inputs.project?'Combined · ':'')+ref(a);
  }
  const location=w=>'W'+(w.id+1)+' · '+clean(doc.sections[w.section]?.title||w.kind,70)+' · '+place(w);
  const detector=s.detector.engine==='quick'?'Quick scan':name(s.detector.engine);
  const source=s.detector.source==='imported-unverified'?'Imported file · origin unverified':
    s.detector.source==='local'?'Local component · '+clean(s.detector.device,16)+' '+clean(s.detector.precision,16):'On device';
  const pending=science.findings.filter(x=>x.status!=='supported');
  const alerts=windows.filter(x=>x.state==='above');
  const specific=windows.filter(x=>x.state==='above'||x.state==='at-or-below');
  const missing=windows.filter(x=>x.state!=='above'&&x.state!=='at-or-below');
  const title='PAPER LENS '+clean(report.version,20)+'  /  PRIVATE REVIEW';
  add(title);
  add(detector+' · '+source+' · '+clean(s.profile,32)+' · '+(s.tex?'LaTeX':'Plain or Markdown'));
  add('Draft '+inputs.sha256.draft.slice(0,12)+' · '+count(v.total,'prose word')+' · '+count(doc.sections.length,'section'));
  add('');
  if(v.compared)add(v.above+' of '+count(v.compared,'window')+' above cutoff · '+v.alertWords+' of '+v.checked+
    ' compared words ('+number(v.coverage,1)+'%)');
  else add('No windows with an applicable cutoff. No authorship conclusion.');
  add(count(v.assessed,'word')+' scored · '+v.checked+' compared · '+(v.assessed-v.checked)+' without a cutoff · '+v.skipped+' unassessed');
  add(count(pending.length,'scientific item')+' to review · '+count(science.findings.length-pending.length,'local evidence match','local evidence matches'));
  add('Highlights measure coverage. They cannot identify who wrote a passage.');
  if(Number.isFinite(report.archive?.rank))add('Separate archive rank · '+number(report.archive.rank,1)+
    ' across the archive windows, weighted by word count. Its scale differs from coverage.');
  if(inputs.formatWarnings?.length){
    section('Check the source first');
    take(inputs.formatWarnings,6,x=>add('[ ] '+place(x)+' · '+clean(x.reason,220)));
  }
  section('Writing signals');
  if(s.rawOnly)add('Raw scores only. References and alerts are off.');
  else if(v.compared){
    add((s.domain==='physics'?'Physics':'General')+' setting · '+(s.budget==='p01'?'1%':'5%')+
      ' reference target per window. A longer paper gives more opportunities for false alarms.');
    if(s.domain==='physics')add('Windows with a role-specific physics comparison · '+v.guarded+' of '+v.compared+'.');
    if(v.transferred)add(v.transferred+' words use nearby reference lengths.');
  }
  if(!alerts.length&&specific.length)add('No window exceeded its cutoff. Brief edits and mixed writing can be missed.');
  if(!windows.length)add('No full scoring window. Check section length, language and source markup.');
  function windowLine(w){
    const measured=w.state==='above'||w.state==='at-or-below';
    add((w.state==='above'?'[ ] ':'    ')+location(w)+' · '+w.words+' words');
    const state=measured?(w.state==='above'?'above':'at or below'):
      (w.state==='no-reference'&&w.withheld==='proof'?'proof outside the prose comparison':label(w.state,unavailable));
    const line=w.engine?name(w.engine)+' · '+exactTag(w)+' · '+state:state;
    add('    '+line+(w.approximateLength&&measured?' · approximate length':''));
    if(w.state==='above'){
      const h=w.historical;
      if(h?.n)add('    Historical originals flagged in this group · '+h.alerts+'/'+h.n+' ('+number(100*h.alerts/h.n,1)+'%). Check the comparison scope.');
      else add('    No measured false alarm rate for this comparison. Check its scope.');
    }
    if(w.sentenceEffects)add('    Omission check · '+w.sentenceEffects.evaluated+' of '+w.sentenceEffects.rows.length+
      ' sentences. Length and context also change. See the JSON for raw differences.');
  }
  if(alerts.length){
    add('Read the marked windows in context. Keep necessary terms, evidence and qualifications.');
    take(alerts,12,windowLine);
  }else if(specific.length){
    take(specific,3,windowLine);
  }
  if(missing.length){
    add('Outside the comparison · '+count(missing.length,'window'));
    take(missing,5,windowLine);
  }
  if(research.sectionReview?.length){
    section('BODY AND INTRODUCTION REFERENCES');
    for(const r of research.sectionReview){
      add('Section '+(r.section+1)+' · '+r.active+' selected · body '+r.body+'/'+r.words+
        ' · introduction '+r.intro+'/'+r.words+' · decisions changed '+r.changes.length+'.');
      if(r.coverage)add('  Introduction coverage minus cutoff '+number(r.coverage.gapPP,4)+' percentage points.');
      if(r.mean)add('  Experimental mean percentile '+number(r.mean.score,4)+' / '+number(r.mean.threshold,4)+
        (r.mean.above?' · above':' · at or below')+' · historical comparison only.');
    }
  }
  const flow=research.flow;
  if(flow?.paragraphs?.length){
    section('PARAGRAPHS AND TRANSITIONS');
    add(flow.scope);
    take(flow.paragraphs,20,p=>add('  P'+(p.paragraph+1)+' · '+place(p)+' · '+(p.cues.map(c=>c.label).join(', ')||'No cues')));
    take(flow.links,20,l=>add('  P'+(l.from+1)+' to P'+(l.to+1)+' · '+l.question));
    take(flow.rows.filter(r=>r.local),20,r=>add('  '+r.kind+' · '+place(r)+' · '+name(r.local.engine)+' · '+(r.local.clipped?'clipped':number(r.local.raw))));
  }
  const groups=(research.groups||[]).filter(g=>!['no-windows','too-short'].includes(g.state));
  if(groups.length){
    section('Coverage across windows');
    add('Experimental comparison with older papers. Groups can overlap. Do not add their counts.');
    for(const group of groups){
      const note=coverageNote(group,s.budget);
      add('  '+note.title+' · '+note.fraction+' · '+note.counts);
      add('    '+note.line);
      if(note.history)add('    '+note.history);
      if(note.caution)add('    '+note.caution);
    }
    add('Drafts, incomplete sections and other fields may differ from these reference papers.');
  }
  const map=doc.sections.filter(x=>x.summary?.total);
  if(map.length>1){
    add('');add('By section · scored words, compared words and windows above cutoff');
    take(map,15,q=>{
      const n=q.summary;
      add('  '+clean(q.title||q.kind,60)+' · '+place(q.heading||q)+' · '+n.assessed+'/'+n.total+
        ' scored · '+n.checked+' compared · '+(n.compared?n.above+'/'+n.compared+' above':'no cutoff'));
    });
  }
  for(const [channel,heading] of [['evidence','Claims and evidence'],['argument','Argument and clarity']]){
    section(heading);
    const items=pending.filter(f=>f.channel===channel);
    if(!items.length)add('No open items found by these checks. Verify the underlying claim and its scope.');
    take(items,12,f=>{
      add('[ ] '+place(f.anchor)+' · '+label(f.status,flags)+' · '+clean(f.title));
      add('    '+clean(f.why,440));
      take(f.evidence||[],4,x=>add('    '+place(x)+' · '+clean(x.label,135)));
      add('    '+clean(f.action,300));
    });
  }
  if(science.reading?.length){
    section('Reading map');
    add('First candidate sentences only. A missing link does not prove the idea is absent.');
    take(science.reading,6,r=>{
      add('  '+clean(doc.sections[r.section]?.title||r.kind,75));
      for(const q of r.questions.slice(0,10)){
        const hit=doc.sentences[q.ids?.[0]];
        add('    '+clean(q.role,60)+' · '+(hit?'S'+(hit.id+1)+' · '+place(hit):'check manually'));
      }
    });
  }
  if(revisions){
    section('Changes from the earlier draft');
    const c=revisions.counts;
    add(c.revised+' revised · '+c.added+' added · '+c.removed+' removed · '+c.moved+' moved');
    const items=(revisions.strength?.items||[]).flatMap(x=>x.alerts.map(a=>({x,a})));
    if(items.length)take(items,8,({x,a})=>{
      add('[ ] '+place(a.cue||x.current)+' · '+clean(a.title)+' · earlier '+place(a.earlierCue||x.previous));
      add('    '+clean(a.check,340));
    });
    add('Check both passages before interpreting a change. Editing history does not identify the editor.');
  }
  section('Scope and trace');
  add('Positions count from 1 in the reviewed text or selection, in UTF-16 columns. Project entries use the source file where available.');
  add('This short report omits secondary analyses and may limit lists. Save JSON for all measured windows, references and evidence locations.');
  add('Scientific prompts are separate from the detector. Images and cited articles require independent review.');
  for(const [key,desc] of [['draft','Draft'],['previous','Earlier draft'],['evidence','Parsed data']]){
    const hash=inputs.sha256[key];
    if(hash)add(desc+' SHA-256 · '+clean(hash,64));
  }
  if(s.detector.revision)add('Detector revision · '+clean(s.detector.revision,64));
  return lines.join('\n')+'\n';
}
module.exports={textReview};
