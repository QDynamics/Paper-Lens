'use strict';
const {structure,lexical,argument,scrub,compact,wordPattern,overlaps}=require('./structure');
const {windows,reference,score}=require('./signals');
const {local}=require('./detect');
const {contrast}=require('./contrast');
const profiles=require('./body-statistics.json');

// Display text belongs to the paper. A link destination or colour does not.
// Work on balanced arguments, leaving unrecognised commands to the parser.
const display=/\\(?:text(?:bf|it|sl|normal|rm|sf|tt|sc|up|color)|emph|underline|colorbox|href|hyperlink|hypertarget)\b/;
const two=/^\\(?:textcolor|colorbox|href|hyperlink|hypertarget)$/;
function decorationRanges(text){
  const ranges=[];
  // Bound total scanning even for repeated unmatched openers.
  let work=0;
  const re=new RegExp(display.source,'g');
  for(const m of text.matchAll(re)){
    if(work>12*text.length+2048)break;
    if(text[m.index-1]==='\\')continue;
    let a=m.index+m[0].length;
    const args=two.test(m[0]);
    if(args){
      const opt=argument(text,a,true);
      if(opt)a=opt.next;
      const opt2=argument(text,a);
      if(!opt2){work+=Math.min(200000,text.length-a);continue;}
      a=opt2.next;
    }
    const inner=argument(text,a);
    work+=inner?inner.next-m.index:Math.min(200000,text.length-a);
    if(!inner||inner.start===inner.end)continue;
    ranges.push({start:m.index,end:inner.start},{start:inner.end,end:inner.next});
  }
  return ranges;
}
function softLines(text,source){
  const ranges=[];
  // A hard-wrapped reference following "shown in" is not a caption.
  // Preserve blank lines, explicit headings and isolated caption lines.
  for(const m of text.matchAll(/\r?\n(?=[ \t]*(?:(?:fig(?:ure)?\.?|table)[ \t]+[S\d]+|(?:abstract|introduction|discussion|results|methods|background|conclusions?)\.?[ \t]*(?:\r?$|\n)))/gim)){
    const before=text.slice(Math.max(0,m.index-140),m.index).split('\n').at(-1).trim();
    const next=text.slice(m.index+m[0].length,m.index+m[0].length+40).trimStart();
    if(!before||/^(?:#|\\(?:begin|end|(?:sub)*section|chapter|caption))/.test(before))continue;
    if(source.slice(source.lastIndexOf('\n',m.index-1)+1,m.index).includes('%'))continue;
    const ref=/^(?:fig(?:ure)?\.?|table)\s/i.test(next);
    if(ref?!/\b(?:in|of|to|from|and|or|on|at|by|with|see|as|cf\.?|through|compare|following)\s*\(?$/i.test(before):
      !/^[a-z]/.test(next)||!/[A-Za-z]{2}$/.test(before)||!/\s/.test(before))continue;
    ranges.push({start:m.index,end:m.index+m[0].length});
  }
  return ranges;
}
// Temporarily protect a multi-line "et al." from the unwrapped
// abbreviation rule. Restore literal dots in all returned source views.
function abbreviations(text,visible){
  if(!/\bet\s{2,}al\./i.test(visible)||text.includes('\uE204'))return text;
  const parts=[];let last=0;
  for(const m of visible.matchAll(/\bet\s{2,}al\.(?=\s)/gi)){
    if(!/^et\s+al\.$/i.test(text.slice(m.index,m.index+m[0].length))||/\r?\n[ \t]*\r?\n/.test(m[0]))continue;
    const k=m.index+m[0].length;
    parts.push(text.slice(last,k-1),'\uE204');
    last=k;
  }
  return parts.length?parts.join('')+text.slice(last):text;
}
function restoreStops(doc){
  const fix=s=>s.replaceAll('\uE204','.');
  doc.visible=fix(doc.visible);doc.masked=fix(doc.masked);
  for(const s of doc.sentences){s.text=fix(s.text);s.plain=fix(s.plain);}
  for(const group of [doc.sections,doc.headings])for(const h of group)h.title=fix(h.title);
}
function citationKeys(doc){
  // PDF/JATS exports sometimes leave an empty list such as "[, ]".
  // Do not invent an identifier. Respect references spanning soft lines.
  const found=doc.citations.filter(r=>doc.visible[r.start]!=='['||/[\d@]/.test(r.key));
  for(const m of doc.visible.matchAll(/\[[\d,;\u2013 \t\r\n-]{1,100}\]/g)){
    if(!/\d/.test(m[0])||!/\r?\n/.test(m[0])||/\r?\n[ \t]*\r?\n/.test(m[0]))continue;
    found.push({start:m.index,end:m.index+m[0].length,kind:'citation',key:compact(m[0].slice(1,-1))});
  }
  if(found.length!==doc.citations.length||found.some((r,i)=>r!==doc.citations[i])){
    found.sort((a,b)=>a.start-b.start);
    doc.citations=found;
    for(const s of doc.sentences)s.citations=overlaps(found,s.start,s.end);
  }
  return doc;
}
function parseSource(source,format='auto',profile='auto'){
  if(format==='plain'||!display.test(source)&&!source.includes('\n'))return citationKeys(structure(source,format,profile));
  const force=format==='auto'&&/\\(?:href|colorbox|hyperlink|hypertarget|underline)\s*(?:\[|\{)/.test(source);
  const mode=force?'latex':format;
  const {visible,tex}=lexical(source,mode);
  if(!tex)return citationKeys(structure(source,format,profile));
  const decorations=decorationRanges(visible),joins=softLines(visible,source);
  let text=scrub(source,decorations);
  if(joins.length){
    const parts=[];let pos=0;
    for(const {start,end} of joins){
      parts.push(text.slice(pos,start),' '.repeat(end-start));
      pos=end;
    }
    text=parts.join('')+text.slice(pos);
  }
  const shadow=abbreviations(text,visible);
  const doc=structure(shadow,'latex',profile);
  if(shadow!==text)restoreStops(doc);
  if(decorations.length||joins.length||shadow!==text)
    doc.layout={decorations:decorations.length/2,joins:joins.length,abbreviations:shadow!==text};
  return citationKeys(doc);
}
// A language-only copy. Closing braces, citations and maths may have
// introduced artificial gaps before punctuation. Keep punctuation counts
// and every word offset fixed. Numeric checks use the original document.
function languageView(doc,source){
  // Dollar math can already be masked by the Markdown/plain parser.
  // Restrict relocation to known math spans there. Never enable TeX
  // comment parsing for a paragraph just because a dollar appeared.
  const ends=doc.tex?null:new Map(doc.equations.filter(e=>e.kind==='inline').map(e=>[e.end,e.start]));
  if(ends&&!ends.size)return {doc,moves:[]};
  const masked=doc.masked,parts=[],moves=[];
  let last=0;
  for(const m of masked.matchAll(/\s+/g)){
    const at=m.index,end=at+m[0].length;
    if(!at||end>=masked.length||!/[.,;:!?]/.test(masked[end]))continue;
    const suffix=masked.slice(end,end+8).match(/^[.,;:!?]+/)[0];
    if(!/\s/.test(masked[end+suffix.length]||' '))continue;
    const gap=source.slice(at,end);
    if(ends){
      const first=ends.get(at+gap.trimEnd().length);
      if(first===undefined||first<at||source.slice(at,first).trim())continue;
    }
    if(!/[}$]|\\(?:\(|\[|%)/.test(gap)||/(?:^|[^\\])%/.test(gap)||/\r?\n[ \t]*\r?\n/.test(gap))continue;
    if(/\\(?:begin|end|chapter|(?:sub)*section|caption|includegraphics)\b/.test(gap))continue;
    moves.push({at,after:end,count:suffix.length});
    parts.push(masked.slice(last,at),suffix,m[0]);
    last=end+suffix.length;
  }
  if(!moves.length)return {doc,moves};
  return {doc:{...doc,masked:parts.join('')+masked.slice(last)},moves};
}
function restoreEnds(blocks,moves){
  let j=0;
  for(const b of blocks){
    while(j<moves.length&&moves[j].at<b.start)j++;
    let k=j;
    while(k<moves.length&&moves[k].at<b.end)k++;
    if(k===j)continue;
    b.typeset=k-j;
    const last=moves[k-1];
    if(b.end===last.at+last.count){
      // The final punctuation came from farther along the same source.
      // Do not terminate a highlight in the middle of a TeX command.
      b.end=last.after+last.count;
      b.view=b.view.padEnd(b.end-b.start,' ');
    }
  }
  return blocks;
}
// Hyphenated compounds cannot be rejoined in the coordinate-preserving
// view. Compact them only in the language string consumed by the scorer.
function joinDecorations(view,source,start){
  if(!/[-‐‑–−()]\s|\s[-‐‑–−)]/.test(view))return null;
  const parts=[];
  let last=0;
  for(const m of view.matchAll(/\s+/g)){
    const a=m.index,b=a+m[0].length;
    if(!a||b>=view.length)continue;
    const t=source.slice(start+a,start+b);
    const prefix=/[-‐‑–−()]/.test(view[a-1])&&display.test(t)&&t.startsWith('\\')&&t.endsWith('{');
    const suffix=/[-‐‑–−)]/.test(view[b])&&/^}+$/.test(t);
    if(!prefix&&!suffix)continue;
    parts.push(view.slice(last,a));last=b;
  }
  if(!last)return null;
  const candidate=compact(parts.join('')+view.slice(last));
  if((view.match(wordPattern)||[]).join('\n')!==(candidate.match(wordPattern)||[]).join('\n'))return null;
  return candidate;
}
function finish(b,source){
  const value=joinDecorations(b.view,source,b.start);
  if(!value||value===b.text)return b;
  b.text=value;b.joined=true;
  if(!b.engine||!b.eligible)return b;
  const r=local(b.text,'masked');
  const useContrast=b.ref==='short'||b.ref==='body';
  const stats=useContrast?contrast(b.text,profiles[b.ref==='short'?'60':'120'],true):null;
  const peak=r.chunks.reduce((a,c)=>a&&a.index>=c.index?a:c,null);
  Object.assign(b,{rank:r.meanRank,raw:stats?.value??r.meanRank,margin:r.meanMargin,
    effects:stats?.effects||peak?.effects||[],influence:useContrast?null:peak?.index});
  if(b.check)b.check=reference(b.raw,b.ref,b.engine,b.check.budget,b.check.role);
  return b;
}
function scored(lang,source,cache,options){
  const blocks=score(lang.doc,cache,options.budget,options.domain,options.rawOnly);
  if(!lang.doc.tex&&!lang.moves.length)return blocks;
  restoreEnds(blocks,lang.moves);
  if(lang.doc.layout?.decorations)for(const b of blocks)finish(b,source);
  return blocks;
}
function formatBlock(b,source,doc){
  const lang=languageView(doc,source);
  if(lang.moves.length){
    const rebuilt=restoreEnds(windows(lang.doc),lang.moves)[b.id];
    if(b.first!==rebuilt.first||b.n!==rebuilt.n)throw Error('Word boundaries changed');
    Object.assign(b,rebuilt);
  }
  return doc.layout?.decorations?finish(b,source):b;
}
module.exports={parseSource,languageView,restoreEnds,formatBlock,scored,joinDecorations};
