'use strict';

// Desktop-only. The webview never receives credentials or an authorization URL.
const http=require('node:http');
const crypto=require('node:crypto');
const {Client,StreamableHTTPClientTransport,UnauthorizedError}=require('../vendor/grammarly-sdk.cjs');
const {remote,batches}=require('./detect');
const address='https://api.grammarly.com/mcp/grammarly';
const issuer='https://auth.grammarly.com';
const authorize='/v4/api/oauth2/authorize';
const secretName='paperLens.grammarly.oauth.v1';
const example='To measure phase noise, we placed two spins in the same magnetic field. We held the interrogation time fixed and moved the spins farther apart. The variance of the phase difference increased from 0.018 to 0.071 radians squared. When we drove the two spins with independent fields, changing their separation had little effect. These numbers are fictional and illustrate a signal-processing method.';

class Problem extends Error {}
async function loopback(port,state){
  let done;
  const completed=new Promise(resolve=>{done=resolve;});
  const server=http.createServer((req,res)=>{
    let u;
    try{u=new URL(req.url,'http://127.0.0.1');}
    catch{res.writeHead(400);res.end();return;}
    res.setHeader('Cache-Control','no-store');
    res.setHeader('Content-Type','text/plain; charset=UTF-8');
    res.setHeader('Content-Security-Policy',"default-src 'none'");
    res.setHeader('Referrer-Policy','no-referrer');
    if(req.method!=='GET' || req.headers.host!=='127.0.0.1:'+server.address().port || u.pathname!=='/oauth/callback' || u.searchParams.get('state')!==state){
      res.writeHead(400);res.end('Invalid sign-in callback.');return;
    }
    const code=u.searchParams.has('error')?null:u.searchParams.get('code');
    res.end(code?'Paper Lens received your approval. Return to the app. You can close this tab.':'Grammarly sign-in was cancelled. You can close this tab.');
    done(code);
  });
  server.requestTimeout=15000;
  await new Promise((resolve,reject)=>{
    server.once('error',reject);
    server.listen(port||0,'127.0.0.1',resolve);
  });
  return {port:server.address().port,completed,close(){server.close();server.closeIdleConnections?.();}};
}

