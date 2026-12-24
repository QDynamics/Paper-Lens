'use strict';

// Explicitly requested local work on the current file. Keep editor offsets in
// the original UTF-16 string. Normalization belongs to the webview transport.
const {Worker,workerData,parentPort,isMainThread}=require('node:worker_threads');
const roles=new Set(['abstract','introduction','results','discussion']);
function locate(text,format,from,to=from){
  if(typeof text!=='string'||!Number.isSafeInteger(from)||!Number.isSafeInteger(to)||
     from<0||to<from||to>text.length)return null;
  const {parseJournal}=require('./journal');
  const {sectionScope}=require('./section-scope');
  const doc=sectionScope(parseJournal(text,format));
  // A subsection is its own analysis unit, even when it inherits a role.
  const s=doc.sections.find(v=>v.heading.start<=from&&v.heading.end>v.heading.start&&
    to<=v.end&&(from<v.end||from===text.length));
  if(!s||s.proof||!roles.has(s.kind)||!s.n)return null;
  const head=doc.visible.slice(s.heading.start,s.heading.end).trim();
  if(head==='\\begin{abstract}'&&!doc.visible.startsWith('\\end{abstract}',s.end))return null;
  const view=doc.visible.slice(s.start,s.end);
  const offset=view.search(/\S/);
  if(offset<0)return null;
  // Drop trailing masked regions such as \end{document}, the bibliography,
  // trailing comments and fenced code. Leave them in the source file.
  const start=s.start+offset,end=s.start+view.trimEnd().length;
  if((from>end||to>end)&&text.slice(end,Math.max(from,to)).trim())return null;
  if(from>=s.start&&from<start&&text.slice(from,start).trim())return null;
  const body=text.slice(start,end);
  if(/\\(?:begin\s*\{(?:proof\*?|thebibliography)\}|(?:appendix|printbibliography|bibliography|bibliographystyle|input|include)\b)/.test(doc.visible.slice(start,end)))return null;
  if(!s.paragraphs.some(i=>doc.paragraphs[i].kind===s.kind))return null;
  // Removing a heading can change TeX auto-detection or expose a heading
  // inside an inline argument. Check coordinates and paragraph membership.
  const lang=doc.tex?'latex':format;
  const part=sectionScope(parseJournal(body,lang,s.kind));
  if(part.headings.length||part.sections.length!==1||part.sections[0].kind!==s.kind||
     part.tokens.length!==s.n||part.paragraphs.length!==s.paragraphs.length)return null;
  for(const [i,id] of s.paragraphs.entries()){
    const a=doc.paragraphs[id],b=part.paragraphs[i];
    if(a.kind!==b.kind||a.sentences.length!==b.sentences.length)return null;
    for(const [j,num] of a.sentences.entries()){
      const p=doc.sentences[num],q=part.sentences[b.sentences[j]];
      if(p.start!==start+q.start||p.end!==start+q.end||p.n!==q.n)return null;
      for(let k=0;k<p.n;k++){
        const x=doc.tokens[p.first+k],y=part.tokens[q.first+k];
        if(x.start!==start+y.start||x.end!==start+y.end)return null;
      }
    }
  }
  return {start,end,profile:s.kind,format:lang};
}
function findSection(text,format,from,to){
  return new Promise((resolve,reject)=>{
    const worker=new Worker(__filename,{execArgv:[],workerData:{text,format,from,to}});
    const timer=setTimeout(()=>{
      reject(Error('Section lookup timed out.'));
      worker.terminate().catch(()=>{});
    },15000);
    worker.once('message',v=>{clearTimeout(timer);resolve(v);});
    worker.once('error',()=>{clearTimeout(timer);reject(Error('Could not parse the section.'));});
    worker.once('exit',()=>{clearTimeout(timer);reject(Error('Section lookup ended.'));});
  });
}
if(!isMainThread&&require.main===module){
  const {text,format,from,to}=workerData;
  parentPort.postMessage(locate(text,format,from,to));
}
module.exports={locate,findSection};
