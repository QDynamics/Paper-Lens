'use strict';
const fs=require('node:fs/promises');
const path=require('node:path');
const {assemble,stamp,sources}=require('./project');
const {createHash}=require('node:crypto');
const {textReview}=require('./text-review');

// The webview uses LF and indexes the selected excerpt. VS Code Positions
// count UTF-16 columns in the full document, including partial first lines.
function sourceSelection(vscode,doc,range,original,from,to){
  if(!Number.isSafeInteger(from)||!Number.isSafeInteger(to)||from<0||to<=from||to>original.length)return null;
  const raw=doc.getText(range);
  if(raw.replace(/\r\n?/g,'\n')!==original)return null;
  const base=doc.offsetAt(range.start);
  let i=0,offset=0,a,b;
  while(i<=to){
    if(i===from)a=offset;
    if(i===to){b=offset;break;}
    if(raw[offset]==='\r'&&raw[offset+1]==='\n')offset++;
    offset++;i++;
  }
  return new vscode.Selection(doc.positionAt(base+a),doc.positionAt(base+b));
}
function parseReview(json){
  if(typeof json!=='string'||json.length>16_000_000)return null;
  let payload;
  try{payload=JSON.parse(json);}catch{return null;}
  if(payload?.schema!=='paper-lens-review/2'||!/^[0-9a-f]{64}$/.test(payload.inputs?.sha256?.draft)||
    !Array.isArray(payload?.research?.windows)||!Array.isArray(payload?.science?.findings))return null;
  return payload;
}
async function saveReview(target,payload,format='json'){
  if(format!=='json'&&format!=='text')throw Error('Unknown review format.');
  const plain=format==='text';
  if(target?.scheme!=='file'||!path.isAbsolute(target.fsPath)||path.extname(target.fsPath).toLowerCase()!==(plain?'.txt':'.json'))
    throw Error(plain?'Choose a new text file on this device.':'Choose a new JSON file on this device.');
  await fs.writeFile(target.fsPath,plain?textReview(payload):JSON.stringify(payload,null,2)+'\n',{encoding:'utf8',flag:'wx',mode:0o600});
}
async function openProject(vscode,root){
  if(root.uri.scheme!=='file'||!/\.(?:tex|ltx)$/i.test(root.fileName))
    throw Error('Select the main local LaTeX source first.');
  const folder=path.dirname(root.fileName);
  const docs=new Map();
  for(const doc of vscode.workspace.textDocuments){
    if(doc.uri.scheme!=='file'||doc.isClosed||!/\.(?:tex|ltx)$/i.test(doc.fileName))continue;
    const rel=path.relative(folder,doc.fileName).split(path.sep).join('/');
    if(!/^(?:\.\.(?:\/|$)|[a-z]:|\/)/i.test(rel))docs.set(rel,doc);
  }
  const joined=assemble([...docs].map(([name,doc])=>({name,version:doc.version,read:()=>doc.getText()})),path.basename(root.fileName));
  if(joined.map.files.length<2)throw Error('Open the main file and any included parts in VS Code. Choose AI Detector for a single file.');
  const map=await stamp(joined,s=>createHash('sha256').update(s).digest('hex'));
  const files=map.files.map(f=>docs.get(f.name));
  const valid=()=>files.every((doc,id)=>!doc.isClosed&&doc.version===map.files[id].version);
  if(!valid())throw Error('The project changed during loading. Please reopen it.');
  function locate(from,to){
    if(!valid()||to>joined.text.length)return null;
    const first=sources(map,from,to)[0];
    if(!first)return null;
    const doc=files[first.file];
    const full=new vscode.Range(doc.positionAt(0),doc.positionAt(doc.getText().length));
    const selection=sourceSelection(vscode,doc,full,joined.originals[first.file],first.start,first.end);
    return selection?{doc,selection}:null;
  }
  return {map,text:joined.text,files,valid,locate};
}
module.exports={sourceSelection,parseReview,saveReview,openProject};