function extract(result) {
  if(result.isError) {
    const info=(result.content||[]).map(x=>x.text||'').join(' ');
    if(/limit|quota|exhausted/i.test(info))throw new Problem('Grammarly reported a usage limit. Try again after the limit resets.');
    throw new Problem('Grammarly could not score this text. Try a shorter selection or check your account permissions.');
  }
  if(result.structuredContent)return result.structuredContent;
  for(const item of result.content||[]){
    if(item.type==='text')try{const obj=JSON.parse(item.text);if(obj.chunks)return obj;}catch{}
  }
  throw new Problem('Grammarly returned no passage scores.');
}
async function check(source,{store,open,progress=()=>{},signal,fetcher=globalThis.fetch,timeout=240000}) {
  const parts=batches(source);
  if(!source.trim() || parts.some(p=>p.text.trim().split(/\s+/).length<30))
    throw new Problem('Select at least 30 words of text for each request.');
  let cache=JSON.parse((await store.get(secretName))||'{}');
  const state=crypto.randomBytes(24).toString('hex');
  let callback,verifier,client,transport,waiting=false;
  const save=()=>store.store(secretName,JSON.stringify(cache));
  const call=async(url,opts={})=>{
    const u=new URL(url instanceof Request?url.url:url);
    if(!['https://api.grammarly.com',issuer].includes(u.origin)||u.username||u.password)
      throw new Problem('Unexpected authorization host. No request was made.');
    const signals=[opts.signal,signal,AbortSignal.timeout(110000)].filter(Boolean);
    const res=await fetcher(url,{...opts,redirect:'error',signal:AbortSignal.any(signals)});
    if(res.status===429)throw new Problem('Grammarly reported a rate or usage limit. Try again later.');
    return res;
  };
  try{
    progress('Connecting to Grammarly…');
    if(!cache.port){
      callback=await loopback(0,state);
      cache.port=callback.port;
    }
    const redirectUrl='http://127.0.0.1:'+cache.port+'/oauth/callback';
    const provider={
      redirectUrl,clientMetadata:{
        client_name:'Paper Lens',redirect_uris:[redirectUrl],token_endpoint_auth_method:'client_secret_post',
        grant_types:['authorization_code','refresh_token'],response_types:['code'],scope:'grammarly:mcp:all'
      },
      state:()=>state,clientInformation:()=>cache.info,
      saveClientInformation:async info=>{cache.info=info;await save();},
      tokens:()=>cache.tokens,
      saveTokens:async tokens=>{cache.tokens=tokens;await save();},
      invalidateCredentials:async which=>{
        if(which==='all'||which==='client')delete cache.info;
        if(which==='all'||which==='tokens')delete cache.tokens;
        if(which==='all'||which==='verifier')verifier=undefined;
        await save();
      },
      saveCodeVerifier:v=>{verifier=v;},codeVerifier:()=>verifier,
      redirectToAuthorization:async u=>{
        if(u.origin!==issuer||u.pathname!==authorize||u.searchParams.get('state')!==state||
          u.searchParams.get('redirect_uri')!==redirectUrl||u.searchParams.get('code_challenge_method')!=='S256')
          throw new Problem('Unexpected sign-in request. The check was stopped.');
        callback??=await loopback(cache.port,state);
        waiting=true;
        progress('Complete sign-in in your browser. If Grammarly says MCP is unavailable for your account, cancel here and use Import report.');
        if(!await open(u.href))throw new Problem('Unable to open the Grammarly sign-in page.');
      }
    };
    const connect=async()=>{
      client=new Client({name:'paper-lens',version:require('../package.json').version},{capabilities:{}});
      transport=new StreamableHTTPClientTransport(new URL(address),{authProvider:provider,fetch:call});
      await client.connect(transport,{timeout:35000,signal});
    };
    try{await connect();}
    catch(error){
      if(!waiting || !(error instanceof UnauthorizedError))throw error;
      let timer,abort;
      const cancel=new Promise(resolve=>{
        timer=setTimeout(()=>resolve(null),timeout);
        abort=()=>resolve(null);
        if(signal?.aborted)abort();else signal?.addEventListener('abort',abort,{once:true});
      });
      const code=await Promise.race([callback.completed,cancel]);
      clearTimeout(timer);
      signal?.removeEventListener('abort',abort);
      if(!code)throw new Problem('Sign-in did not finish. No text was sent. If your account lacks MCP access, use Import report.');
      progress('Completing sign-in…');
      await transport.finishAuth(code);
      await client.close().catch(()=>{});
      await connect();
    }
    callback?.close();callback=null;
    const results=[];
    for(const [i,part] of parts.entries()){
      if(signal?.aborted)throw new Problem('Check cancelled.');
      progress('Grammarly is checking part '+(i+1)+' of '+parts.length+'…');
      const answer=await client.callTool({name:'check_ai_generated',arguments:{text:part.text}},undefined,{timeout:110000,signal});
      const data=extract(answer);
      results.push({ai_score:data.ai_score,chunks:data.chunks?.map(c=>({
        start_offset:c.start_offset,end_offset:c.end_offset,raw_ai_score:c.raw_ai_score,is_ai_generated:c.is_ai_generated
      }))});
    }
    try{remote(source,results);}
    catch{throw new Problem('Grammarly returned an incomplete or misaligned report. No highlights were applied.');}
    return results;
  } catch(error) {
    if(error instanceof Problem)throw error;
    if(signal?.aborted)throw new Problem('Check cancelled.');
    if(error?.code==='EADDRINUSE')throw new Problem('The sign-in port is busy. Disconnect Paper Lens from Grammarly and retry.');
    if(error?.code===429)throw new Problem('Grammarly reported a usage limit. Try again later.');
    if(error instanceof UnauthorizedError)throw new Problem('Grammarly authorization is required. Disconnect and try again.');
    throw new Problem('Grammarly did not complete the check. Check the connection and your account, or retry with a shorter selection.');
  } finally {
    callback?.close();
    if(client)await client.close().catch(()=>{});
  }
}
module.exports={check,example,secretName,Problem};
