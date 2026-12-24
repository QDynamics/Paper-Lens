'use strict';
// Sentence joins are strictly internal to a single paragraph. Preserve the
// original strings, token locations, and all citation and formula offsets.
const {compact,overlaps}=require('./structure');
const {parseSource}=require('./typesetting');
const journalWord=/\b(?:J|Phys|Sci|Math|Opt|Chem|Lett|Comput|Appl|Ann|Proc|Commun|Nucl|Technol|Rev|Theor|Res|Stat|Astron|Physiol|Nat|Biol|Mod|Quant|Inf|Europhys|Found|Gen|Polon|Semicond|Conf|Rep|Astrophys|Geophys|Soc|Acad|Natl|Trans|Eng|Mater|Adv)\./;
const volume=/\b((?:[A-Z][A-Za-z]{0,10}\.[\s~]{0,32}){2,7}(?:[A-Z][\s~]{1,15})?)(\d{1,4})(?=\b)/g;
const details=/^(?:\(\d{1,3}\))?(?:[\s~]{0,14}[,;:][\s~]{0,12}(?:pp?\.[\s~]*)?[A-Z]?\d{1,8}\b|[\s~]{1,12}[A-Z]?\d{1,8}\b|[\s~]{0,14}\((?:19|20)\d{2}\))/;
function protectedEnds(visible){
  const ends=new Set();
  if(!journalWord.test(visible))return ends;
  const plain=visible.replace(/\\(?:text(?:bf|it|rm|normal|sf|sl)|emph|it|bf|rm|sl)\b|[{}]|\\(?=\s)/g,s=>' '.repeat(s.length));
  for(const m of plain.matchAll(volume)){
    if(/\r?\n\s*\r?\n/.test(m[0]))continue;
    const tail=plain.slice(m.index+m[0].length,m.index+m[0].length+50);
    const match=details.exec(tail);
    if(!match||/\r?\n\s*\r?\n/.test(match[0]))continue;
    // Leave initials, month names, and the sentence preceding a title alone.
    const terms=Array.from(m[1].matchAll(/[A-Z][A-Za-z]{0,10}\./g));
    let i=terms.length;
    if(i&&/^[A-HX]\.$/.test(terms[i-1][0]))i--;
    const stop=i;
    while(i&&journalWord.test(terms[i-1][0]))i--;
    if(stop-i<2||terms.slice(i,stop).every(t=>t[0]==='J.'))continue;
    for(const t of terms.slice(i))ends.add(m.index+t.index+t[0].length);
  }
  return ends;
}
function repair(doc){
  const ends=protectedEnds(doc.visible);
  if(!ends.size)return doc;
  const sentences=[],removed=[];
  for(let i=0;i<doc.sentences.length;i++){
    const s=doc.sentences[i];
    let last=s;
    while(ends.has(last.end)&&doc.sentences[i+1]?.paragraph===s.paragraph){
      removed.push(last.end-1);
      last=doc.sentences[++i];
    }
    if(s===last)sentences.push({...s,id:sentences.length});
    else{
      const {start,first}=s,{end}=last;
      const pieces=doc.sentences.slice(s.id,last.id+1);
      const clauses=[];
      for(const part of pieces){
        const [head,...rest]=part.clauses;
        if(head){
          if(clauses.length)clauses.at(-1).end=head.end;
          else clauses.push({...head});
          for(const item of rest)clauses.push({...item});
        }
      }
      sentences.push({...s,id:sentences.length,end,n:last.first+last.n-first,
        text:doc.visible.slice(start,end),plain:compact(doc.masked.slice(start,end)),clauses,
        conditions:pieces.flatMap(v=>v.conditions),refs:overlaps(doc.refs,start,end),
        citations:overlaps(doc.citations,start,end)});
    }
  }
  if(!removed.length)return doc;
  doc.sentences=sentences;
  for(const p of doc.paragraphs)p.sentences=[];
  for(const s of sentences){
    doc.paragraphs[s.paragraph].sentences.push(s.id);
    for(let i=s.first;i<s.first+s.n;i++)doc.tokens[i].sentence=s.id;
  }
  doc.layout={...doc.layout,journalStops:removed};
  return doc;
}
const parseJournal=(...args)=>repair(parseSource(...args));
module.exports={protectedEnds,repair,parseJournal};
