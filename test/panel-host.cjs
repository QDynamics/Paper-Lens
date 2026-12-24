'use strict';
// Runs in the isolated VS Code test host. Only the other process can operate
// buttons on the webview. This process sees the editor through VS Code's API.
const vscode=require('vscode');
const assert=require('node:assert/strict');
const fs=require('node:fs'),path=require('node:path'),os=require('node:os');
const pause=ms=>new Promise(resolve=>setTimeout(resolve,ms));
const root=process.env.PAPER_LENS_PANEL_RUN;
function place(name){
  assert.equal(path.dirname(root),path.resolve(os.tmpdir()));
  assert.match(path.basename(root),/^paper-lens-ui-[a-zA-Z0-9-]+$/);
  return path.join(root,name);
}
function signal(name,data=true){
  fs.writeFileSync(place(name),JSON.stringify(data),{flag:'wx'});
}
async function wait(name,ready){
  const until=Date.now()+40000;
  while(Date.now()<until){
    if(ready())return;
    await pause(100);
  }
  throw Error('Editor timed out at '+name);
}
async function execute(){
  const text=fs.readFileSync(path.resolve(__dirname,'../examples/coincidence.md'),'utf8')
    .replace(/\r?\n/g,'\r\n').replace('# Timing','# 🧪 Timing');
  const file=place('Fictional paper.md');
  fs.writeFileSync(file,text,{flag:'wx'});
  const doc=await vscode.workspace.openTextDocument(file);
  assert.equal(doc.eol,vscode.EndOfLine.CRLF);
  assert.equal(doc.getText(),text);
  const ed=await vscode.window.showTextDocument(doc,{preview:false});
  const start=text.indexOf('Photon coincidence'),end=text.indexOf('\r\n\r\n## Setup');
  assert.ok(start>0&&end>start);
  const body=text.slice(start,end);
  const caret=doc.positionAt(start+9);
  ed.selection=new vscode.Selection(caret,caret);
  const first=doc.version;
  assert.equal(await vscode.commands.executeCommand('paperLens.section'),true);
  signal('loaded');
  await wait('exact source selection',()=>vscode.window.visibleTextEditors.some(editor=>
    editor.document===doc&&doc.offsetAt(editor.selection.start)===start&&doc.offsetAt(editor.selection.end)===end));
  signal('located');
  await wait('actual replacement',()=>doc.version>first);
  const replacement=body+'\r\n\r\nThe two counters share a 10 MHz clock.';
  assert.equal(doc.version,first+1);
  assert.ok(doc.isDirty);
  assert.equal(doc.getText(),text.slice(0,start)+replacement+text.slice(end));
  assert.equal(fs.readFileSync(file,'utf8'),text);
  signal('applied');
  await wait('panel acknowledgement',()=>fs.existsSync(place('undo-now')));
  const other=vscode.window.visibleTextEditors.find(editor=>editor.document===doc);
  assert.ok(other);
  await vscode.window.showTextDocument(doc,{viewColumn:other.viewColumn,preview:false});
  await vscode.commands.executeCommand('undo');
  await wait('undo',()=>doc.version>first+1);
  assert.equal(doc.getText(),text);
  signal('undone');
  await wait('stale controls',()=>fs.existsSync(place('blocked')));
  assert.equal(doc.getText(),text);
  assert.equal(fs.readFileSync(file,'utf8'),text);
  signal('passed',{version:vscode.version,extension:vscode.extensions.getExtension('local-science-tools.paper-lens').packageJSON.version,
    selection:[start,end],lineEnding:'CRLF',bodyLength:body.length,
    editor:['section role acknowledgement','selected exact source range with non-BMP prefix',
      'one WorkspaceEdit on section body','two new CRLF lines','unchanged disk file','editor undo to exact original','stale draft did not alter file']});
  await wait('runner receipt',()=>fs.existsSync(place('finish')));
}
module.exports.run=async()=>{
  try{await execute();}
  catch(error){
    signal('failed',{message:String(error.message).slice(0,280),file:error.stack.split('\n').find(l=>l.includes('panel-host.cjs'))});
    throw error;
  }
};
