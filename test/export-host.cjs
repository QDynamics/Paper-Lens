'use strict';
const vscode=require('vscode');
const assert=require('node:assert/strict');
const fs=require('node:fs'),path=require('node:path'),os=require('node:os');
const base=process.env.PAPER_LENS_EXPORT_RUN;
const here=name=>path.join(base,name);
const delay=ms=>new Promise(resolve=>setTimeout(resolve,ms));
function send(name,info){
  fs.writeFileSync(here(name),JSON.stringify(info),{flag:'wx'});
}
module.exports.run=async()=>{
  assert.equal(path.dirname(base),path.resolve(os.tmpdir()));
  assert.match(path.basename(base),/^paper-lens-export-[a-f0-9]+$/);
  try{
    // Never invoke the native OS dialog in an unattended test.
    assert.equal(vscode.workspace.getConfiguration('files').get('simpleDialog.enable'),true);
    const file=here('Two clocks.md');
    const raw=fs.readFileSync(path.resolve(__dirname,'..','examples/coincidence.md'),'utf8')
      .replace(/\r?\n/g,'\r\n').replace('# Timing','# 🧪 Timing');
    fs.writeFileSync(file,raw,{flag:'wx'});
    const doc=await vscode.workspace.openTextDocument(file);
    const editor=await vscode.window.showTextDocument(doc,{preview:false});
    const version=doc.version;
    assert.equal(doc.eol,vscode.EndOfLine.CRLF);
    assert.equal(editor.selection.isEmpty,true);
    assert.equal(await vscode.commands.executeCommand('paperLens.detect'),true);
    send('ready',{version:vscode.version,extension:vscode.extensions.getExtension('local-science-tools.paper-lens').packageJSON.version});
    const until=Date.now()+80000;
    while(!fs.existsSync(here('check'))&&Date.now()<until)await delay(125);
    assert.ok(fs.existsSync(here('check')));
    assert.equal(doc.version,version);
    assert.equal(doc.isDirty,false);
    assert.equal(doc.getText(),raw);
    assert.equal(fs.readFileSync(file,'utf8'),raw);
    for(const domain of ['general','physics']){
      const data=JSON.parse(fs.readFileSync(here(domain+'.json'),'utf8'));
      assert.equal(data.settings.domain,domain);
      assert.equal(data.schema,'paper-lens-review/2');
    }
    send('done',{fileUnchanged:true,editorUnchanged:true});
  }catch(e){
    send('failure',{error:e.message.slice(0,240)});
    throw e;
  }
};
