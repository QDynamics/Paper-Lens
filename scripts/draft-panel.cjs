'use strict';
// Read-only bridge. Draft paths are accepted only from a local VS Code picker.
// The active document (or selection) crosses the boundary as a message, never HTML.
const path=require('node:path');
const fs=require('node:fs/promises');
const {sourceSelection}=require('../lib/editor');
const {checkTable}=require('./change-csv.cjs');
const maxDraft=2_000_000;
const maxReport=32_000_000;
const header='start_utf16,end_utf16,first_word,after_word,paragraph,match_length,word_match,window_id,engine,status,raw,cutoff,reference,budget';
const methods=new Set(['','contrast','rank','edits','cross','combined','shift','luca','desklib']);
const states=new Set(['no-window','unsupported-language','no-reference','clipped','at-or-below','above']);
const index=s=>/^(?:0|[1-9][0-9]{0,6})$/.test(s);
const decimal=s=>s===''||(/^-?\d+(?:\.\d+)?(?:e[+-]?\d+)?$/.test(s)&&Number.isFinite(Number(s)));
function isTable(value){
  if(checkTable(value))return true;
  if(typeof value!=='string'||value.length>19000000||!value.startsWith(header+'\r\n')||!value.endsWith('\r\n'))return false;
  const rows=value.slice(header.length+2,-2).split('\r\n');
  if(rows.length>100000)return false;
  let word=0,last=0;
  for(const row of rows){
    const v=row.split(',');
    if(v.length!==14||!v.slice(0,5).every(index)||Number(v[0])<last||Number(v[1])<=Number(v[0])||
       Number(v[1])>maxDraft||Number(v[2])!==word||Number(v[3])<=word||Number(v[3])>100000||
       !['6','10','18'].includes(v[5])||!['A_only','B_only','both','neither'].includes(v[6])||
       (v[7]!==''&&!index(v[7]))||!methods.has(v[8])||!states.has(v[9])||
       !decimal(v[10])||!decimal(v[11])||!['physics','general'].includes(v[12])||
       !['p05','p01'].includes(v[13]))return false;
    last=Number(v[1]);word=Number(v[3]);
  }
  return word>0;
}

