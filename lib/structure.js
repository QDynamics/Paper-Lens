'use strict';

const {protect}=require('./prose');

const wordPattern=/[\p{L}\p{N}]+(?:['’][\p{L}\p{N}]+)*/gu;
const blank=s=>s.replace(/[^\r\n]/g,' ');
const compact=s=>s.replace(/\s+/g,' ').trim();
const span=(start,end)=>({start,end});
const scope=(s,a,b)=>span(a+(s.slice(a,b).match(/^\s*/)[0].length),b-s.slice(a,b).match(/\s*$/)[0].length);
const noText=/^(?:references|bibliography|literature cited|works cited)$/i;
const header=/^(?:abstract|summary|introduction|background|related work|theory|results?(?: and discussion)?|methods?(?: and materials)?|materials and methods|discussion|conclusions?|acknowledg(?:e)?ments?|references|bibliography|appendix(?: [A-Z\d])?|supplement(?:ary (?:material|information))?)$/i;

function scrub(text,ranges){
  const chunks=[];
  let at=0;
  for(const {start,end} of ranges.slice().sort((a,b)=>a.start-b.start)){
    if(end<=at)continue;
    if(start>at)chunks.push(text.slice(at,start));
    chunks.push(blank(text.slice(Math.max(at,start),end)));
    at=end;
  }
  return chunks.join('')+text.slice(at);
}
function sectionType(title){
  const t=title.replace(/^\s*(?:[A-Z\d.]+[.\s]+)?/,'').trim().toLowerCase();
  if(noText.test(t))return 'references';
  if(/^abstract\b/.test(t))return 'abstract';
  if(/\b(introduction|motivation|background|related work)\b/.test(t))return 'introduction';
  if(/\b(discussion|interpretation|conclusions?|outlook|limitations)\b/.test(t))return 'discussion';
  if(/\b(results?|measurements?|observations?|experiments?|evaluation)\b/.test(t))return 'results';
  if(/\b(methods?|setup|protocol|model|theory|materials)\b/.test(t))return 'methods';
  return 'body';
}

// Read one balanced argument without interpreting TeX, including nested braces.
function argument(source,at,optional=false){
  while(at<source.length&&/\s/.test(source[at]))at++;
  const open=optional?'[':'{', close=optional?']':'}';
  if(source[at]!==open)return null;
  let depth=1;
  for(let i=at+1;i<source.length&&i-at<200000;i++){
    if(source[i]==='\\'){i++;continue;}
    if(source[i]===open)depth++;
    if(source[i]===close&&!--depth)return {start:at+1,end:i,value:source.slice(at+1,i),next:i+1};
  }
  return null;
}

function lexical(source,format){
  const tex=format==='latex'||(format==='auto'&&/\\(?:begin|end|(?:sub)*section|cite\w*|ref|documentclass|label|text\w+|newcommand|emph|abstract|includegraphics|caption|SI|qty)\b|\\[%([]/.test(source));
  // First retain structural commands while hiding only non-document regions.
  let visible=source.replace(/<!--[\s\S]*?(?:-->|$)|^[ \t]{0,3}(?:~~~+|```+)[^\n]*\n[\s\S]*?(?:^[ \t]{0,3}(?:~~~+|```+)[^\n]*|(?![\s\S]))/gm,blank);
  // In TeX and many preprint archives, grave accents open an ordinary
  // quotation closed by apostrophes. Pairing two openers as Markdown
  // delimiters can erase whole paragraphs between quoted terms.
  const quote=/^(?:``[^`\r\n]{1,200}?''|`[\p{L}\p{N}][^'`\r\n]{0,110}?')(?![\w`])/u;
  const inline=[];
  let opener=null;
  for(const m of visible.matchAll(/`+/g)){
    if(opener&&/[\r\n]/.test(visible.slice(opener.index,m.index)))opener=null;
    if(opener&&opener[0]===m[0]){
      inline.push(span(opener.index,m.index+m[0].length));opener=null;
    }else if(!opener&&!quote.test(visible.slice(m.index,m.index+205)))opener=m;
  }
  visible=scrub(visible,inline);
  if(tex){
    visible=visible.replace(/\\verb\*?([^\s\w])([^\r\n]*?)\1|\\begin\{(verbatim\*?|lstlisting|minted|comment)\}[\s\S]*?\\end\{\3\}|(?<!\\)%[^\r\n]*/g,blank)
      .replace(/^[ \t]*\\(?:newcommand|renewcommand|providecommand|def|bibliographystyle|bibliography|usepackage|documentclass)\b[^\n]*/gm,blank);
    const b=/\\begin\{document\}/.exec(visible);
    if(b)visible=blank(visible.slice(0,b.index+b[0].length))+visible.slice(b.index+b[0].length);
    const end=/\\(?:end\{document\}|begin\{thebibliography\})/.exec(visible);
    if(end)visible=visible.slice(0,end.index)+blank(visible.slice(end.index));
  }
  const commands=[];
  const re=/\\((?:sub)*section|chapter|(?:sub)?caption(?:of)?|abstract|label|(?:[cC]|[Vv]|auto|page|[eE]q)?ref|[a-zA-Z]*cite[a-zA-Z]*|includegraphics)\b\*?/g;
  if(tex)for(const m of visible.matchAll(re)){
    let at=m.index+m[0].length;
    for(let i=0;i<3;i++){
      const opt=argument(visible,at,true);
      if(!opt)break;
      at=opt.next;
    }
    let arg=argument(visible,at);
    if(!arg)continue;
    const command=m[1].toLowerCase();
    let kind;
    if(command==='captionof'){
      kind=arg.value;
      arg=argument(visible,arg.next);
      if(!arg)continue;
    }
    commands.push({command,kind,start:m.index,end:arg.next,content:span(arg.start,arg.end),value:arg.value.trim()});
  }
  return {visible,tex,commands};
}

function containers(visible,commands){
  const floats=[],eqs=[],counts={figure:0,table:0};
  const pattern=/\\begin\{(figure\*?|table\*?|wrapfigure|longtable|equation\*?|align(?:at)?\*?|gather\*?|multline\*?|displaymath|math|eqnarray\*?)\}[\s\S]*?\\end\{\1\}/g;
  for(const m of visible.matchAll(pattern)){
    const block=span(m.index,m.index+m[0].length);
    const contained=commands.filter(c=>c.start>=block.start&&c.end<=block.end);
    const labs=contained.filter(c=>c.command==='label');
    const labels=labs.map(c=>c.value);
    if(!/figure|table/.test(m[1])){
      eqs.push({...block,kind:m[1],labels});
      continue;
    }
    const kind=m[1].includes('figure')?'figure':'table';
    const sub=[];
    for(const mm of m[0].matchAll(/\\begin\{(subfigure|subtable)\}[\s\S]*?\\end\{\1\}/g))
      sub.push({start:m.index+mm.index,end:m.index+mm.index+mm[0].length,panel:String.fromCharCode(97+sub.length)});
    const panelOf=c=>sub.find(p=>c.start>=p.start&&c.end<=p.end)?.panel||'';
    const main=labs.filter(c=>!panelOf(c));
    const captions=contained.filter(c=>c.command.includes('caption')).map(c=>({...c.content,panel:panelOf(c)}));
    const images=contained.filter(c=>c.command==='includegraphics').map(c=>({...c.content,file:c.value,panel:panelOf(c)}));
    const number=String(++counts[kind]);
    floats.push({...block,kind,number,labels,key:main[0]?.value||kind+':'+number,
      labelPanels:labs.map(c=>({key:c.value,panel:panelOf(c),...c.content})),captions,images});
  }
  for(const c of commands.filter(c=>c.command==='captionof'&&['figure','table'].includes(c.kind))){
    if(floats.some(f=>c.start>=f.start&&c.end<=f.end))continue;
    const number=String(++counts[c.kind]);
    const m=/^\s*\\label\{([^}]+)\}/.exec(visible.slice(c.end));
    const labels=m?[m[1]]:[];
    floats.push({start:c.start,end:c.end+(m?.[0].length||0),kind:c.kind,number,labels,labelPanels:[],key:labels[0]||c.kind+':'+number,captions:[{...c.content,panel:''}],images:[]});
  }
  for(const m of visible.matchAll(/^[ \t]*(?:\*{1,2})?(Fig(?:ure)?\.?|Table)\s+([S\d]+)(?:\s*\(([a-z])\))?\s*(?:[:|\u2014\u2013]|\.(?![\w]))[ \t]*(?:\*{1,2})?[ \t]*([^\r\n]+)/gim)){
    if(floats.some(f=>m.index>=f.start&&m.index<f.end))continue;
    const kind=/^t/i.test(m[1])?'table':'figure', number=m[2],end=m.index+m[0].length;
    floats.push({start:m.index,end,kind,number,labels:[],key:kind+':'+number,labelPanels:[],captions:[{start:end-m[4].length,end,panel:m[3]?.toLowerCase()||''}],images:[]});
  }
  floats.sort((a,b)=>a.start-b.start);
  floats.forEach((f,id)=>{f.id=id;});
  return {floats,eqs};
}

function getHeaders(visible,commands,floats){
  const headings=[];
  for(const c of commands){
    if(!/(?:section|chapter|abstract)$/.test(c.command))continue;
    if(c.command==='abstract'){
      headings.push({start:c.start,end:c.content.start,title:'Abstract',kind:'abstract'});
      headings.push({start:c.content.end,end:c.end,title:'Main text',kind:'body'});
    }else{
      const title=compact(c.value.replace(/\\\w+\*?|[{}]/g,''));
      headings.push({start:c.start,end:c.end,title,kind:sectionType(title),sub:c.command.startsWith('sub')});
    }
  }
  for(const m of visible.matchAll(/\\(begin|end)\{abstract\}/g)){
    const b=m[1]==='begin';
    headings.push({start:m.index,end:m.index+m[0].length,title:b?'Abstract':'Main text',kind:b?'abstract':'body'});
  }
  for(const m of visible.matchAll(/^[ \t]*(?:(#{1,6})[ \t]+)?([^\r\n]{1,120})[ \t]*$/gm)){
    const title=m[2].trim().replace(/^(?:(?:\d+(?:\.\d+)*|[IVXLCDM]+)[.)]?\s+)?(?:\*{1,2})?(.+?)[:.\s*#]*$/,'$1');
    if(!m[1]&&!header.test(title))continue;
    if(floats.some(f=>m.index>=f.start&&m.index<f.end))continue;
    headings.push({start:m.index,end:m.index+m[0].length,title,kind:sectionType(title),sub:m[1]?.length>2});
  }
  for(const m of visible.matchAll(/^[ \t]*(?:\*{1,2})?(Abstract|Introduction|Results|Discussion)(?:\*{1,2})?[ \t]*[:\u2014\u2013][ \t]*(?=\S)/gim)){
    headings.push({start:m.index,end:m.index+m[0].length,title:m[1],kind:sectionType(m[1])});
  }
  headings.sort((a,b)=>a.start-b.start||b.end-a.end);
  return headings.filter((x,i)=>!i||x.start>=headings[i-1].end);
}
function indexReferences(visible,commands){
  const refs=[],citations=[];
  for(const c of commands){
    const cite=c.command.includes('cite');
    if(!cite&&!c.command.endsWith('ref'))continue;
    const panel=/^[ ~]*\(?([a-z])\)?(?!\w)/i.exec(visible.slice(c.end,c.end+10))?.[1]?.toLowerCase()||'';
    for(const label of c.value.split(/,\s*/)){
      const key=label.trim();
      const kind=/^(?:fig|figure)[:_-]/i.test(key)?'figure':/^(?:tab|table)[:_-]/i.test(key)?'table':/^(?:eq|equation)[:_-]/i.test(key)?'equation':'reference';
      (cite?citations:refs).push({start:c.start,end:c.end,kind:cite?'citation':kind,key,panel});
    }
  }
  for(const m of visible.matchAll(/\b(fig(?:ure)?s?\.?|tables?|eq(?:uation)?s?\.?)\s*~?\s*[\[(]?([sS]?\d+)(?:(?:[ \t]*\(?|\.)([a-z])\)?)?(?![\w]|\.\d)/gi)){
    const kind=/^f/i.test(m[1])?'figure':/^t/i.test(m[1])?'table':'equation';
    refs.push({start:m.index,end:m.index+m[0].length,kind,key:kind+':'+m[2],panel:m[3]?.toLowerCase()||'',number:m[2]});
  }
  for(const m of visible.matchAll(/\[(?:[\d,;\u2013 \t-]{1,100}|@[-\w:.]+(?:[;,]\s*@[-\w:.]+)*)\]/g)){
    citations.push({start:m.index,end:m.index+m[0].length,kind:'citation',key:m[0].slice(1,-1)});
  }
  refs.sort((a,b)=>a.start-b.start);
  citations.sort((a,b)=>a.start-b.start);
  return {refs,citations};
}

function divide(text,lo,hi,pattern,guard){
  const parts=[];
  let start=lo;
  const emit=end=>{
    if(end<=start)return;
    const p=scope(text,start,end);
    if(p.end>p.start)parts.push(p);
    start=end;
  };
  const part=text.slice(lo,hi);
  for(const m of part.matchAll(pattern)){
    if(guard&&!guard(m,part))continue;
    emit(lo+m.index+m[0].length);
  }
  emit(hi);
  return parts;
}
function boundary(m,part){
  if(m[0]!=='.')return true;
  const before=part.slice(Math.max(0,m.index-15),m.index);
  const after=part.slice(m.index+1,m.index+40);
  if(/(?:\b(?:et al|e\.\s*g|i\.\s*e|cf|vs|approx|figs?|eqs?|refs?|secs?|dr|prof|mr|mrs|no|vol|rev|phys))$/i.test(before))return false;
  if(/\bi$/i.test(before)&&/^\s+e\./i.test(after)||/\be$/i.test(before)&&/^\s+g\./i.test(after))return false;
  if(/\b(?:figure|equation|section|table)s?$/i.test(before)&&/^\s+(?:[Ss]?\d|\(?[a-h]\)|\\(?:ref|eqref))/.test(after))return false;
  if(/\b[A-Z]$/.test(before)&&/^\s+[a-z]{3,}\b/.test(after)&&!/\b(?:sample|series|case|group|trace|curve|device|arm|channel|condition|protocol|method|model|sensor|panel|detector|source)\s+[A-Z]$/i.test(before))return false;
  if(/\b[A-Z]$/.test(before)&&!/\b(?:sample|series|case|group|trace|curve|device|arm|channel|condition|protocol|method|model|sensor|panel|detector|source)\s+[A-Z]$/i.test(before)
    && /^\s+(?:[A-Z]\.|[A-Z][a-z]+\s+[A-Z]\.)/.test(part.slice(m.index+1,m.index+36)))return false;
  return true;
}
function overlaps(items,start,end){
  let lo=0,hi=items.length;
  while(lo<hi){const j=(lo+hi)>>1;if(items[j].start<start)lo=j+1;else hi=j;}
  const out=[];
  while(lo<items.length&&items[lo].start<end)out.push(items[lo++]);
  return out;
}

function structure(source,format='auto',profile='auto'){
  const {visible,tex,commands}=lexical(source,format);
  const {floats,eqs}=containers(visible,commands);
  const {refs,citations}=indexReferences(visible,commands);
  const headings=getHeaders(visible,commands,floats);
  const prepared=protect(visible,tex?'latex':format,false,true);
  const hides=headings.map(h=>span(h.start,h.end));
  const captions=[];
  for(const f of floats){
    let cursor=f.start;
    for(const cap of f.captions){
      if(cap.start<cursor)continue;
      hides.push(span(cursor,cap.start));
      captions.push({...cap,float:f.id});
      cursor=cap.end;
    }
    hides.push(span(cursor,f.end));
  }
  for(const h of headings)if(h.kind==='references')hides.push(span(h.end,source.length));
  // Only the language view is masked. Reference and quantity checks use
  // original offsets and the structural view above.
  const masked=scrub(prepared.text,hides);
  for(const [start,end] of prepared.spans){
    const s=visible.slice(start,end);
    if(/^(?:\$|\\\(|\\\[)/.test(s))eqs.push({start,end,kind:'inline',labels:[]});
  }
  eqs.sort((a,b)=>a.start-b.start);
  // Keep inline math inside the source range while ignoring punctuation and
  // blank lines internal to formulas for the purpose of finding boundaries.
  const surface=scrub(visible,[...headings,...eqs.filter(e=>e.kind!=='inline'),...commands.filter(c=>/^(?:label|includegraphics)$/.test(c.command))]);
  let prev=0,buf='';
  for(const e of eqs){
    if(e.kind!=='inline'||e.start<prev)continue;
    buf+=surface.slice(prev,e.start)+surface.slice(e.start,e.end).replace(/[!?.;,\r\n]/g,' ');
    prev=e.end;
  }
  const sentenceView=buf+surface.slice(prev);
  const sections=[],paragraphs=[],sentences=[],tokens=[];
  let parent=null;
  const all=[{start:0,end:0,title:profile==='auto'?'Main text':profile.charAt(0).toUpperCase()+profile.slice(1),
    kind:profile==='auto'?'body':profile},...headings];
  for(let i=0;i<all.length;i++){
    const h=all[i],a=h.end,b=all[i+1]?.start??source.length;
    if(h.kind==='references')break;
    const sec={id:sections.length,start:a,end:b,title:h.title,kind:h.kind,heading:span(h.start,h.end),paragraphs:[],n:0};
    if(h.sub&&parent&&sections.includes(parent)){
      sec.parent=parent.id;
      if(h.kind==='body')sec.kind=parent.kind;
    }
    if(!h.sub)parent=sec;
    if(a>=b||!/\p{L}|\p{N}/u.test(masked.slice(a,b)))continue;
    sections.push(sec);
    function addParagraph(p,cap=null){
      if(p.end<=p.start)return;
      const paragraph={...p,id:paragraphs.length,section:sec.id,sentences:[],n:0,
        kind:cap?'caption':sec.kind,float:cap?.float??null,panel:cap?.panel||''};
      const cuts=divide(sentenceView,p.start,p.end,/[.!?]+["”’')\]]*(?=\s|$)/g,boundary);
      for(const range of cuts){
        const startIndex=tokens.length;
        for(const w of masked.slice(range.start,range.end).matchAll(wordPattern)){
          const start=range.start+w.index;
          tokens.push({start,end:start+w[0].length,sentence:sentences.length});
        }
        if(tokens.length===startIndex)continue;
        const id=sentences.length, text=visible.slice(range.start,range.end);
        const clauses=divide(sentenceView,range.start,range.end,/[,;:]\s+(?=(?:but|so|while|whereas|and|because|although|if|when|since|which|with)\b)|;\s+/gi);
        const conditions=Array.from(text.matchAll(/\b(?:only (?:if|when|for|under|at)|provided (?:that|with)|in the (?:limit|absence|presence) of|assuming|unless|under|if|when|without|within|at fixed|for fixed|at most|at least)\b[^.,;\r\n]{0,110}/gi),m=>span(range.start+m.index,range.start+m.index+m[0].length));
        const s={...range,id,paragraph:paragraph.id,section:sec.id,kind:paragraph.kind,
          text,plain:compact(masked.slice(range.start,range.end)),first:startIndex,n:tokens.length-startIndex,clauses,conditions,
          refs:overlaps(refs,range.start,range.end),citations:overlaps(citations,range.start,range.end)};
        sentences.push(s);
        paragraph.sentences.push(id);
        paragraph.n+=s.n;
      }
      if(!paragraph.n)return;
      paragraph.start=sentences[paragraph.sentences[0]].start;
      paragraph.end=sentences[paragraph.sentences.at(-1)].end;
      sec.paragraphs.push(paragraph.id);
      sec.n+=paragraph.n;
      paragraphs.push(paragraph);
    }
    function main(lo,hi){
      if(hi<=lo)return;
      for(const p of divide(sentenceView,lo,hi,/\r?\n[ \t]*\r?\n(?:[ \t]*\r?\n)*/g))addParagraph(p);
    }
    let cursor=a;
    for(const f of floats){
      if(f.end<=a||f.start>=b)continue;
      main(cursor,Math.max(cursor,f.start));
      for(const cap of captions.filter(x=>x.float===f.id))addParagraph(span(cap.start,cap.end),cap);
      cursor=Math.max(cursor,f.end);
    }
    main(cursor,b);
  }
  return {sections,paragraphs,sentences,tokens,figures:floats,equations:eqs,refs,citations,
    headings,labels:commands.filter(c=>c.command==='label'),masked,visible,tex};
}
module.exports={structure,sectionType,argument,lexical,wordPattern,compact,scrub,overlaps};
