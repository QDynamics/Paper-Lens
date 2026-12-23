'use strict';

// Document race and range tests with a small in-memory VS Code facade.
const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const path=require('node:path');
const actual=require('../lib/review');
const root=path.join(__dirname,'..');

function panel(text,selection={isEmpty:true}){
  const commands={}, sent=[], listeners=[];
  class Range {constructor(start,end){this.start=start;this.end=end;}}
  class WorkspaceEdit {replace(uri,range,content){Object.assign(this,{uri,range,content});}}
  const doc={version:1,languageId:'latex',fileName:'paper.tex',uri:'file:///paper.tex',eol:2,
    getText:r=>r?text.slice(r.start,r.end):text,positionAt:n=>n,offsetAt:n=>n};
  const disposable={dispose(){}};
  let receive,dispose;
  const view={
    onDidDispose:f=>{dispose=f;return disposable;},
    webview:{postMessage:async m=>{sent.push(m);return true;},onDidReceiveMessage:f=>{receive=f;return disposable;}}
  };
  const api={
    commands:{registerCommand:(name,f)=>{commands[name]=f;return disposable;}},
    ViewColumn:{Active:-1},Range,WorkspaceEdit,EndOfLine:{CRLF:2},CodeActionKind:{QuickFix:1},
    window:{activeTextEditor:{document:doc,selection},createWebviewPanel:()=>view},
    languages:{createDiagnosticCollection:()=>disposable,registerCodeActionsProvider:()=>disposable},
    workspace:{
      onDidChangeTextDocument:f=>{listeners.push(f);return disposable;},
      onDidCloseTextDocument:()=>disposable,
      applyEdit:async e=>{
        text=text.slice(0,e.range.start)+e.content+text.slice(e.range.end);
        doc.version++;
        for(const fn of listeners)fn({document:doc,contentChanges:[e]});
        return true;
      }
    }
  };
  const sandbox={module:{},process:{platform:'win32'},setTimeout,clearTimeout,AbortController,require:p=>p==='vscode'?api:p==='./lib/review'?actual:p.startsWith('./lib/')?require(path.resolve(root,p)):require(p)};
  vm.runInNewContext(fs.readFileSync(path.join(root,'extension.js'),'utf8'),sandbox);
  sandbox.module.exports.activate({subscriptions:[],extensionPath:root});
  const init=commands['paperLens.review']();
  return {sent,doc,dispose,receive,init,external:()=>api.workspace.applyEdit({range:new Range(0,0),content:'% independent change\r\n'})};
}

test('the webview defaults to the full file, supports repeated edits and preserves CRLF',async t=>{
  const source='\\begin{abstract}\r\nTest.\r\nSecond line.\r\n\\end{abstract}\r\nResults. 🔬';
  const ui=panel(source);t.after(ui.dispose);
  await ui.receive({action:'ready'});
  let original=ui.sent[0].text;
  assert.equal(original,source.replaceAll('\r\n','\n'));
  await ui.receive({action:'loaded',length:original.length});assert.equal(await ui.init,true);
  for(const words of ['Test.\nNew.\nWith emoji 🔬.','Tested.']) {
    const text=source.replaceAll('\r\n','\n').replace('Test.\nSecond line.',words);
    await ui.receive({action:'apply',original,text});
    assert.equal(ui.sent.at(-1).action,'applied');
    assert.equal(ui.doc.getText(),text.replaceAll('\n','\r\n'));
    original=text;
  }
});
test('selection takes priority and a changed document blocks stale writes',async t=>{
  const ui=panel('ABC \\begin{abstract}Text.\\end{abstract}',{start:0,end:3,isEmpty:false});t.after(ui.dispose);
  await ui.receive({action:'ready'});assert.equal(ui.sent[0].text,'ABC');
  await ui.external();
  const newer=ui.doc.getText();
  assert.equal(ui.sent.at(-1).action,'stale');
  await ui.receive({action:'apply',original:'ABC',text:'XYZ'});
  assert.equal(ui.sent.at(-1).action,'stale');
  assert.equal(ui.doc.getText(),newer);
});
