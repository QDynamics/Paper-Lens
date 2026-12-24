'use strict';

const {protect, sentences, metrics, features, abstractRange} = require('./prose');
const model = require('./model.json');

function cdf(x, a) {
  if (x <= a[0]) return 0;
  let j=1;
  while (j < a.length && a[j] < x) j++;
  if (j === a.length) return 100;
  return 100*(j-1+(x-a[j-1])/(a[j]-a[j-1]))/(a.length-1);
}

function compare(m) {
  if (m.n < model.min || m.n > model.max) return null;
  return rankFeatures(features(m),model);
}
function rankFeatures(f,model) {
  const effects = model.names.map((name,i) => ({
    name, value:model.b[i+1] * Math.max(-4,Math.min(4, (f[name]-model.mu[i])/model.sd[i]))
  }));
  const margin = effects.reduce((sum,e)=>sum+e.value, model.b[0]);
  const index = (cdf(margin,model.low)+cdf(margin,model.high))/2;
  effects.sort((a,b)=>Math.abs(b.value)-Math.abs(a.value));
  return {index, margin, effects:effects.slice(0,5)};
}

// Only rules with an unambiguous local span offer a substitution. All other
// comments require an author to supply the scientific content.
const edits = [
  [/\bin order to\b/gi,'to','Shorten the purpose clause','“To” already introduces the purpose.'],
  [/\bdue to the fact that\b/gi,'because','Give the reason directly','“Because” connects the finding to its cause in one word.'],
  [/\bin spite of the fact that\b/gi,'although','Shorten the contrast','Keep the contrast and put the condition closer to the result.'],
  [/\bin the event that\b/gi,'if','State the condition directly','The shorter form keeps the same condition.'],
  [/\bfor the purpose of\b/gi,'for','Shorten the introduction','Check that the following phrase still names the purpose.'],
  [/\bat this point in time\b/gi,'now','Use a shorter time marker','Use the date or experimental stage if the timing matters.'],
  [/\bon a daily basis\b/gi,'daily','Name the interval','The adverb gives the same frequency.'],
  [/\bprior to\b/gi,'before','Simplify the timing','“Before” makes the order of operations clear.'],
  [/\bsubsequent to\b/gi,'after','Simplify the timing','“After” makes the order of operations clear.'],
  [/\b(?:a large number of|a considerable number of)\b/gi,'many','Shorten the quantity','Give the count if you have it. Otherwise “many” is more concise.'],
  [/\bthe majority of(?= (?:the|our|their|these|those|its|your|all|them|us)\b)/gi,'most of','Shorten the quantity','Keep an exact fraction when the threshold matters.'],
  [/\bthe majority of(?= [a-z]+s\b)(?! (?:these|those|its|us)\b)/gi,'most','Shorten the quantity','Keep an exact fraction when the threshold matters.'],
  [/\bhas the ability to\b/gi,'can','Use a direct verb','Keep any conditions that limit this capability.'],
  [/\bhave the ability to\b/gi,'can','Use a direct verb','Keep any conditions that limit this capability.'],
  [/\bis a consequence of\b/gi,'follows from','Make the inference direct','Check the direction of the inference before applying.'],
  [/\b(?:we|they) (?:performed|carried out) (?:a|an) comparison of\b/gi,x=>x.split(' ')[0]+' compared','Name the action','Use the verb “compared” to put the two cases next to the action.'],
  [/\bwe (?:performed|carried out) an analysis of\b/gi,'we analyzed','Name the action','The verb “analyzed” says what you did.'],
  [/\bwe (?:perform|carry out) an analysis of\b/gi,'we analyze','Name the action','The verb “analyze” says what you do.'],
  [/\bwe (?:conducted|performed|carried out) (?:a )?measurements? of\b/gi,'we measured','Name the action','Use “measured” to bring the quantity forward.'],
  [/\bwe (?:make use of|utilize)\b/gi,'we use','Simplify the verb','“Use” keeps the focus on your method.'],
  [/\bwe (?:made use of|utilized)\b/gi,'we used','Simplify the verb','“Used” keeps the focus on your method.'],
  [/\b(?:in close proximity to)\b/gi,'near','Shorten the description','Give a distance when the separation is important.'],
  [/\bwith the exception of\b/gi,'except for','State the exception directly','Keep the exception close to the claim it limits.'],
  [/\bby means of\b/gi,'using','Name the method','Check that the sentence still makes it clear who used the method.'],
  [/\b(?:in the vicinity of)\b/gi,'near','Shorten the description','Give a distance if it affects the result.']
];
const prompts = [
  [/\b(?:it is (?:important|interesting|worthwhile|essential|crucial) to (?:note|mention|emphasize|point out) that|it (?:should|must) be (?:noted|emphasized) that|it is worth noting that)\b/gi,
   'Lead with the observation','Try opening with the statement that follows. Keep a qualifier if it limits the claim.'],
  [/\b(?:highlights?|underscores?|emphasi[sz]es?|demonstrates?) the (?:critical |potential |great )?(?:importance|significance|effectiveness|potential|need|value|power|promise)\b/gi,
   'State the result behind the claim','What changed, relative to which control, and under what conditions? Give the observation before interpreting it.'],
  [/\b(?:significantly (?:better|higher|lower|improv\w*|reduc\w*|increas\w*|decreas\w*|outperform\w*|enhanc\w*)|(?:substantial|marked|considerable|significant|remarkable|dramatic) (?:improvements?|gains?|effectiveness|advantages?|benefits?|impact|increases?|reductions?|progress|differences?)|a high (?:level|degree) of (?:accuracy|efficiency|effectiveness|performance))\b/gi,
   'Quantify the comparison','Name the metric and baseline. Give the size and uncertainty if available. Keep “significant” when a statistical test supports it.'],
  [/\b(?:outperform(?:s|ed)? (?:existing|prior|previous|other|current|conventional|traditional|state-of-the-art) (?:approaches|methods|models|techniques)|state-of-the-art performance|superior performance)\b/gi,
   'Name the baseline','Which method did you compare against, on what data and with which metric?'],
  [/\b(?:a (?:novel and |highly )?(?:novel|innovative|powerful|promising|groundbreaking|revolutionary|cutting-edge|unique) (?:approach|framework|method|methodology|tool|technique|solution|strategy)|unprecedented (?:accuracy|precision|performance))\b/gi,
   'Say what is new','Identify the step or assumption that differs from prior work. Preserve a novelty claim only where you can support it.'],
  [/\b(?:provid(?:e|es|ing) (?:valuable|new|important|novel|deeper|critical|useful) insights? (?:into|on)|pav(?:e|es|ing) the way|open(?:s|ing)? (?:up )?(?:new|exciting) (?:avenues|possibilities|opportunities)|(?:wide[- ]ranging|broad|far[- ]reaching|profound|important) implications|contribut(?:e|es|ing) to (?:a |our |the )?(?:deeper|better|more comprehensive) understanding)\b/gi,
   'Define the implication','Name one inference the data support. If it depends on an untested condition, state that limit.'],
  [/\b(?:is|are|was|were) (?:clearly|conclusively|undoubtedly) (?:demonstrated|shown|established)|\b(?:clearly|obviously|undoubtedly|conclusively) (?:shows?|demonstrates?|proves?|indicates?)\b/gi,
   'Check the strength of the claim','Does the evidence prove the claim, or support it under stated assumptions? Keep the distinction explicit.'],
  [/\b(?:it (?:was|is|has been) (?:found|observed|demonstrated|shown) that|(?:a|an|the) (?:change|increase|decrease|improvement|reduction) (?:in [\w-]+ ){0,1} ?was observed)\b/gi,
   'Identify what changed','Try putting the measured quantity first. Keep the passive voice if the procedure matters more than the observer.'],
  [/\b(?:plays? (?:a|an) (?:crucial|pivotal|important|essential|vital|key|significant) role|(?:is|are) of (?:great|paramount|utmost) importance)\b/gi,
   'Explain the mechanism','What depends on this factor? Describe what changes when you vary or remove it.']
];

