'use strict';

// A map of explicitly supplied documents, not a TeX interpreter. This
// module has no filesystem or network API. Includes resolve only in memory.
function projectName(raw){
  if(typeof raw!=='string'||!raw.trim()||raw.length>420||/[\\:%#~${}*\u0000-\u001f]/.test(raw)||/^\//.test(raw))
    throw Error('Use literal, relative LaTeX filenames.');
  const parts=raw.trim().split('/').filter(x=>x!=='.'&&x!=='');
  if(!parts.length||parts.some(x=>x==='..'))throw Error('Choose files below the manuscript folder.');
  const path=parts.join('/');
  if(!/\.(?:ltx|tex)$/i.test(path))throw Error('Only .tex and .ltx source files can be combined.');
  return path;
}
function sourceFile(name,text,version){
  if(typeof text!=='string'||text.includes('\0'))throw Error('Choose UTF-8 text files.');
  const source=text.replace(/\r\n?/g,'\n');
  const lines=[0];
  for(let i=0;i<source.length;i++)if(source[i]==='\n')lines.push(i+1);
  return {name:projectName(name),source,version,lines};
}
function visible(t){
  // Preserve UTF-16 offsets while ignoring common comments and verbatim blocks.
  return t.replace(/(?<!\\)%[^\n]*|\\verb\*?([^\w\s])([^\n]*?)\1|\\begin\{(verbatim\*?|lstlisting|comment|minted)\}[\s\S]*?(?:\\end\{\3\}|$)|\\(?:newcommand|renewcommand|providecommand|def)\b[^\n]*/g,m=>m.replace(/[^\n]/g,' '));
}
function assemble(input,root=null,{flat=false}={}){
  if(!Array.isArray(input)||!input.length||input.length>120)throw Error('Select between one and 120 LaTeX files.');
  const supplied=new Map();
  for(const file of input){
    const name=projectName(file.name);
    if(supplied.has(name))throw Error('Repeated filename. Use distinct paths for each file.');
    supplied.set(name,file);
  }
  const contents=new Map();
  function read(name){
    if(!contents.has(name)){
      const record=supplied.get(name);
      if(!record)throw Error('Open or select the missing source file '+name+'.');
      contents.set(name,sourceFile(name,typeof record.read==='function'?record.read():record.text,record.version));
    }
    return contents.get(name);
  }
  if(!root){
    const mains=[...supplied.keys()].filter(k=>/\\begin\s*\{document\}/.test(visible(read(k).source)));
    if(mains.length!==1)throw Error('Select one main file with a document environment and its LaTeX parts.');
    root=mains[0];
  }else root=projectName(root);
  const active=new Set(),used=new Set(),pieces=[],files=[],segments=[];
  let length=0;
  function append(text){
    length+=text.length;
    if(length>2_000_000)throw Error('Combined source exceeds two million characters. Review a smaller section.');
    pieces.push(text);
  }
  function expand(k){
    if(active.has(k))throw Error('Circular LaTeX input at '+k+'.');
    if(active.size>=30)throw Error('Nested LaTeX files are more than 30 levels deep.');
    if(used.has(k))throw Error('File referenced more than once. Review repeated inputs separately to avoid double-counting.');
    const {name,version,source,lines}=read(k);
    if(source.length>2_000_000)throw Error('Choose source files under two million characters.');
    used.add(k);active.add(k);
    const file=files.length;
    files.push({id:file,name,version,characters:source.length,lines});
    let cursor=0;
    function push(end){
      if(cursor<end){
        segments.push({file,start:length,end:length+end-cursor,offset:cursor});
        append(source.slice(cursor,end));
      }
    }
    const mask=visible(source);
    const start=k===root?/\\begin\s*\{document\}/.exec(mask):null;
    const stop=/\\(?:end\s*\{document\}|endinput\b)/.exec(mask)?.index??mask.length;
    for(const m of mask.matchAll(/(?<!\\)\\(input|include)\b(?:[ \t]*(?:\{([^}\n]*)\}|([^\s\\{}]+)))?/g)){
      if(m.index<(start?.index??0)||m.index>=stop)continue;
      let target=(m[2]??m[3]??'').trim();
      if(!target||target.includes('$'))throw Error('Use literal filenames for input and include.');
      if(!/\.(tex|ltx)$/i.test(target))target+='.tex';
      target=projectName(target);
      if(!supplied.has(target)){
        const local=name.split('/').slice(0,-1).concat(target).join('/');
        if(supplied.has(local))target=local;
        else if(flat&&supplied.has(target.split('/').at(-1)))target=target.split('/').at(-1);
      }
      push(m.index);
      append(m[1]==='include'?'\n\n':' ');
      expand(target);
      append(m[1]==='include'?'\n\n':' ');
      cursor=m.index+m[0].length;
    }
    push(source.length);
    active.delete(k);
  }
  expand(root);
  const map={root,files,segments,ignored:input.length-used.size};
  const text=pieces.join('');
  return {text,map,originals:files.map(f=>read(f.name).source)};
}
async function stamp(project,hash){
  const files=await Promise.all(project.map.files.map(async f=>({...f,sha256:await hash(project.originals[f.id])})));
  return {...project.map,files};
}
function right(xs,key,accessor){
  let lo=0,hi=xs.length;
  while(lo<hi){
    const mid=(lo+hi)>>>1;
    if(accessor(xs[mid])<=key)lo=mid+1;else hi=mid;
  }
  return lo;
}
function sources(map,start,end){
  if(!map||!Number.isSafeInteger(start)||!Number.isSafeInteger(end)||start<0||start>=end)return [];
  const parts=[];
  let i=right(map.segments,start,x=>x.end);
  for(;i<map.segments.length;i++){
    const x=map.segments[i];
    if(x.start>=end)break;
    const file=map.files[x.file];
    const a=x.offset+Math.max(0,start-x.start),b=x.offset+Math.min(end,x.end)-x.start;
    if(a>=b)continue;
    const line=right(file.lines,a,x=>x);
    parts.push({file:file.id,start:a,end:b,line,column:a-file.lines[line-1]+1});
  }
  return parts;
}
function describe(map){
  if(!map)return undefined;
  return {root:map.root,files:map.files.map(({lines,...rest})=>rest),segments:map.segments,ignored:map.ignored,
    convention:'Normalized file text. Segments preserve file offsets in the assembled draft. Generated separators do not belong to a source file.'};
}
module.exports={assemble,stamp,sources,describe,projectName};
