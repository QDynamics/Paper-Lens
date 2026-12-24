'use strict';

const {makeRunner}=require('../lib/manuscript');
const workerSource=require('workerSource');
function scheduler(finish,warning){
  const run=makeRunner();
  let worker=null,seq=0,inFlight=null,waiting=null,unsupported=false,reset=true;
  function local(input){
    try{
      const result=run(input);
      if(result.id===seq)finish(result.result);
    }catch(err){
      if(input.id===seq)warning('Could not finish this scan. Check the input or try a smaller selection.');
    }
  }
  function launch(input){
    if(!worker&&!unsupported){
      try{
        const code="'use strict';const modules="+workerSource+"();const run=modules['./manuscript'].makeRunner();onmessage=e=>{try{postMessage(run(e.data));}catch{postMessage({id:e.data.id,error:true});}};";
        const url=URL.createObjectURL(new Blob([code],{type:'text/javascript'}));
        worker=new Worker(url);
        URL.revokeObjectURL(url);
        worker.onmessage=e=>{
          const {id,result,error}=e.data;
          inFlight=null;
          if(id===seq){
            if(error)warning('The worker could not read this draft. Try a shorter excerpt.');
            else finish(result);
          }
          if(waiting){const next=waiting;waiting=null;launch(next);}
        };
        worker.onerror=e=>{
          e.preventDefault();
          const retry=waiting||inFlight;
          worker?.terminate();
          worker=null;inFlight=waiting=null;unsupported=true;
          if(retry?.id===seq)local(retry);
        };
      }catch{unsupported=true;worker=null;}
    }
    if(!worker){local(input);return;}
    inFlight=input;
    worker.postMessage(input);
  }
  function invalidate(){
    seq++;
    waiting=null;
  }
  function compute(text,format,options){
    const input={text,format,options,id:++seq,reset};
    reset=false;
    if(text.length+(options.prior?.length||0)<4500&&(options.data||[]).reduce((n,x)=>n+x.points.length,0)<1200){
      waiting=null;
      return local(input);
    }
    if(inFlight)waiting=input;else launch(input);
  }
  function clear(){
    invalidate();
    if(worker)worker.terminate();
    worker=inFlight=null;
    reset=true;
  }
  return {compute,clear,invalidate};
}
module.exports={scheduler};
