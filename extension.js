'use strict';

const vscode=require('vscode');
const fs=require('node:fs');
const path=require('node:path');
const {review}=require('./lib/review');
const {batches}=require('./lib/detect');
const {LocalProcess}=require('./lib/deep');
const {sourceSelection,parseReview,saveReview,openProject}=require('./lib/editor');

const normal=s=>s.replace(/\r\n?/g,'\n');
function format(doc) {
  return /^(latex|tex)$/.test(doc.languageId) || /\.(tex|ltx)$/i.test(doc.fileName) ? 'latex' : 'auto';
}
function active() {
  const ed=vscode.window.activeTextEditor;
  if (!ed) vscode.window.showInformationMessage('Open a text document to review it with Paper Lens.');
  return ed;
}
function rangeFor(ed) {
  if (!ed.selection.isEmpty) return new vscode.Range(ed.selection.start,ed.selection.end);
  const doc=ed.document, source=doc.getText();
  return new vscode.Range(doc.positionAt(0),doc.positionAt(source.length));
}
function activate(ctx) {
  const checks=vscode.languages.createDiagnosticCollection('paper-lens');
  const docs=new Map();
  const keep=(...ds)=>ctx.subscriptions.push(...ds);
  function inspect(doc) {
    const state=docs.get(doc);
    if(!state || doc.isClosed)return;
    clearTimeout(state.timer);
    const data=review(doc.getText(),format(doc));
    state.version=doc.version;
    state.fixes=new Map();
    const findings=data.notes.map(n=>{
      const range=new vscode.Range(doc.positionAt(n.start),doc.positionAt(n.end));
      const d=new vscode.Diagnostic(range,n.title+'. '+n.reason,vscode.DiagnosticSeverity.Information);
      d.source='Paper Lens';
      d.code=n.kind;
      if(n.fix)state.fixes.set(d,n);
      return d;
    });
    checks.set(doc.uri,findings);
    return findings.length;
  }
  function end(doc) {
    if(!docs.has(doc))return;
    clearTimeout(docs.get(doc).timer);
    checks.delete(doc.uri);
    docs.delete(doc);
  }
  function toggle() {
    const ed=active();
    if(!ed)return;
    const doc=ed.document;
    if(docs.has(doc)){
      end(doc);
      vscode.window.setStatusBarMessage('Paper Lens • Inline suggestions off',3500);
      return;
    }
    docs.set(doc,{});
    const n=inspect(doc);
    vscode.window.setStatusBarMessage('Paper Lens • '+n+' suggestions • Ctrl+. for available edits',5000);
  }
  const provider={
    provideCodeActions(doc,range) {
      const state=docs.get(doc);
      if(!state || doc.version!==state.version)return [];
      const actions=[];
      for(const [d,n] of state.fixes) {
        if(!range.intersection(d.range) || doc.getText(d.range)!==n.quote) continue;
        const a=new vscode.CodeAction('Paper Lens — Replace with “'+n.fix+'”',vscode.CodeActionKind.QuickFix);
        a.edit=new vscode.WorkspaceEdit();
        a.edit.replace(doc.uri,d.range,n.fix);
        a.diagnostics=[d];
        actions.push(a);
      }
      return actions;
    }
  };
  keep(checks,
    vscode.commands.registerCommand('paperLens.inline',toggle),
    vscode.languages.registerCodeActionsProvider('*',provider,{providedCodeActionKinds:[vscode.CodeActionKind.QuickFix]}),
    vscode.workspace.onDidChangeTextDocument(({document:doc,contentChanges})=>{
      if(!docs.has(doc) || !contentChanges.length) return;
      const state=docs.get(doc);
      clearTimeout(state.timer);
      state.timer=setTimeout(()=>inspect(doc),420);
    }),
    vscode.workspace.onDidCloseTextDocument(end),
    {dispose(){for(const state of docs.values())clearTimeout(state.timer);docs.clear();}}
  );

  let running=null;
  async function disconnect(){
    if(running)return vscode.window.showInformationMessage('Cancel the current Grammarly check first.');
    const {secretName}=require('./lib/grammarly');
    await ctx.secrets.delete(secretName);
    vscode.window.showInformationMessage('Paper Lens removed the saved Grammarly credentials from VS Code.');
  }
  keep(vscode.commands.registerCommand('paperLens.disconnect',disconnect),{dispose(){running?.abort();}});
  async function openReview(view,combine=false,bySection=false) {
    const ed=active();
    if(!ed)return;
    const doc=ed.document;
    let project=null,section=null;
    if(bySection){
      const selection=ed.selection,revision=doc.version;
      if(ed.selections.length!==1){
        vscode.window.showInformationMessage('Paper Lens · Use a single cursor inside the section to check.');
        return false;
      }
      try{
        section=await require('./lib/section-selection').findSection(doc.getText(),format(doc),
          doc.offsetAt(selection.start),doc.offsetAt(selection.end));
      }catch{
        vscode.window.showWarningMessage('Paper Lens · Could not isolate this section. Select the passage and open AI Detector.');
        return false;
      }
      if(doc.isClosed||doc.version!==revision||vscode.window.activeTextEditor!==ed||
          ed.selections.length!==1||!ed.selection.isEqual(selection)){
        vscode.window.showInformationMessage('Paper Lens · Source or cursor changed. Run Check Current Section again.');
        return false;
      }
      if(!section){
        vscode.window.showInformationMessage('Paper Lens · Place the cursor in one labelled Abstract, Introduction, Results or Discussion section. For other passages, select the text and open AI Detector.');
        return false;
      }
    }
    if(combine){
      try{project=await openProject(vscode,doc);}
      catch(error){
        vscode.window.showWarningMessage('Paper Lens · '+error.message);
        return false;
      }
    }
    let range=section?new vscode.Range(doc.positionAt(section.start),doc.positionAt(section.end)):rangeFor(ed);
    let version=doc.version, original=project?.text??normal(doc.getText(range));
    const filename=path.basename(doc.fileName);
    const name=filename+(project?' · '+project.files.length+' open files':section?' · '+section.profile+' · lines '+(range.start.line+1)+'–'+(range.end.line+1):!ed.selection.isEmpty?' · Selection':' · Full file');
    const panel=vscode.window.createWebviewPanel('paperLens.review','Paper Lens · '+filename,
      vscode.ViewColumn.Active,{enableScripts:true,retainContextWhenHidden:true,localResourceRoots:[]});
    keep(panel);
    const post=(action,extra={})=>panel.webview.postMessage({action,...extra});
    let finish;
    const loaded=new Promise(resolve=>{finish=resolve;});
    const timeout=setTimeout(()=>{
      finish(false);
      vscode.window.showWarningMessage('Paper Lens did not finish loading. Reopen the review or use Toggle Inline Suggestions.');
    },15000);
    let pending=false, expired=false, checking=null,closed=false,reading=false;
    let deep=new LocalProcess();
    let scoring=null;
    async function scoreLocal(msg){
      if(expired||closed||!Number.isSafeInteger(msg.id))return;
      if(scoring!==null)return post('localError',{id:msg.id,error:'Wait for the current check or cancel it.'});
      scoring=msg.id;
      try{
        if(!['luca','desklib'].includes(msg.engine))throw Error('Choose a supported local detector.');
        if(msg.engine!==deep.engine){
          deep.dispose();
          deep=new LocalProcess({engine:msg.engine});
        }
        const result=await deep.score(msg.texts,msg.primary);
        if(scoring===msg.id&&!closed&&!expired)await post('localResult',{id:msg.id,result});
      }catch(error){
        if(scoring===msg.id&&!closed&&!expired)await post('localError',{id:msg.id,error:error.message});
      }finally{if(scoring===msg.id)scoring=null;}
    }
    async function checkGrammarly(msg){
      const {id,text}=msg;
      const status=message=>!closed && post('checkStatus',{id,message});
      const fail=message=>!closed && post('checkFailed',{id,message});
      if(project)return fail('Combined source stays local. Open a single document to use the connector.');
      if(section)return fail('Current Section stays local. Use AI Detector on an explicit selection to use the connector.');
      if(running)return fail('Another Grammarly check is in progress.');
      if(typeof text!=='string'||!text.trim())return fail('Enter a passage before sending.');
      const count=batches(text).length;
      const controller=new AbortController();
      running=checking=controller;
      try{
        const action='Send for detection';
        const answer=await vscode.window.showInformationMessage(
          'Send the current Paper Lens draft to Grammarly?',
          {modal:true,detail:name+' · '+text.length.toLocaleString()+' characters · '+count+' detector request'+(count===1?'':'s')+
            '. This includes all source text in the panel, including comments and LaTeX. Grammarly may use submitted content for training depending on your account settings. Account limits apply. The connector asks for Grammarly MCP access. Paper Lens calls only the AI detector.'},action);
        if(answer!==action||controller.signal.aborted||closed)return fail('Cancelled. No text sent.');
        const {check}=require('./lib/grammarly');
        const results=await check(text,{
          store:ctx.secrets,signal:controller.signal,progress:status,
          open:url=>vscode.env.openExternal(vscode.Uri.parse(url,true))
        });
        if(!closed)await post('checkResult',{id,results});
      }catch(e){
        const message=e instanceof require('./lib/grammarly').Problem?e.message:'Grammarly could not complete this check.';
        await fail(message);
      }finally{running=checking=null;}
    }
    function stale(){
      expired=true;
      scoring=null;
      deep.dispose();
      return post('stale');
    }
    const subscriptions=[
      vscode.workspace.onDidChangeTextDocument(e=>{
        if(project&&project.files.includes(e.document)&&!project.valid())return stale();
        if(!pending && e.document===doc && e.contentChanges.length && doc.version!==version)stale();
      }),
      vscode.workspace.onDidCloseTextDocument(d=>{if(d===doc||project?.files.includes(d))stale();}),
      panel.webview.onDidReceiveMessage(async msg=>{
        if(!msg || typeof msg!=='object')return;
        if(msg.action==='saveReview'){
          if(closed||expired)return;
          const plain=msg.format==='text';
          try{
            const report=parseReview(msg.json);
            if(!report)return;
            const target=await vscode.window.showSaveDialog({title:'Save private Paper Lens review',filters:plain?{'Plain text':['txt']}:{'JSON report':['json']},
              saveLabel:'Save report'});
            if(!target||closed||expired)return;
            await saveReview(target,report,plain?'text':'json');
            vscode.window.showInformationMessage('Saved the review report. Keep it private.');
          }catch{
            vscode.window.showWarningMessage('Could not save this report. Choose an unused local '+(plain?'text':'JSON')+' filename.');
          }
          return;
        }
        if(msg.action==='scoreLocal')return scoreLocal(msg);
        if(msg.action==='cancelLocal'){
          if(scoring===msg.id||msg.reset){scoring=null;deep.dispose();}
          return;
        }
        if(msg.action==='revealSource'){
          if(project){
            if(expired||closed||!project.valid())return stale();
            const place=project.locate(msg.from,msg.to);
            if(!place)return;
            const pane=await vscode.window.showTextDocument(place.doc,{viewColumn:vscode.ViewColumn.Beside,preserveFocus:true,preview:false});
            if(!project.valid())return stale();
            pane.selection=place.selection;
            pane.revealRange(place.selection,vscode.TextEditorRevealType.InCenterIfOutsideViewport);
            return;
          }
          if(expired||closed||doc.isClosed||doc.version!==version||normal(doc.getText(range))!==original)return stale();
          const {from,to}=msg;
          const target=sourceSelection(vscode,doc,range,original,from,to);
          if(!target)return;
          const editor=await vscode.window.showTextDocument(doc,{viewColumn:vscode.ViewColumn.Beside,preserveFocus:true,preview:false});
          if(!expired&&doc.version===version){
            editor.selection=target;
            editor.revealRange(target,vscode.TextEditorRevealType.InCenterIfOutsideViewport);
          }
          return;
        }
        if(msg.action==='openDetector'){
          return vscode.env.openExternal(vscode.Uri.parse('https://www.grammarly.com/ai-detector'));
        }
        if(msg.action==='readImage'){
          if(reading)return post('imageReport',{id:msg.id,error:'Wait for the first image to finish.'});
          reading=true;
          try{
            const text=await require('./lib/ocr').readImage(msg.data);
            if(!closed)await post('imageReport',{id:msg.id,text});
          }catch(e){
            if(!closed)await post('imageReport',{id:msg.id,error:e.message});
          }finally{reading=false;}
          return;
        }
        if(msg.action==='check')return checkGrammarly(msg);
        if(msg.action==='cancelCheck'){checking?.abort();return;}
        if(msg.action==='disconnect')return disconnect();
        if(msg.action==='ready'){
          await post('open',{text:original,name,format:section?.format||format(doc),ocr:process.platform==='win32',view,
            project:project?.map,section:section?.profile});
          if(expired)await stale();
          return;
        }
        if(msg.action==='loaded'){
          clearTimeout(timeout);
          finish(msg.length===original.length&&(!section||msg.profile===section.profile));
          return;
        }
        if(typeof msg.text!=='string')return;
        if(msg.action==='copy'){
          await vscode.env.clipboard.writeText(msg.text);
          return post('copied');
        }
        if(msg.action!=='apply'||pending||project)return;
        if(expired || doc.isClosed || version!==doc.version || original!==msg.original || normal(doc.getText(range))!==original) return stale();
        const replacement=doc.eol===vscode.EndOfLine.CRLF?normal(msg.text).replace(/\n/g,'\r\n'):normal(msg.text);
        const start=doc.offsetAt(range.start);
        pending=true;
        try {
          const edit=new vscode.WorkspaceEdit();
          edit.replace(doc.uri,range,replacement);
          if(!await vscode.workspace.applyEdit(edit))return post('failed');
          if(doc.isClosed || doc.version!==version+1)return stale();
          const updated=new vscode.Range(doc.positionAt(start),doc.positionAt(start+replacement.length));
          if(doc.getText(updated)!==replacement)return stale();
          range=updated;
          original=normal(replacement);
          version=doc.version;
          return post('applied',{text:original});
        } catch {
          return post('failed');
        } finally { pending=false; }
      })
    ];
    panel.onDidDispose(()=>{closed=true;deep.dispose();checking?.abort();clearTimeout(timeout);finish(false);for(const d of subscriptions)d.dispose();});
    // Never embed manuscript text in executable HTML.
    panel.webview.html=fs.readFileSync(path.join(ctx.extensionPath,'dist','Paper Lens.html'),'utf8');
    return loaded;
  }
  keep(vscode.commands.registerCommand('paperLens.review',()=>openReview('review')),
       vscode.commands.registerCommand('paperLens.drafts',()=>{
         const ed=active();
         if(!ed)return false;
         return require('./scripts/draft-panel.cjs').open(vscode,ctx,ed,rangeFor(ed),format(ed.document)==='latex');
       }),
       vscode.commands.registerCommand('paperLens.project',()=>openReview('science',true)),
       vscode.commands.registerCommand('paperLens.section',()=>openReview('detector',false,true)),
       vscode.commands.registerCommand('paperLens.science',()=>openReview('science')),
       vscode.commands.registerCommand('paperLens.detect',()=>openReview('detector')));
}

module.exports={activate};
