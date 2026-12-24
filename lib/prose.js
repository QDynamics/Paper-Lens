'use strict';

// All offsets are UTF-16 code units, as in a textarea and VS Code's offsetAt.
function protect(source, format = 'auto', frozen = false, structural = false) {
  const tex = format === 'latex' || (format === 'auto' && /\\(?:begin|end|(?:sub)*section|cite\w*|ref|documentclass|label|text\w+|newcommand|emph|caption|abstract|includegraphics|qty|SI)\b|\\[%([]/.test(source));
  const spans = [];
  function ignore(start, end) {
    if (end > start) spans.push([start, end]);
  }
  function mask(pattern) {
    for (const match of source.matchAll(pattern)) ignore(match.index, match.index + match[0].length);
  }
  // Never match editorial suggestions across a masked stretch of markup.
  mask(/<!--[\s\S]*?(?:-->|$)/g);
  mask(/^\s{0,3}(?:~~~+|```+)[^\n]*\n[\s\S]*?(?:^\s{0,3}(?:~~~+|```+)[^\n]*|(?![\s\S]))/gm);
  // The structural view has already distinguished code spans from
  // TeX-style quotation marks. Do not mask it a second time.
  if(!structural)mask(/`+[^`\r\n]*`+/g);
  if(structural){
    // A pair of inequalities in running text is not an HTML tag.
    mask(/!?\[[^\]\n]*\]\([^\n)]*\)|\[@[^\]\n]*\]|https?:\/\/\S+|<\/?(?:a|b|i|u|sup|sub|code|span|strong|em|pre|div|p|br|hr|ol|ul|li|table|thead|tbody|tr|th|td|article|figure|figcaption|img|section|h[1-6]|mark|small|del|s|ins|math|m[ion])(?:\s[^<>\r\n]*)?\/?>/gi);
  }else mask(/!?\[[^\]\n]*\]\([^\n)]*\)|\[@[^\]\n]*\]|https?:\/\/\S+|<[^<>\r\n]+>/g);
  mask(/\\(?:\[[\s\S]*?\\\]|\([\s\S]*?\\\))/g);
  if(frozen) mask(/(?<!\\)\$\$[\s\S]*?(?<!\\)\$\$|(?<!\\)\$(?:\\.|[^$\\\r\n])+(?<!\\)\$/g);
  else {
    // Work across physical line wraps. Ignore dollar signs in comments, URLs
    // and code. A mismatched delimiter never hides the rest of a draft.
    const blocked=spans.slice();
    if(tex)for(const m of source.matchAll(/(?<!\\)%[^\r\n]*/g))blocked.push([m.index,m.index+m[0].length]);
    blocked.sort((a,b)=>a[0]-b[0]);
    let open=null, j=0;
    for(const m of source.matchAll(/(?<!\\)\${1,2}/g)){
      while(j<blocked.length && blocked[j][1]<=m.index)j++;
      if(blocked[j]?.[0]<=m.index)continue;
      if(!open||open[0]!==m[0]){open=m;continue;}
      const body=source.slice(open.index+m[0].length,m.index);
      if(body.length<=16000 && body.trim() && !/\\(?:section|chapter|begin\{document\})\b/.test(body)
        && !(m[0]==='$' && /^\d/.test(body) && /^\d/.test(source[m.index+1]||'') && /\s$/.test(body)))
        ignore(open.index,m.index+m[0].length);
      open=null;
    }
  }
  if (tex) {
    mask(/\\verb\*?([^\s\w])([^\r\n]*?)\1/g);
    const begin = /^[ \t]*\\begin\{document\}/m.exec(source);
    if (begin) ignore(0, begin.index + begin[0].length);
    const end = /\\(?:end\{document\}|begin\{thebibliography\})/.exec(source);
    if (end) ignore(end.index, source.length);
    mask(/(?<!\\)%[^\r\n]*/g);
    mask(/\\begin\{(equation\*?|align(?:at)?\*?|gather\*?|multline\*?|displaymath|math|eqnarray\*?|tikzpicture|verbatim\*?|lstlisting|minted|tabular\*?|array|algorithm\*?|matrix|cases|comment)\}[\s\S]*?\\end\{\1\}/g);
    mask(/\\(?:newcommand|renewcommand|providecommand|def|bibliographystyle|bibliography|usepackage|documentclass)\b[^\n]*/g);
    mask(frozen?/\\includegraphics\b[^\n]*/g:/\\includegraphics\*?\s*(?:\[[^\]]*\]\s*)?\{[^}]*\}/g);
    // A small balanced scanner handles nested citation options and section titles.
    const cmd = /\\([a-zA-Z@]+)\*?|\\[^\r\n]/g;
    const opaque = /^(?:\w*cite\w*|[cCvV]?ref|[aA]utoref|[eE]qref|[cC]ref|pageref|label|begin|end|url|href|[aA]uthor|affiliation|title|date|email|input|include|chapter|(?:sub)*section|paragraph|color|textcolor|hspace|vspace|tag|footnotemark|hypertarget|hyperref|setlength|SI|qty|num|unit|verb)$/i;
    for (let match; (match = cmd.exec(source)); ) {
      let stop = cmd.lastIndex;
      if (match[1] && opaque.test(match[1])) {
        for (let arg = 0; arg < 6; arg++) {
          let k = stop;
          while (source[k] === ' ' || source[k] === '\t' || (!frozen && (source[k]==='\r'||source[k]==='\n'))) k++;
          const open = source[k], close = open === '[' ? ']' : '}';
          if (open !== '[' && open !== '{') break;
          let depth = 1;
          for (k++; k < source.length && depth; k++) {
            if (source[k] === '\\') k++;
            else if (source[k] === open) depth++;
            else if (source[k] === close) depth--;
          }
          if (depth) break;
          stop = k;
          if (open === '{' && !/^(?:SI|qty|setlength)$/i.test(match[1])) break;
        }
      }
      ignore(match.index, stop);
      cmd.lastIndex = stop;
    }
    mask(/[{}~]/g);
  }
  if (!spans.length) return {text:source, spans:[]};
  spans.sort((a,b) => a[0]-b[0]);
  const merged = [];
  for (const span of spans) {
    const last = merged[merged.length-1];
    if (last && last[1] >= span[0]) last[1] = Math.max(last[1],span[1]);
    else merged.push(span);
  }
  let text = '', pos = 0;
  for (const [a,b] of merged) {
    text += source.slice(pos,a) + source.slice(a,b).replace(/[^\n\r]/g, ' ');
    pos = b;
  }
  return {text:text + source.slice(pos), spans:merged};
}

function sentences(text) {
  const result = [];
  let start = 0;
  function emit(end) {
    const raw = text.slice(start,end), trimmed = raw.trim();
    if (trimmed) {
      const offset = start + raw.length - raw.trimStart().length;
      const words = tokenize(trimmed);
      if (words.length) result.push({start:offset, end:offset+trimmed.length, text:trimmed, words});
    }
    start = end;
  }
  const breaks = /[.!?]+["”’')\]]*(?=\s|$)|\r?\n[ \t]*\r?\n/g;
  for (const m of text.matchAll(breaks)) {
    if (m[0] === '.' && /(?:\b(?:et al|e\.g|i\.e|cf|vs|approx|figs?|eqs?|refs?|sec|dr|prof|mr|mrs|ms|no|vol|rev|phys)|\b[A-Z])$/i.test(text.slice(Math.max(start,m.index-12),m.index))) continue;
    emit(m.index+m[0].length);
  }
  emit(text.length);
  return result;
}

function tokenize(text) {
  return text.match(/[\p{L}\p{N}]+(?:['’][\p{L}\p{N}]+)*/gu) || [];
}
function mean(xs) { return xs.reduce((a,b) => a+b,0) / Math.max(1,xs.length); }
function count(text, regex) { return (text.match(regex) || []).length; }
function repeated(words, n) {
  const grams = new Set();
  for (let i=0; i<=words.length-n; i++) grams.add(words.slice(i,i+n).join(' '));
  return words.length >= n ? 1-grams.size/(words.length-n+1) : 0;
}
function metrics(prose) {
  // Normalize even paragraph breaks before calculating ANY benchmark features.
  const clean = prose.replace(/\s+/g, ' ').trim();
  const lines = sentences(clean);
  const original = lines.flatMap(s => s.words);
  const words = original.map(x=>x.toLowerCase());
  const lengths = lines.map(s=>s.words.length);
  const avg = mean(lengths);
  const cv = Math.sqrt(mean(lengths.map(x => (x-avg)**2))) / (avg||1);
  return {clean, lines, original, words, avg, cv, lengths, n:words.length,
    triples:repeated(words,3), numbers:words.filter(x=>/^\d/.test(x)).length,
    first:lines.filter(s=>/^we\b/i.test(s.text)).length};
}

// Prose features derived from the audit plus counts that characterize scientific
// language. No raw text, prompt ID, line breaks or whitespace features in the fit.
function features(m) {
  const {clean, original, words, avg, cv, lengths, triples, numbers} = m;
  const n = m.n || 1, s = lengths.length || 1;
  const t = clean.toLowerCase();
  const rate = re => 100*count(t,re)/n;
  const share = re => 100*words.filter(w=>re.test(w)).length/n;
  const f = {
    'Average sentence length':avg,
    'Sentence length variation':cv,
    'Short sentences':lengths.filter(x=>x<=8).length/s,
    'Long sentences':lengths.filter(x=>x>=35).length/s,
    'Average word length':mean(words.map(w=>w.length)),
    'Distinct words':new Set(words).size/n,
    'Repeated word pairs':repeated(words,2),
    'Repeated three-word phrases':triples,
    'Repeated five-word phrases':repeated(words,5),
    'Long words':share(/^.{8}/u),
    'Numbers':numbers/n,
    'Apostrophes':share(/['’]/),
    'Commas':rate(/,/g),
    'Colons':rate(/:/g),
    'Semicolons':rate(/;/g),
    'Questions or exclamations':rate(/[!?]/g),
    'Dashes':rate(/[—–]/g),
    'Parentheses':rate(/\(/g),
    'Hyphenated terms':rate(/\p{L}-\p{L}/gu),
    'Acronyms':original.filter(x=>/^[A-Z]{2,}$/.test(x)).length/n,
    'Single letters':share(/^[b-hj-z]$/),
    'Transitions':rate(/\b(?:moreover|furthermore|additionally|in conclusion|overall|in summary)\b/g),
    'Paper framing':rate(/\bthis (?:work|study|paper|research|article)\b/g),
    'Direct result verbs':rate(/\bwe (?:show|find|prove|give|derive|measure)\b/g),
    'First-person plural':rate(/\bwe\b/g),
    'Emphasis verbs':rate(/\b(?:highlights?|underscores?)\b/g),
    'Significance language':rate(/\bsignifican(?:t|tly|ce)\b/g),
    'Findings phrasing':rate(/\bour findings\b/g),
    'Possessives':share(/^(?:our|their|its|his|her|your)$/),
    'Passive constructions':rate(/\b(?:is|are|was|were|be|been) (?:\w+ed|shown|found|seen|known|given|made|done|used)\b/g),
    'Scope and conditions':share(/^(?:when|where|if|unless|under|only|except|whenever|provided|assuming|within)$/),
    'Promotional wording':share(/^(?:novel|powerful|promising|innovative|cutting|remarkable|crucial|vital|comprehensive|valuable|potential|profound|transformative|various|numerous|important|unique)$/),
    'General implications':share(/^(?:insights?|understanding|advancements?|implications?|challenges?|opportunities|avenues?|future|landscape|impact|further|explore|explores|contributes?)$/),
    'Demonstratives':share(/^(?:this|these|those|such)$/),
    'Indefinite articles':share(/^(?:a|an)$/),
    'Definite articles':share(/^the$/),
    'Modals':share(/^(?:can|may|might|should|could|would|will|must)$/),
    'Contrast':share(/^(?:although|while|yet|but|however|despite|whereas|unlike|instead|even)$/),
    'Adverbs ending in ly':share(/^.{2,}ly$/),
    'Words ending in ing':share(/^.{2,}ing$/),
    'Words ending in ed':share(/^.{2,}ed$/),
    'Abstract nouns':share(/(?:tions?|ments?|ness|ities|ity|ances?|ences?)$/),
    'Conjunctions':share(/^(?:and|or)$/),
    'Relative clauses':share(/^(?:that|which|whose|whom|who)$/),
    'Negations':share(/^(?:no|none|never|not|without|neither|nor|cannot)$/),
    'Infinitives and to':share(/^to$/),
    'Of phrases':share(/^of$/),
    'Comparisons':share(/^(?:than|compared|relative|between|against|versus|both|either|respectively|same)$/)
  };
  return f;
}

function abstractRange(source) {
  const b = /^[ \t]*\\begin\{abstract\}/m.exec(source);
  if (!b) return null;
  const start = b.index + b[0].length;
  const closing = /\\end\{abstract\}/g;
  closing.lastIndex=start;
  let end=-1;
  for (let m; (m=closing.exec(source)); ) {
    const prefix=source.slice(source.lastIndexOf('\n',m.index)+1,m.index);
    if (!/(?<!\\)%/.test(prefix)) {end=m.index;break;}
  }
  if (end < start) return null;
  const body = source.slice(start,end);
  if (!body.trim()) return null;
  return [start+body.length-body.trimStart().length,start+body.trimEnd().length];
}

module.exports = {protect, sentences, tokenize, metrics, features, abstractRange};
