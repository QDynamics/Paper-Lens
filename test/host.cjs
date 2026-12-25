'use strict';

// VS Code's --extensionTestsPath runner, for an isolated extension development host.
const vscode=require('vscode');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const pause=ms=>new Promise(resolve=>setTimeout(resolve,ms));
async function until(fn) {
  for(let i=0;i<80;i++){if(fn())return;await pause(75);}
  throw new Error('Timeout waiting for VS Code event');
}
async function test() {
  const text='\\begin{document}\n\\begin{abstract}\nIn order to test this idea, we measured the phase $x$. We used 50\\% of the data. % In order to\n\\end{abstract}\n\\end{document}';
  const doc=await vscode.workspace.openTextDocument({language:'latex',content:text});
  const ed=await vscode.window.showTextDocument(doc);
  const extension=vscode.extensions.getExtension('local-science-tools.paper-lens');
  assert.ok(extension);
  let screenshot;
  if(process.env.PAPER_LENS_EXAMPLE_IMAGE){
    const image=fs.readFileSync(process.env.PAPER_LENS_EXAMPLE_IMAGE).toString('base64');
    const {readImage}=require(path.join(extension.extensionPath,'lib','ocr.js'));
    const {parse}=require(path.join(extension.extensionPath,'lib','report.js'));
    const {score,n,counts,cards}=parse(await readImage(image));
    screenshot={score,n,counts,previews:cards.length};
    assert.ok(score!=null && n!=null && cards.length>0,'Use a complete English sidebar with a score, total and at least one card.');
    if(process.env.PAPER_LENS_EXPECTED_OCR)assert.deepEqual(screenshot,JSON.parse(process.env.PAPER_LENS_EXPECTED_OCR));
  }
  const run=cmd=>vscode.commands.executeCommand(cmd);
  const diagnostics=()=>vscode.languages.getDiagnostics(doc.uri).filter(d=>d.source==='Paper Lens');
  await run('paperLens.inline');
  await until(()=>diagnostics().length===1);
  const r=diagnostics()[0].range;
  assert.equal(doc.getText(r),'In order to');
  const actions=await vscode.commands.executeCommand('vscode.executeCodeActionProvider',doc.uri,r,'quickfix');
  const fix=actions.find(a=>a.title.startsWith('Paper Lens'));
  assert.ok(fix?.edit,'Expected quick fix');
  assert.ok(await vscode.workspace.applyEdit(fix.edit));
  assert.equal(doc.getText(),text.replace('In order to','To'));
  await until(()=>!diagnostics().length);
  await run('undo');
  await until(()=>diagnostics().length===1);
  assert.equal(doc.getText(),text);
  await run('paperLens.inline');
  await until(()=>!diagnostics().length);
  ed.selection=new vscode.Selection(0,0,0,0);
  assert.equal(await run('paperLens.detect'),true,'Detector panel should load the source and reply');
  await until(()=>vscode.window.tabGroups.activeTabGroup.activeTab?.label?.startsWith('Paper Lens'));
  await pause(1300);
  assert.equal(doc.getText(),text);
  await run('workbench.action.closeActiveEditor');
  await vscode.window.showTextDocument(doc);
  ed.selection=new vscode.Selection(2,0,2,24);
  assert.equal(await run('paperLens.science'),true,'Science panel should load the selection');
  await until(()=>vscode.window.tabGroups.activeTabGroup.activeTab?.label?.startsWith('Paper Lens'));
  assert.equal(doc.getText(),text);
  await run('workbench.action.closeActiveEditor');
  const again=await vscode.window.showTextDocument(doc);
  again.selection=new vscode.Selection(2,11,2,14);
  assert.equal(await run('paperLens.section'),true,'Section panel should confirm the abstract role and normalized length');
  await until(()=>vscode.window.tabGroups.activeTabGroup.activeTab?.label?.startsWith('Paper Lens'));
  assert.equal(doc.getText(),text);
  await run('workbench.action.closeActiveEditor');
  const outside=await vscode.window.showTextDocument(doc);
  outside.selection=new vscode.Selection(2,1,3,4);
  assert.equal(await run('paperLens.section'),false,'A selection that crosses a boundary must not open a whole file');
  assert.equal(vscode.window.activeTextEditor.document,doc);
  await run('workbench.action.revertAndCloseActiveEditor');
  const moduleAt=name=>require(path.join(extension.extensionPath,'lib',name+'.js'));
  const {sourceSelection,parseReview,saveReview}=moduleAt('editor');
  const sample=await vscode.workspace.openTextDocument({language:'markdown',content:'Prefix 🧪 Results\nA new pulse.\nIn Figure 6 the 🧪 signal falls.\nOther text.'});
  const pane=await vscode.window.showTextDocument(sample);
  for(const ending of [vscode.EndOfLine.CRLF,vscode.EndOfLine.LF]){
    await pane.edit(e=>e.setEndOfLine(ending));
    const excerpt=new vscode.Range(0,10,2,sample.lineAt(2).text.length);
    const original=sample.getText(excerpt).replace(/\r\n?/g,'\n');
    const i=original.indexOf('signal falls');
    const range=sourceSelection(vscode,sample,excerpt,original,i,i+12);
    pane.selection=range;
    pane.revealRange(range,vscode.TextEditorRevealType.InCenterIfOutsideViewport);
    assert.equal(sample.getText(range),'signal falls');
    assert.equal(sourceSelection(vscode,sample,excerpt,original+'changed',i,i+12),null);
  }
  if(process.env.PAPER_LENS_TEST_LOG){
    const target=vscode.Uri.file(path.join(path.dirname(process.env.PAPER_LENS_TEST_LOG),'review-export.json'));
    const source=sample.getText().replace(/\r\n/g,'\n');
    const result=moduleAt('manuscript').analyze(source);
    const {inputDigests,createReport}=moduleAt('audit');
    const fingerprints=await inputDigests(source);
    const data=parseReview(JSON.stringify(createReport({source,result,blocks:result.blocks,fingerprints})));
    assert.ok(data);
    await saveReview(target,data);
    assert.equal(JSON.parse(fs.readFileSync(target.fsPath,'utf8')).inputs.sha256.draft,fingerprints.draft);
    await assert.rejects(saveReview(target,data),{code:'EEXIST'});
    const textPath=vscode.Uri.file(path.join(path.dirname(process.env.PAPER_LENS_TEST_LOG),'review-export.txt'));
    await saveReview(textPath,data,'text');
    const plain=fs.readFileSync(textPath.fsPath,'utf8');
    assert.equal(plain,moduleAt('text-review').textReview(data));
    assert.ok(plain.includes(fingerprints.draft));
    await assert.rejects(saveReview(textPath,data,'text'),{code:'EEXIST'});
  }
  await run('workbench.action.revertAndCloseActiveEditor');
  const projectChecks=[];
  if(process.env.PAPER_LENS_TEST_LOG){
    const dir=path.dirname(process.env.PAPER_LENS_TEST_LOG);
    async function openPart(filename,content){
      const file=path.join(dir,filename);
      fs.writeFileSync(file,content,{flag:'wx'});
      const document=await vscode.workspace.openTextDocument(vscode.Uri.file(file));
      await vscode.window.showTextDocument(document,{preview:false});
      return document;
    }
    const sub=await openPart('trace.tex','First line.\r\n🧲 The field decays slowly.\r\n');
    const main=await openPart('main.tex','\\begin{document}\n\\section{Results}\n\\input{trace}\n\\end{document}');
    const project=await moduleAt('editor').openProject(vscode,main);
    assert.equal(project.map.files.length,2);
    const start=project.text.indexOf('field decays');
    const end=start+'field decays'.length;
    const place=project.locate(start,end);
    assert.equal(place.doc,sub);
    assert.equal(sub.getText(place.selection),'field decays');
    assert.equal(place.selection.start.line,1);
    assert.equal(place.selection.start.character,7);
    assert.equal(await run('paperLens.project'),true,'Combined source should load in the installed panel');
    await until(()=>vscode.window.tabGroups.activeTabGroup.activeTab?.label?.startsWith('Paper Lens'));
    const change=new vscode.WorkspaceEdit();
    change.insert(sub.uri,new vscode.Position(0,0),'Changed ');
    assert.ok(await vscode.workspace.applyEdit(change));
    assert.equal(project.valid(),false);
    assert.equal(project.locate(start,end),null);
    await run('workbench.action.closeActiveEditor');
    await vscode.window.showTextDocument(sub);
    await run('undo');
    await until(()=>sub.getText().startsWith('First line.'));
    assert.equal(project.valid(),false);
    assert.equal(project.locate(start,end),null);
    assert.equal((await moduleAt('editor').openProject(vscode,main)).valid(),true);
    await run('workbench.action.revertAndCloseActiveEditor');
    await vscode.window.showTextDocument(main);
    await run('workbench.action.revertAndCloseActiveEditor');
    projectChecks.push('multi-file project panel','source map with CRLF and non-BMP text','included document invalidation across edit and undo','project reload');
  }
  const componentChecks=[];
  {
    const {analyze,compactReview}=moduleAt('manuscript');
    const {createReport}=moduleAt('audit');
    const {inspect}=moduleAt('abstract-scan');
    const sample=name=>fs.readFileSync(path.join(extension.extensionPath,'examples',name),'utf8').replace(/\r\n?/g,'\n');
    function inspectInstall(name,options={}){
      const source=sample(name);
      const result=compactReview(analyze(source,'auto',options));
      const blocks=inspect(result.blocks,null,options);
      return createReport({source,result,blocks,options});
    }
    const points=inspectInstall('panels.md').science.panelMentions.entries;
    const q=points.find(p=>p.origin==='named'),t=sample('panels.md');
    assert.equal(points.length,7);
    assert.equal(t.slice(q.numberSource.start,q.numberSource.end),'Fig. 2(a)');
    assert.equal(t.slice(q.reference.start,q.reference.end),'Panel B');
    const s=inspectInstall('spacing.tex').research.windows[0].typesetting;
    assert.equal(s.punctuation,3);assert.equal(s.rejoined,true);
    const citation='One simulation [J. Appl. Phys. 17, 111 (2016)] used a fixed coupling. We tested three values.';
    const paper=analyze(citation);
    assert.equal(paper.doc.sentences.length,2);
    assert.equal(paper.doc.sentences[1].start,citation.indexOf('We tested'));
    assert.ok(paper.doc.layout.journalStops.length>0);
    componentChecks.push('installed inline journal and volume sentence boundaries');
    const prior=sample('coincidence-before.md');
    const changed=inspectInstall('coincidence.md',{prior,domain:'general'}).revisions.sameText;
    assert.equal(changed.entered,56);assert.equal(changed.items.length,3);
    const control=inspectInstall('coincidence.md',{prior,domain:'physics'}).revisions.sameText;
    assert.equal(control.entered,0);
    componentChecks.push('installed panel and caption index','installed TeX spacing and offsets',
      'installed version stability under two reference settings');
  }
  if(process.env.PAPER_LENS_LOCAL_TEST==='1'){
    const {inspect,layout}=moduleAt('abstract-scan');
    const {LocalProcess}=moduleAt('deep');
    const {analyze}=moduleAt('manuscript');
    const source=fs.readFileSync(path.join(extension.extensionPath,'examples','abstract.txt'),'utf8');
    const opts={profile:'abstract',neighborhood:true};
    const abstract=analyze(source,'auto',opts),{blocks}=abstract;
    const plan=layout(blocks,true);
    assert.equal(plan.groups.length,1);
    assert.ok(plan.texts.length>1);
    for(const engine of ['desklib','luca']){
      const local=new LocalProcess({engine});
      try{
        const extra=await local.score(plan.texts);
        const [first]=inspect(blocks,extra,opts);
        assert.equal(first.engine,engine);
        assert.equal(first.neighborhood.complete,true);
        assert.equal(first.neighborhood.rows.length,plan.texts.length-1);
        assert.ok(Number.isFinite(first.check?.threshold));
        const repeat=await local.score(plan.texts);
        assert.equal(repeat.evaluated,0);
        assert.deepEqual(repeat.rows,extra.rows);
        componentChecks.push('installed local '+engine+' on '+extra.device+' with abstract contexts and cache');
        const {prepareLocal,readLocal,measured}=moduleAt('local-sentences');
        const trial=prepareLocal(abstract,source,{...opts,sentenceEffects:true});
        assert.equal(trial.primary,plan.texts.length);
        const extended=await local.score(trial.texts,trial.primary);
        const reduced=readLocal(trial,extended,engine);
        assert.equal(extended.evaluated,8);
        assert.deepEqual(reduced.rows,extra.rows);
        const [again]=inspect(blocks,reduced,opts);
        assert.deepEqual(first,again);
        assert.equal(measured(reduced,again).evaluated,8);
        componentChecks.push('installed '+engine+' sentence comparisons with unchanged context scores');
        const introText=source+'\n\n'+source;
        const intro=analyze(introText,'auto',{profile:'introduction'});
        const flowPlan=prepareLocal(intro,introText,{flow:true});
        const flowExtra=readLocal(flowPlan,await local.score(flowPlan.texts,flowPlan.primary),engine);
        assert.ok(flowExtra.flow.some(v=>Number.isFinite(v?.raw)));
        const review=moduleAt('section-review').compareSections(inspect(intro.blocks,flowExtra,{}));
        assert.ok(review.some(r=>r.mean?.method===engine));
        componentChecks.push('installed 2.1 '+engine+' section mean and optional context scoring');
        if(engine==='desklib'){
          const {paragraphView}=moduleAt('paragraph-scan');
          const raw=fs.readFileSync(path.join(extension.extensionPath,'examples','paragraphs.md'),'utf8');
          const doc=analyze(raw);
          const batch=layout(doc.blocks,false,doc.paragraphSources);
          const scores=await local.score(batch.texts);
          const cfg={paragraphs:true,paragraphSources:doc.paragraphSources};
          assert.equal(inspect(doc.blocks,scores,cfg).length,doc.blocks.length);
          const comparison=paragraphView(batch,scores,cfg);
          assert.equal(comparison.evaluated,4);assert.equal(comparison.rows[0].sameInput,true);
          assert.equal(comparison.rows[1].pieces.length,2);
          componentChecks.push('installed whole paragraph comparison on four passages with isolated window scores');
        }
      }finally{local.dispose();}
    }
  }
  return {passed:true,screenshot,version:extension.packageJSON.version,path:extension.extensionPath,
    checks:['activation','inline diagnostic','TeX comment protection','code action','exact edit','undo','disable diagnostics','detector tab loaded and replied','science tab loaded and replied','LF and CRLF selection offsets','stale text rejection','report file save and overwrite protection','plain text checklist from the installed report module','explicit TeX section loaded with role and length','cross-boundary selection rejected',...projectChecks,...componentChecks]};
}
exports.run=async()=>{
  const report=result=>{if(process.env.PAPER_LENS_TEST_LOG)fs.writeFileSync(process.env.PAPER_LENS_TEST_LOG,JSON.stringify(result,null,2));};
  try{report(await test());}
  catch(e){report({passed:false,error:e.stack});throw e;}
};
