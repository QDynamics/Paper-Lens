'use strict';
// The only document opened is a new fictional file in this test's temp profile.
const vscode=require('vscode');
const assert=require('node:assert/strict');
const fs=require('node:fs'),path=require('node:path'),os=require('node:os');
const dir=process.env.PAPER_LENS_DRAFT_RUN;
const here=name=>path.join(dir,name);
const send=(name,v=true)=>fs.writeFileSync(here(name),JSON.stringify(v),{flag:'wx'});
async function wait(name,until){
  const end=Date.now()+80000;
  while(Date.now()<end){
    if(until())return;
    await new Promise(resolve=>setTimeout(resolve,110));
  }
  throw Error('Host timeout at '+name);
}
module.exports.run=async()=>{
  assert.equal(path.dirname(dir),path.resolve(os.tmpdir()));
  assert.match(path.basename(dir),/^paper-lens-drafts-[a-f0-9]+$/);
  try{
    assert.equal(vscode.workspace.getConfiguration('files').get('simpleDialog.enable'),true);
    assert.equal(vscode.workspace.getConfiguration('files').get('autoSave'),'off');
    const file=here('Selected paper.md');
    const body=fs.readFileSync(path.resolve(__dirname,'../examples/draft-c.txt'),'utf8').trim().replace(/\r?\n/g,'\r\n');
    const prefix='# Two pulse sequences\r\n\r\nExcerpt 🧪 ',selection='\ufeff🔍\r\n'+body;
    const raw=prefix+selection+'\r\n\r\nAfter the chosen section.';
    fs.writeFileSync(file,raw,{flag:'wx'});
    const doc=await vscode.workspace.openTextDocument(file);
    assert.equal(doc.getText(),raw);
    assert.equal(doc.eol,vscode.EndOfLine.CRLF);
    const ed=await vscode.window.showTextDocument(doc,{preview:false});
    ed.selection=new vscode.Selection(doc.positionAt(prefix.length),doc.positionAt(prefix.length+selection.length));
    assert.equal(doc.getText(ed.selection),selection);
    const version=doc.version;
    const plugin=vscode.extensions.getExtension('local-science-tools.paper-lens');
    assert.equal(plugin.packageJSON.contributes.commands.find(x=>x.command==='paperLens.drafts').title,
      'Compare Two or Three Drafts');
    assert.equal(await vscode.commands.executeCommand('paperLens.drafts'),true);
    send('ready',{version:vscode.version,extension:plugin.packageJSON.version});
    const at=(a,b)=>vscode.window.visibleTextEditors.some(e=>e.document===doc&&
      doc.offsetAt(e.selection.start)===a&&doc.offsetAt(e.selection.end)===b);
    const start=raw.indexOf('The visibility'),second=start+4;
    assert.equal(raw.slice(second,second+10),'visibility');
    await wait('first word',()=>at(start,start+3));
    send('first');
    await wait('second word',()=>at(second,second+10));
    assert.equal(doc.getText(),raw);
    assert.ok(!doc.isDirty);
    assert.equal(doc.version,version);
    send('second');
    const first=raw.indexOf('We varied');
    assert.ok(first>prefix.length);
    await wait('first word from a two-version comparison',()=>at(first,first+2));
    assert.equal(doc.getText(),raw);
    assert.equal(doc.version,version);
    send('third');
    await wait('signal for outside edit',()=>fs.existsSync(here('change')));
    const edit=new vscode.WorkspaceEdit();
    edit.insert(doc.uri,doc.positionAt(0),'External edit. ');
    assert.ok(await vscode.workspace.applyEdit(edit));
    assert.equal(doc.getText(),'External edit. '+raw);
    send('changed');
    await wait('stale and replacement report',()=>fs.existsSync(here('finish')));
    assert.equal(doc.version,version+1);
    assert.equal(doc.getText(),'External edit. '+raw);
    assert.equal(fs.readFileSync(file,'utf8'),raw);
    // Undo only the test's own insertion. No save and no user clipboard operation.
    const visible=vscode.window.visibleTextEditors.find(e=>e.document===doc);
    assert.ok(visible);
    await vscode.window.showTextDocument(doc,{viewColumn:visible.viewColumn,preview:false});
    await vscode.commands.executeCommand('undo');
    await wait('undo',()=>doc.getText()===raw);
    assert.equal(fs.readFileSync(file,'utf8'),raw);
    send('done',{ranges:[[start,start+3],[second,second+10]],twoDraftJump:[first,first+2],eol:'CRLF',selectionStart:prefix.length,
      exact:true,readonly:true,externalEditUndone:true,fileUnchanged:true});
  }catch(e){
    send('failure',{error:e.message.slice(0,240),at:e.stack.split('\n').find(x=>x.includes('draft-host.cjs'))});
    throw e;
  }
};