async function readFile(uri,report){
  if(uri?.scheme!=='file'||!path.isAbsolute(uri.fsPath)||uri.authority)throw Error('Select a local file.');
  const limit=report?maxReport:maxDraft;
  const f=await fs.open(uri.fsPath,'r');
  try{
    const stat=await f.stat();
    if(!stat.isFile()||stat.size>limit)throw Error('Invalid file.');
    // Refuse a file changed during the read. Limit allocation to the original size.
    const data=Buffer.alloc(stat.size);
    let got=0;
    while(got<stat.size){
      const r=await f.read(data,got,stat.size-got,got);
      if(!r.bytesRead)throw Error('File changed.');
      got+=r.bytesRead;
    }
    const now=await f.stat();
    if(now.size!==stat.size||now.mtimeMs!==stat.mtimeMs)throw Error('File changed.');
    const text=new TextDecoder('utf-8',{fatal:true}).decode(data);
    if(!text.trim()||text.includes('\0'))throw Error('Invalid text.');
    return text;
  }finally{await f.close();}
}
async function open(vscode,ctx,ed,range,tex){
  if(!ed)return false;
  const doc=ed.document,version=doc.version;
  if(ed.selections.length!==1){
    vscode.window.showInformationMessage('Paper Lens · Use a single selection or cursor for the current draft.');
    return false;
  }
  let original=doc.getText(range).replace(/\r\n?/g,'\n');
  const bom=original.startsWith('\ufeff')?1:0;
  if(!original.trim()||original.includes('\0')||Buffer.byteLength(original)>maxDraft){
    vscode.window.showInformationMessage('Paper Lens · Select a nonempty passage of up to 2 MB for draft C.');
    return false;
  }
  const html=await fs.readFile(path.join(ctx.extensionPath,'docs','Drafts.html'),'utf8');
  if(doc.isClosed||doc.version!==version||vscode.window.activeTextEditor!==ed){
    vscode.window.showInformationMessage('Paper Lens · The document changed. Open the comparison again.');
    return false;
  }
  const panel=vscode.window.createWebviewPanel('paperLens.drafts','Paper Lens · Compare drafts',
    vscode.ViewColumn.Active,{enableScripts:true,retainContextWhenHidden:true,localResourceRoots:[]});
  ctx.subscriptions.push(panel);
  let closed=false,expired=false,sent=false,picking=false,latest=0;
  const post=(action,fields={})=>closed?false:panel.webview.postMessage({action,...fields});
  let finish;
  const loaded=new Promise(resolve=>{finish=resolve;});
  const timer=setTimeout(()=>{
    finish(false);
    if(!closed)vscode.window.showWarningMessage('Paper Lens · Could not open the draft comparison. Try reopening it.');
  },15000);
  function stale(){
    if(!expired&&original!==null&&!closed){expired=true;return post('stale');}
  }
  const valid=()=>!closed&&!expired&&original!==null&&!doc.isClosed&&doc.version===version;
  async function pick(msg){
    const {id,key}=msg;
    if(picking||!Number.isSafeInteger(id)||id<=latest||!['a','b','c','report','priorReport'].includes(key))return;
    latest=id;picking=true;
    const report=key==='report'||key==='priorReport';
    try{
      const files=await vscode.window.showOpenDialog({
        title:report?'Open the Paper Lens report for '+(key==='report'?'C':'A'):'Open draft '+key.toUpperCase(),
        canSelectMany:false,canSelectFiles:true,canSelectFolders:false,
        filters:report?{'Paper Lens report':['json']}:{'UTF-8 manuscript':['md','tex','ltx','txt','qmd','markdown']}
      });
      if(closed||latest!==id)return;
      if(!files?.length){await post('dismiss',{id});return;}
      const text=await readFile(files[0],report);
      if(!closed&&latest===id)await post('file',{key,id,text});
    }catch{if(!closed&&latest===id)await post('cancel',{id});}
    finally{picking=false;}
  }
  const subs=[
    vscode.workspace.onDidChangeTextDocument(e=>{if(e.document===doc&&doc.version!==version)stale();}),
    vscode.workspace.onDidCloseTextDocument(d=>{if(d===doc)stale();}),
    panel.webview.onDidReceiveMessage(async msg=>{
      if(!msg||typeof msg!=='object'||closed)return;
      if(msg.action==='ready'){
        if(sent||original===null)return;
        sent=true;
        await post('init',{text:original.slice(bom),tex});
        if(!valid())await post('stale');
      }else if(!sent)return;
      else if(msg.action==='loaded'){
        clearTimeout(timer);
        finish(original!==null&&msg.characters===original.length-bom);
      }else if(msg.action==='forget'){
        original=null;
      }else if(msg.action==='pick')return pick(msg);
      else if(msg.action==='jump'){
        if(!valid())return stale();
        const {start,end}=msg;
        if(!Number.isSafeInteger(start)||!Number.isSafeInteger(end)||start<0)return;
        const target=sourceSelection(vscode,doc,range,original,start+bom,end+bom);
        if(!target)return;
        try{
          const visible=vscode.window.visibleTextEditors.find(e=>e.document===doc);
          const editor=visible||await vscode.window.showTextDocument(doc,{
            viewColumn:vscode.ViewColumn.Beside,preserveFocus:true,preview:false});
          if(!valid())return stale();
          editor.selection=target;
          editor.revealRange(target,vscode.TextEditorRevealType.InCenterIfOutsideViewport);
        }catch{return stale();}
      }else if(msg.action==='copy'){
        if(!isTable(msg.content))return post('copyError');
        try{await vscode.env.clipboard.writeText(msg.content);return post('copied');}
        catch{return post('copyError');}
      }
    })
  ];
  panel.onDidDispose(()=>{
    closed=true;original=null;
    clearTimeout(timer);finish(false);
    for(const s of subs)s.dispose();
  });
  panel.webview.html=html;
  return loaded;
}
module.exports={open,isTable,readFile};
