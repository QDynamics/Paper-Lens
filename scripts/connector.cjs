'use strict';
// Rebuild only when updating the bundled SDK. Standard builds use the tested bundle.
const fs=require('node:fs'),path=require('node:path');
const root=path.resolve(process.argv[2]||'.');
const deps=path.join(root,'node_modules');
const esbuild=require(path.join(deps,'esbuild'));
const result=esbuild.buildSync({
  stdin:{resolveDir:root,contents:[
    "export {Client} from '@modelcontextprotocol/sdk/client/index.js';",
    "export {StreamableHTTPClientTransport} from '@modelcontextprotocol/sdk/client/streamableHttp.js';",
    "export {UnauthorizedError} from '@modelcontextprotocol/sdk/client/auth.js';"
  ].join('\n')},
  absWorkingDir:root,platform:'node',format:'cjs',target:'node20',bundle:true,minify:true,
  legalComments:'inline',metafile:true,write:false
});
fs.mkdirSync('vendor',{recursive:true});
fs.writeFileSync('vendor/grammarly-sdk.cjs',result.outputFiles[0].contents);
const pkgs=new Set(Object.keys(result.metafile.inputs).filter(k=>k.includes('node_modules/')).map(k=>{
  const parts=k.split('node_modules/').at(-1).split('/');
  return parts.slice(0,parts[0].startsWith('@')?2:1).join('/');
}));
const notices=['# Third-party components in the optional VS Code connector'];
for(const name of [...pkgs].sort()){
  const p=path.join(deps,name),pkg=JSON.parse(fs.readFileSync(path.join(p,'package.json')));
  const l=fs.readdirSync(p).find(x=>/^(license|licence|copying)(?:[-._].+)?$/i.test(x));
  notices.push('## '+name+' '+pkg.version+' ('+pkg.license+')',l?fs.readFileSync(path.join(p,l),'utf8'):'See '+pkg.homepage);
  if(!l)console.log('See upstream license for',name);
}
notices.push('## Separate scientific studies', 'The optional detectors, research data, study attributions and data-specific terms are documented in [Scientific studies](STUDIES.md).\n');
fs.writeFileSync('vendor/NOTICES.md',notices.join('\n\n').replace(/[ \t]+$/gm,''));
console.log('Bundled',pkgs.size,'packages,',result.outputFiles[0].contents.length,'bytes.');
