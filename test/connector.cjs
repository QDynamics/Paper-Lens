'use strict';
const test=require('node:test');
const assert=require('node:assert/strict');
const {check,example}=require('../lib/grammarly');

// No external HTTP. Only the in-process callback listener uses the network stack.
function simulator({cancel=false}={}){
  const issuer='https://auth.grammarly.com',url='https://api.grammarly.com/mcp/grammarly';
  const metadata='https://api.grammarly.com/.well-known/oauth-protected-resource/mcp/grammarly';
  const calls=[],checks=[],seen=[];
  let cache,approved=false,authCount=0;
  const store={get:async()=>cache,store:async(k,v)=>{cache=v;}};
  const send=(data,status=200)=>Response.json(data,{status});
  async function open(href){
    authCount++;
    const uri=new URL(href);
    const dest=new URL(uri.searchParams.get('redirect_uri'));
    checks.push(dest.hostname==='127.0.0.1',uri.searchParams.get('code_challenge_method')==='S256',
      uri.searchParams.get('scope')==='grammarly:mcp:all',!href.includes('fictitious-secret'));
    dest.searchParams.set('state','wrong');
    dest.searchParams.set('code','fake');
    checks.push((await fetch(dest)).status===400);
    dest.searchParams.set('state',uri.searchParams.get('state'));
    if(cancel)dest.searchParams.set('error','access_denied');
    checks.push((await fetch(dest)).status===200);
    return true;
  }
  async function fetcher(input,options){
    const u=String(input instanceof Request?input.url:input);
    seen.push(u.split('?')[0]);
    if(u===metadata)return send({resource:url,authorization_servers:[issuer]});
    if(u===issuer+'/.well-known/oauth-authorization-server')return send({
      issuer,authorization_endpoint:issuer+'/v4/api/oauth2/authorize',token_endpoint:issuer+'/v4/api/oauth2/token',
      registration_endpoint:issuer+'/v4/api/oauth2/register',response_types_supported:['code'],
      grant_types_supported:['authorization_code','refresh_token'],code_challenge_methods_supported:['S256'],
      token_endpoint_auth_methods_supported:['client_secret_post'],scopes_supported:['grammarly:mcp:all']
    });
    if(u===issuer+'/v4/api/oauth2/register')return send({...JSON.parse(options.body),client_id:'fake',client_secret:'fictitious-secret'},201);
    if(u===issuer+'/v4/api/oauth2/token'){
      const p=new URLSearchParams(options.body);
      checks.push(!!p.get('code_verifier'),p.get('client_secret')==='fictitious-secret',p.get('code')==='fake');
      approved=true;
      return send({token_type:'Bearer',access_token:'mock',expires_in:3600});
    }
    if(u!==url)throw Error('Unexpected network destination');
    if(!approved)return new Response(null,{status:401,headers:{'WWW-Authenticate':'Bearer resource_metadata="'+metadata+'"'}});
    checks.push(new Headers(options.headers).get('authorization')==='Bearer mock');
    if(options.method==='GET')return new Response(null,{status:405});
    const {method,id,params}=JSON.parse(options.body);
    const answer=result=>send({jsonrpc:'2.0',id,result});
    if(method==='initialize')return answer({protocolVersion:params.protocolVersion,capabilities:{tools:{}},serverInfo:{name:'mock',version:'0.1'}});
    if(method==='notifications/initialized')return new Response(null,{status:202});
    if(method==='tools/call'){
      calls.push(params);
      return answer({content:[],structuredContent:{ai_score:52,chunks:[{start_offset:0,end_offset:params.arguments.text.length,is_ai_generated:true,raw_ai_score:.65}]}});
    }
    throw Error('unexpected RPC');
  }
  return {calls,checks,seen,approvals:()=>authCount,options:{store,open,fetcher,timeout:3000}};
}
test('mock OAuth callback, wrong state rejection, result mapping and cached connection',async()=>{
  const sim=simulator();
  try{
    for(let i=0;i<2;i++){
      const results=await check(example,sim.options);
      assert.equal(results[0].ai_score,52);
      assert.equal(results[0].chunks[0].raw_ai_score,.65);
      assert.deepEqual(sim.calls[i],{name:'check_ai_generated',arguments:{text:example}});
    }
    assert.equal(sim.approvals(),1);
    assert.equal(sim.calls.length,2);
    assert.ok(sim.checks.length>9&&sim.checks.every(Boolean),JSON.stringify(sim.checks));
  }catch(e){console.error(sim.seen);throw e;}
});
test('mock refused authorization never calls the detector',async()=>{
  const sim=simulator({cancel:true});
  await assert.rejects(check(example,sim.options),/No text was sent/);
  assert.equal(sim.approvals(),1);
  assert.deepEqual(sim.calls,[]);
});
