'use strict';
const {spawn}=require('node:child_process');
const path=require('node:path');
const os=require('node:os');
const {createHash}=require('node:crypto');
const {existsSync}=require('node:fs');
const {validEnvelope}=require('./adapters');

const defaultPython=()=>path.join(process.env.LOCALAPPDATA||path.join(os.homedir(),'.local','share'),
  'PaperLens','v2','env',...(process.platform==='win32'?['Scripts','python.exe']:['bin','python']));
const config='Install the optional local detector as described in the Paper Lens guide. The quick scan remains available.';
function validateReply(result,texts,engine='luca',primary){
  const digest=createHash('sha256').update(JSON.stringify(texts)).digest('hex');
  if(!validEnvelope(result,texts.length)||result.engine!==engine||result.fingerprint!==digest||result.primary!==primary)
    throw Error('Invalid or stale local scoring result.');
  return result;
}

class LocalProcess{
  constructor(options={}){
    this.python=options.python||defaultPython();
    this.idle=options.idle||180000;
    this.timeout=options.timeout||240000;
    this.cpu=!!options.cpu;
    this.engine=options.engine==='desklib'?'desklib':'luca';
  }
  score(texts,primary){
    if(this.pending)return Promise.reject(Error('Wait for the current check or cancel it.'));
    if(!Array.isArray(texts)||!texts.length||texts.length>1200||!texts.every(t=>typeof t==='string'&&t.length>0&&t.length<=12000))
      return Promise.reject(Error('Select between 1 and 1,200 eligible windows.'));
    if(primary!==undefined&&(!Number.isSafeInteger(primary)||primary<=0||primary>=texts.length))
      return Promise.reject(Error('Invalid comparison boundary.'));
    const body=primary===undefined?texts:{schema:'paper-lens-input/2-omissions',texts,primary};
    const payload=JSON.stringify(body)+'\n';
    if(Buffer.byteLength(payload)>4900000)return Promise.reject(Error('Select a shorter range for the local detector.'));
    if(!path.isAbsolute(this.python)||!existsSync(this.python))return Promise.reject(Error(config));
    clearTimeout(this.rest);
    if(!this.child){
      const script=path.join(__dirname,'..','scripts','classify.py');
      const child=this.child=spawn(this.python,['-I','-B','-u',script,this.engine,'--serve',...(this.cpu?['--cpu']:[])],{
        windowsHide:true,stdio:['pipe','pipe','pipe'],shell:false,cwd:path.dirname(script),
        env:{...process.env,HF_HUB_OFFLINE:'1',TRANSFORMERS_OFFLINE:'1',HF_HUB_DISABLE_TELEMETRY:'1'}
      });
      let buffer='';
      child.stdout.setEncoding('utf8');
      child.stderr.resume();
      const closed=()=>{if(this.child===child)this.dispose(config);};
      child.once('error',closed);
      child.once('close',closed);
      child.stdin.on('error',closed);
      child.stdout.on('data',data=>{
        if(this.child!==child)return;
        buffer+=data;
        if(buffer.length>1500000)return this.dispose('Unexpected local response size.');
        if(!buffer.includes('\n'))return;
        const request=this.pending;
        if(!request)return this.dispose();
        try{
          const result=validateReply(JSON.parse(buffer),request.texts,this.engine,request.primary);
          buffer='';
          this.pending=null;
          clearTimeout(this.timer);
          this.rest=setTimeout(()=>this.dispose(),this.idle);
          this.rest.unref?.();
          request.resolve(result);
        }catch{this.dispose('The detector returned an invalid response. No score was applied.');}
      });
    }
    return new Promise((resolve,reject)=>{
      this.pending={resolve,reject,texts,primary};
      this.timer=setTimeout(()=>this.dispose('The local detector timed out. Try a smaller selection.'),this.timeout);
      this.child.stdin.write(payload,'utf8');
    });
  }
  dispose(reason='Local check cancelled.'){
    clearTimeout(this.rest);
    clearTimeout(this.timer);
    const child=this.child, request=this.pending;
    this.pending=this.child=null;
    if(child){child.stdin.end();child.kill();}
    if(request)request.reject(Error(reason));
  }
}
module.exports={LocalProcess,validateReply,defaultPython};