function review(source, format='auto') {
  const {text,spans} = protect(source,format);
  const m = metrics(text);
  const items = [];
  function add(start,end,kind,title,reason,change) {
    if (end <= start) return;
    let left=0, right=spans.length;
    while (left<right) {
      const mid=(left+right)>>1;
      if (spans[mid][1]<=start) left=mid+1;
      else right=mid;
    }
    if (left<spans.length && spans[left][0]<end) return;
    const quote = source.slice(start,end);
    const replacement = typeof change === 'function' ? change(quote) : change;
    const fix = replacement == null ? null : /^[A-Z]/.test(quote) ?
      replacement[0].toUpperCase()+replacement.slice(1) : replacement;
    items.push({start,end,kind,title,reason,quote,fix});
  }
  const flat = text.replace(/[^\S\r\n]/g,' ');
  for (const [pattern,replacement,title,reason] of edits) {
    for (const hit of flat.matchAll(pattern)) add(hit.index,hit.index+hit[0].length,'clarity',title,reason,replacement);
  }
  for (const [pattern,title,reason] of prompts) {
    for (const hit of flat.matchAll(pattern)) add(hit.index,hit.index+hit[0].length,'evidence',title,reason);
  }
  const sents = sentences(text);
  let prev = '', run = 0;
  for (const line of sents) {
    const opening = line.text.match(/^[\p{L}’'-]+(?:[ \t]+[\p{L}’'-]+)?/u)?.[0];
    const key = opening?.toLowerCase();
    run = key && prev===key ? run+1 : 1;
    prev = key;
    if (run === 3) add(line.start,line.start+opening.length,'flow','Repeated opening',
      'Three consecutive sentences begin alike. Keep the parallelism for a deliberate comparison, or lead with the result in one sentence.');
    if (line.words.length>=42 && !items.some(r=>r.start >= line.start && r.start < line.end)) {
      const first = line.text.match(/^[\p{L}\p{N}'’,-]+(?:[ \t]+[\p{L}\p{N}'’,-]+){0,5}/u)?.[0];
      if (first) add(line.start,line.start+first.length,'flow','Check a '+line.words.length+'-word sentence',
        'If this sentence combines the setup and the result, try a break between them. Keep any assumptions attached to the claim.');
    }
  }
  items.sort((a,b)=>a.start-b.start || b.end-a.end);
  let stop = -1;
  const notes = items.filter(it=>{if (it.start<stop) return false; stop=it.end; return true;});
  return {notes,m,benchmark:compare(m)};
}

function style(m) {
  const pct = x=>(100*x).toFixed(1)+'%';
  return {
    'Words per sentence':m.avg.toFixed(1),
    'Sentences starting with “We”':pct(m.first/(m.lines.length||1)),
    'Repeated three-word phrases':pct(m.triples),
    'Words starting with a digit':pct(m.numbers/(m.n||1)),
    'Sentences over 30 words':pct(m.lengths.filter(n=>n>30).length/(m.lines.length||1)),
    'Word length in characters':(m.words.reduce((a,w)=>a+w.length,0)/(m.n||1)).toFixed(1)
  };
}

module.exports = {review, compare, style, model, abstractRange, rankFeatures};
