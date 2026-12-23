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
  await run('workbench.action.revertAndCloseActiveEditor');
  return {passed:true,screenshot,version:extension.packageJSON.version,path:extension.extensionPath,
    checks:['activation','inline diagnostic','TeX comment protection','code action','exact edit','undo','disable diagnostics','review tab loaded and replied']};
}
exports.run=async()=>{
  const report=result=>{if(process.env.PAPER_LENS_TEST_LOG)fs.writeFileSync(process.env.PAPER_LENS_TEST_LOG,JSON.stringify(result,null,2));};
  try{report(await test());}
  catch(e){report({passed:false,error:e.stack});throw e;}
};
