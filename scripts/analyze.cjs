#!/usr/bin/env node
'use strict';
// This command has no network path. Only a requested local classifier
// starts the optional isolated Python process.
const fs=require('node:fs/promises');
const path=require('node:path');
const {parseArgs}=require('node:util');
const {analyze}=require('../lib/manuscript');
const {parseData}=require('../lib/datasets');
const {inspect}=require('../lib/abstract-scan');
const {prepareLocal,localPayload,readLocal}=require('../lib/local-sentences');
const {inputDigests,createReport,fingerprint}=require('../lib/audit');
const {textReview}=require('../lib/text-review');
const {assemble,stamp}=require('../lib/project');
const {LocalProcess}=require('../lib/deep');
const {repeatBatch}=require('./repeatability.cjs');
const {version}=require('../package.json');

const help=[
  'Paper Lens '+version+' · offline manuscript review',
  'node scripts/analyze.cjs FILE [options]',
  '  --format auto | latex | plain',
  '  --profile auto | abstract | introduction | results | discussion | figure | figure-summary | caption',
  '  --profile figure-summary    Standalone image descriptions always use raw scores.',
  '  --domain physics | general        --budget p05 | p01',
  '  --engine quick | luca | desklib   --cpu',
  '  --check-batches  Repeat each main window separately with a local classifier. JSON only.',
  '  --abstract rank | combined | shift    (quick only)',
  '  --body contrast | edits | cross       (quick only, edits 90–149, cross exactly 120 words)',
  '  --raw-only    No prose cutoff or archive flags. Recommended for PDF extracts and proofs.',
  '  --contexts    Include an extra 60-word context study of eligible abstracts.',
  '  --flow               Add local raw scores for intact paragraphs, sentences and transitions.',
  '  --sentence-effects   Compare scores after omitting each eligible sentence (extra local runs when requested).',
  '  --paragraphs  Compare 90–360 word body paragraphs with their highest window (Desklib only).',
  '  --three N      Check one group of three body paragraphs starting at N (1-based, CS reference).',
  '  --targets     Add a separate offline 30-word map (5 complete body windows required).',
  '  --subject quantum | physics  Add a separate quantum or other-physics abstract comparison (Physics only).',
  '  --note-drafts  Compare an abstract or introduction with drafts from one session (Physics only).',
  '  --prior FILE  Compare with an earlier version.',
  '  --version-check  Archive wording only. Failed on newer revisions. Requires --prior and Physics.',
  '  --include FILE  Supply a referenced .tex file under the main directory. Repeat for each part.',
  '  --data FILE   Match local CSV, TSV or JSON series to figures and tables.',
  '  --text-report Format a short reading checklist. JSON includes the full results.',
  '  --output FILE Write to a new .json file (.txt with --text-report). Standard output by default.',
  '  --help',
  'Use UTF-8 inputs. Reports may contain headings, short quotations, data labels and scientific numbers.'
].join('\n');
function parse(argv){
  const choices={format:['auto','latex','plain'],profile:['auto','abstract','introduction','results','discussion','figure','figure-summary','caption'],
    subject:['off','quantum','physics'],domain:['physics','general'],budget:['p05','p01'],engine:['quick','luca','desklib'],abstract:['rank','combined','shift'],body:['contrast','edits','cross']};
  const options=Object.fromEntries([...Object.keys(choices),'three','data','prior','output'].map(k=>[k,{type:'string'}]));
  options.include={type:'string',multiple:true};
  for(const k of ['help','contexts','targets','paragraphs','cpu','raw-only','note-drafts','version-check','flow','sentence-effects','text-report','check-batches'])options[k]={type:'boolean'};
  const {values:v,positionals}=parseArgs({args:argv,options,allowPositionals:true});
  if(v.help)return {help:true};
  if(positionals.length!==1)throw Error('Choose one manuscript file. See --help.');
  for(const [k,a] of Object.entries(choices)){
    if(v[k]==null)v[k]=a[0];
    else if(!a.includes(v[k]))throw Error('Choose --'+k+' from '+a.join(', ')+'.');
  }
  if(v.engine!=='quick'&&(v.abstract!=='rank'||v.body!=='contrast'))throw Error('Phrasing is a separate quick scan. Select one detector at a time.');
  if(v.profile==='figure-summary')v['raw-only']=true;
  if(v.cpu&&v.engine==='quick')throw Error('--cpu applies to a local classifier.');
  if(v['check-batches']&&(v.engine==='quick'||v['text-report']))
    throw Error('--check-batches requires --engine luca or desklib and a JSON report.');
  if(v.paragraphs&&(v.engine!=='desklib'||v['raw-only']))throw Error('--paragraphs requires --engine desklib with prose comparisons enabled.');
  if(v.three!=null){
    if(v['raw-only']||!/^[1-9][0-9]*$/.test(v.three)||!Number.isSafeInteger(+v.three))
      throw Error('--three requires a positive paragraph number and active prose comparisons.');
    v.three=Number(v.three);
  }
  if(v.subject!=='off'&&(v['raw-only']||v.domain!=='physics'))throw Error('Subject comparisons require Physics and a prose reference.');
  if(v['note-drafts']&&(v['raw-only']||v.domain!=='physics'))throw Error('Note draft comparisons require Physics and a prose reference.');
  if(v['version-check']&&(!v.prior||v['raw-only']||v.domain!=='physics'))throw Error('--version-check requires --prior, Physics and an active prose reference.');
  if(v['raw-only']&&(v.targets||v.contexts))throw Error('Raw scores have no target or context thresholds. Omit --contexts and --targets.');
  if(v.include&&(v.format==='plain'||v.include.length>119))throw Error('Use a main LaTeX file and at most 119 explicit parts.');
  if(v.output!=null){
    if(v['text-report']){
      if(!/\.txt$/i.test(v.output))throw Error('Use a new .txt file for this report.');
    }else if(!/\.json$/i.test(v.output))throw Error('Use a new .json file for this report.');
  }
  for(const k of ['data','prior'])if(v[k]==='')throw Error('Provide the path for --'+k+'.');
  return {...v,input:positionals[0]};
}
async function readText(file,limit=2_000_000){
  const stat=await fs.stat(file);
  if(!stat.isFile()||stat.size>limit)throw Error('Choose a local UTF-8 file up to '+limit+' bytes.');
  const text=new TextDecoder('utf-8',{fatal:true}).decode(await fs.readFile(file));
  if(text.includes('\0'))throw Error('Choose a UTF-8 text file.');
  return text.replace(/\r\n?/g,'\n');
}
async function run(v){
  let source=await readText(v.input),project=null;
  if(v.include){
    const base=path.dirname(path.resolve(v.input));
    const root=path.basename(v.input);
    const files=[{name:root,text:source}];
    let size=source.length;
    for(const pathGiven of v.include){
      const name=path.relative(base,path.resolve(pathGiven)).split(path.sep).join('/');
      if(/^(?:\.\.(?:\/|$)|[a-z]:|\/)/i.test(name)||!/\.(?:tex|ltx)$/i.test(name))throw Error('Choose LaTeX parts inside the main file directory.');
      const text=await readText(pathGiven);
      size+=text.length;
      if(size>2_000_000)throw Error('Choose a project with at most two million characters.');
      files.push({name,text});
    }
    const joined=assemble(files,root);
    source=joined.text;
    project=await stamp(joined,fingerprint);
  }
  const prior=v.prior?await readText(v.prior):'';
  const data=v.data?parseData(await readText(v.data,4_000_000)):[];
  const options={data,prior,profile:v.profile,domain:v.domain,budget:v.budget,abstractMetric:v.abstract,bodyMetric:v.body,neighborhood:!!v.contexts,targets:!!v.targets,rawOnly:!!v['raw-only']};
  options.noteComparison=!!v['note-drafts'];
  options.versionCheck=!!v['version-check'];
  options.flow=!!v.flow;
  options.sentenceEffects=!!v['sentence-effects'];
  options.three=v.three;
  options.subject=v.subject;
  const result=analyze(source,project?'latex':v.format,options);
  options.paragraphs=!!v.paragraphs;
  if(options.paragraphs)options.paragraphSources=result.paragraphSources;
  let extra=null;
  if(v.engine!=='quick'){
    const p=new LocalProcess({engine:v.engine,cpu:v.cpu});
    try{
      const plan=prepareLocal(result,source,options);
      const inputs=localPayload(plan);
      extra=readLocal(plan,await p.score(inputs.texts,inputs.primary),v.engine);
    }finally{p.dispose();}
  }
  const blocks=inspect(result.blocks,extra,options);
  const fingerprints=await inputDigests(source,prior,data);
  const report=createReport({source,data,result,blocks,fingerprints,extra,options,version,project});
  if(v['check-batches'])report.research.batchReview=await repeatBatch(report,blocks,v.cpu);
  return report;
}
async function main(argv){
  const v=parse(argv);
  if(v.help){console.log(help);return;}
  const output=v.output&&path.resolve(v.output);
  if(output){
    try{await fs.lstat(output);throw Error('Choose an unused output name. Nothing was overwritten.');}
    catch(e){if(e.code!=='ENOENT')throw e;}
  }
  const report=await run(v);
  const bytes=v['text-report']?textReview(report):JSON.stringify(report,null,2)+'\n';
  if(output){
    await fs.writeFile(output,bytes,{encoding:'utf8',flag:'wx',mode:0o600});
    console.error('Saved Paper Lens report. Keep it private.');
  }else process.stdout.write(bytes);
}
if(require.main===module)main(process.argv.slice(2)).catch(e=>{
  console.error('Paper Lens · '+e.message);
  process.exitCode=1;
});
module.exports={parse,run,readText,main};
