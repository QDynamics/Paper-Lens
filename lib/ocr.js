'use strict';
const {execFile}=require('node:child_process');
const path=require('node:path');
const {fromRows}=require('./report');

function readImage(data){
  if(process.platform!=='win32')throw Error('Windows OCR is required to read images. Paste the report text instead.');
  if(typeof data!=='string'||data.length>16*1024*1024||!/^(?:iVBORw0KGgo|\/9j\/)[a-zA-Z0-9+/]*={0,2}$/.test(data)){
    throw Error('Choose a PNG or JPEG screenshot up to 12 MB.');
  }
  const pathToShell=path.join(process.env.SystemRoot,'System32','WindowsPowerShell','v1.0','powershell.exe');
  const script=path.join(__dirname,'..','scripts','report-ocr.ps1');
  return new Promise((resolve,reject)=>{
    const fail=()=>reject(Error('Windows could not read this image. Try a smaller crop of the detector sidebar or paste the report text.'));
    const child=execFile(pathToShell,['-NoLogo','-NoProfile','-NonInteractive','-File',script],
      {windowsHide:true,timeout:45000,maxBuffer:2048*1024,encoding:'utf8'},(err,out)=>{
        if(err)return fail();
        try {
          const text=fromRows(JSON.parse(out));
          if(!text)return fail();
          resolve(text);
        }catch{fail();}
      });
    child.stdin.on('error',fail);
    child.stdin.end(data);
  });
}
module.exports={readImage};
