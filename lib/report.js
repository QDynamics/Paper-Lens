'use strict';

// Text from the user-visible English sidebar. A report can be partial. An
// excerpt is just a locator, never evidence about where a flagged span ends.
const clean=s=>s.normalize('NFKC').replace(/\u00ad/g,'').trim();
const levels=['weak','moderate','strong'];
const title=s=>s[0].toUpperCase()+s.slice(1);
function summary(raw) {
  const text=clean(raw).replace(/\s+/g,' ');
  const total=/\b(\d{1,6})\s+passages?\b/i.exec(text);
  const pct=/(?:possible\s+A[I1l]\s+text\s+detected\s*[:·-]?\s*|^)(\d{1,3}(?:\.\d+)?)\s*%/i.exec(text)
    || /\b(\d{1,3}(?:\.\d+)?)\s*%\s+of this text appears to be AI-generated/i.exec(text);
  const counts=Object.fromEntries(levels.map(name=>{
    const m=text.match(new RegExp('\\b(\\d{1,6})\\s*'+name+'\\b','i'));
    return [name,m?Number(m[1]):null];
  }));
  const all=levels.every(l=>counts[l]!=null);
  const sum=all?Object.values(counts).reduce((a,b)=>a+b,0):null;
  const n=total?Number(total[1]):sum;
  return {n,counts,score:pct?Number(pct[1]):null,conflict:sum!=null&&n!==sum};
}
function parse(raw) {
  if(typeof raw!=='string'||raw.length>500000)throw Error('Choose a shorter report.');
  if((raw.match(/possible\s+A[I1l]\s+text\s+detected/gi)||[]).length>1)throw Error('Paste only one summary per report. Add just the extra previews below it.');
  const info=summary(raw);
  if(info.score!=null && info.score>100)throw Error('Check the percentage. It must be between 0 and 100.');
  if(info.conflict)throw Error('Check the counts. Weak, moderate and strong must add up to the reported total.');
  const cards=[];
  let level='',words=[];
  function flush() {
    if(level && words.length)cards.push({level,quote:words.join(' ').replace(/[.…]+$/,'').trim()});
    level='';words=[];
  }
  for (const line of raw.split(/\r?\n/).map(clean).filter(Boolean)) {
    const m=/^(?:(?:very |somewhat )?likely AI text\s*)?(weak|moderate|strong)(?: AI patterns)?(?:\s*[|:·–—-]\s*(.*))?$/i.exec(line);
    if(m){flush();level=m[1].toLowerCase();if(m[2])words.push(m[2]);continue;}
    if(/^(?:Learn more|Dismiss|Before you turn it in|Possible AI text detected|We found AI patterns|Passages to review|\d+\s+of\s+\d+|.{0,30}\bAI text$)/i.test(line)){flush();continue;}
    if(level && words.length<10)words.push(line);
  }
  flush();
  if(!cards.length&&info.score==null&&info.n==null)throw Error('Paste the summary, or put a strength and a preview on each line.');
  if(cards.length>1000)throw Error('Import up to 1,000 previews at a time.');
  return {...info,cards};
}
function normalized(s){
  const idx=[],chars=[];
  for(let i=0;i<s.length;i++){
    const v=s[i];
    if(/[a-z0-9]/i.test(v)){idx.push(i);chars.push(v.toLowerCase());}
  }
  return {idx,str:chars.join('')};
}
function locate(haystack,excerpt) {
  const {idx,str}=haystack;
  const term=normalized(excerpt.slice(0,512).replace(/(\\[a-zA-Z]+)A(?=\d)/g,'$1^')).str;
  if(term.length<20)return;
  // Match only a continuous, unique run of letters and digits. If OCR has
  // altered a symbol or word, leave the rest outside the marked range.
  let from=str.indexOf(term),size=term.length;
  if(from<0){
    size=0;
    for(let j=0;j<=term.length-22;j+=3){
      const part=term.slice(j,j+22);
      let k=str.indexOf(part);
      if(k<0||str.indexOf(part,k+1)>=0)continue;
      let a=j,b=j+22;
      while(a && k && term[a-1]===str[k-1]){k--;a--;}
      while(b<term.length && term[b]===str[k+b-a])b++;
      if(b-a>size){size=b-a;from=k;}
      j=b-3;
    }
  }
  if(from<0 || str.indexOf(term,from+1)>=0)return;
  return {start:idx[from],end:idx[from+size-1]+1,partial:size<term.length||excerpt.length>512};
}
function imported(source,raw){
  const info=parse(raw),haystack=normalized(source);
  const flagged=[];
  for(const {level,quote} of info.cards) {
    const m=locate(haystack,quote);
    if(!m || flagged.some(f=>f.start<m.end&&m.start<f.end))continue;
    const excerpt=source.slice(m.start,m.end).replace(/\s+/g,' ').slice(0,175);
    flagged.push({...m,level,excerpt});
  }
  flagged.sort((a,b)=>a.start-b.start);
  return {kind:'import',score:info.score,counts:info.counts,reported:info.n,previews:info.cards.length,
    masked:source,spans:[],flagged,chunks:flagged};
}

// Convert only the recognized sidebar into editable text. Discard other OCR
// text and never send the image or OCR output to the online connector.
function fromRows({lines,detail,summary:large}){
  const reading=arr=>[...(arr||[])].sort((a,b)=>a.y-b.y||a.x-b.x);
  const candidates=[large,detail,lines].filter(a=>a?.length).map(a=>{
    const label=a.find(l=>/Possible A[I1l] text detected/i.test(l.t));
    const subset=label?a.filter(l=>l.x>=label.x-24 && l.x<=label.x+3.8*label.w):a;
    return {rows:reading(subset),text:reading(subset).map(l=>l.t).join('\n')};
  });
  const stats=candidates.map(c=>summary(c.text));
  const best=stats.find(s=>s.n!=null&&!s.conflict&&levels.every(k=>s.counts[k]!=null))||stats.find(s=>s.n!=null);
  const pct=stats.find(s=>s.score!=null)?.score;
  const result=[];
  if(pct!=null)result.push('Possible AI text detected '+pct+'%');
  if(best)result.push([best.n+' passages',...['strong','moderate','weak'].filter(k=>best.counts[k]!=null).map(k=>best.counts[k]+' '+k)].join(', '));
  const collections=candidates.map(({rows})=>{
    const cards=[];
    let level='',parts=[];
    const finish=()=>{
      if(level && parts.join(' ').length>=20)cards.push(title(level)+' | '+parts.join(' '));
      level='';parts=[];
    };
    for(const row of rows){
      const t=clean(row.t);
      const label=t.match(/^(?:(?:very |somewhat )?likely AI text\s*)?(weak|moderate|strong)$/i);
      if(label){finish();level=label[1].toLowerCase();continue;}
      if(/(?:\bAI text$|Learn more|Dismiss|Before you turn it in|Passages to review|^Summary$)/i.test(t)){finish();continue;}
      if(level&&t.length>3&&parts.length<5)parts.push(t);
    }
    finish();return cards;
  });
  const cards=collections.sort((a,b)=>b.length-a.length)[0]||[];
  return result.concat(cards).join('\n');
}
module.exports={parse,imported,fromRows};
