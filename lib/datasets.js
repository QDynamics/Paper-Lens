'use strict';

// Standalone, local evidence. No URL, spreadsheet formula, or path resolution.
const {describeUnit,show,quantities}=require('./quantities');
const legend=require('./legend');
const MAX_BYTES=4_000_000, MAX_POINTS=50000;
function table(raw){
  const out=[];
  let row=[],cell='',quoted=false;
  const separator=raw.split(/\r?\n/,1)[0].includes('\t')?'\t':',';
  for(let i=0;i<=raw.length;i++){
    const c=raw[i]??'\n';
    if(c==='"'){
      if(quoted&&raw[i+1]==='"'){cell+='"';i++;}else quoted=!quoted;
    }else if(!quoted&&(c===separator||c==='\n')){
      row.push(cell.trim());
      cell='';
      if(c==='\n'){
        if(row.some(Boolean))out.push(row);
        row=[];
      }
    }else if(c!=='\r')cell+=c;
    if(out.length>MAX_POINTS+1||row.length>50||cell.length>4096)throw Error('The data table is too large.');
  }
  if(quoted)throw Error('Close each quoted field.');
  return out;
}
function scalar(x){
  if(typeof x==='number'&&Number.isFinite(x))return x;
  if(typeof x==='string'&&/^[+-]?(?:\d+\.?\d*|\.\d+)(?:e[+-]?\d+)?$/i.test(x.trim())&&Number.isFinite(Number(x)))return Number(x);
  throw Error('Expected finite x, y and optional nonnegative error values.');
}
function label(x){
  if(x==null)return '';
  if(typeof x!=='string'&&typeof x!=='number')throw Error('Labels must be text or a number.');
  const value=String(x).trim();
  if(value.length>128||/[\u0000-\u001f]/.test(value))throw Error('A label is invalid or too long.');
  return value;
}
const metadata=['figure','panel','series','xLabel','xUnit','yLabel','yUnit','xScale','yScale','source','condition',...legend.fields];
function inputCSV(s){
  const [head,...lines]=table(s);
  if(!head||!['figure','x','y'].every(k=>head.includes(k))||new Set(head).size!==head.length)
    throw Error('Include unique column headers and the fields figure, x and y.');
  const unexpected=head.filter(k=>![...metadata,'x','y','error'].includes(k));
  if(unexpected.length)throw Error('Unsupported columns. Use the field names in the template.');
  const groups=new Map();
  for(const row of lines){
    if(row.length!==head.length)throw Error('Each data row must match the header.');
    const obj=Object.fromEntries(head.map((k,i)=>[k,row[i]]));
    const key=JSON.stringify([obj.figure,obj.panel,obj.series]);
    if(!groups.has(key))groups.set(key,{...obj,points:[]});
    const item=groups.get(key);
    for(const name of metadata)if(item[name]!==obj[name])throw Error('Axis, source or condition changes within one series.');
    item.points.push([obj.x,obj.y,obj.error]);
  }
  return [...groups.values()];
}
function parseData(raw){
  if(typeof raw!=='string'||raw.length>MAX_BYTES)throw Error('Choose a CSV, TSV or JSON file under 4 MB.');
  const s=raw.replace(/^\uFEFF/,'').trim();
  let rows;
  if(/^[\[{]/.test(s)){
    try{rows=JSON.parse(s);}catch{throw Error('Invalid JSON. Check the data template.');}
    if(!Array.isArray(rows))rows=rows?.series&&Array.isArray(rows.series)?rows.series:[rows];
  }else rows=inputCSV(s);
  if(!rows.length||rows.length>400)throw Error('Use 1–400 data series.');
  let size=0;
  const seen=new Set();
  return rows.map((obj,id)=>{
    if(!obj||!Array.isArray(obj.points)||obj.points.length<2)throw Error('Each series needs at least two points.');
    const r=Object.fromEntries(metadata.map(k=>[k,label(obj[k])]));
    for(const k of legend.fields)r[k]=legend.normalize(k,r[k]);
    if(!r.figure)throw Error('Provide a figure label or number on every row.');
    r.panel=r.panel.toLowerCase().replace(/^\(([a-z])\)$/,'$1');
    const identity=JSON.stringify([r.figure,r.panel,r.series]);
    if(seen.has(identity))throw Error('Use a distinct series name for each curve.');
    seen.add(identity);
    for(const k of ['xScale','yScale'])if(r[k]&&!['linear','log','log10','ln'].includes(r[k]))throw Error('Axis scale must be linear, log, log10 or ln.');
    const points=obj.points.map(p=>{
      if(!p||typeof p!=='object'||++size>MAX_POINTS)throw Error('Expected at most 50,000 points.');
      if(Array.isArray(p)&&(p.length<2||p.length>3))throw Error('Use [x,y] or [x,y,error].');
      const [a,b,c]=Array.isArray(p)?p:[p.x,p.y,p.error];
      const x=scalar(a),y=scalar(b),error=c==null||c===''?null:scalar(c);
      if(error<0)throw Error('Error bounds must be nonnegative.');
      if((r.xScale&&r.xScale!=='linear'&&x<=0)||(r.yScale&&r.yScale!=='linear'&&y<=0))throw Error('Log axes require positive values.');
      return {x,y,error};
    });
    points.sort((a,b)=>a.x-b.x);
    for(let i=1;i<points.length;i++)if(points[i-1].x===points[i].x)throw Error('Duplicate x values. Split replicates into separate named series.');
    return {...r,id,points};
  });
}
function keyMatches(name,ref,f){
  const declared=/^(fig(?:ure)?|table)\.?\s+/i.exec(String(name).trim());
  const kind=f?.kind||ref.kind;
  if(declared&&kind!=='reference'&&(/^t/i.test(declared[1])?'table':'figure')!==kind)return false;
  if(!declared&&kind==='table'&&/^\d+$/.test(name))return false;
  const n=String(name).trim().replace(/^(?:fig(?:ure)?|table)\.?\s+/i,'');
  return n===ref.key||n===f?.key||f?.labels.includes(n)||n===f?.number||n===ref.number;
}
function fromSeries(item){
  const toQ=(p,k)=>({value:p[k],error:k==='y'?p.error:0,...describeUnit(k==='x'?item.xUnit:item.yUnit)});
  return {xs:item.points.map(p=>toQ(p,'x')),ys:item.points.map(p=>toQ(p,'y')),
    external:item.id,series:item.series,label:item.yLabel,xLabel:item.xLabel,condition:item.condition,xScale:item.xScale,yScale:item.yScale,
    yAxis:item.yAxis,color:item.color,marker:item.marker,lineStyle:item.lineStyle,
    summary:(item.series?item.series+' · ':'')+(item.yAxis?item.yAxis+' axis · ':'')+item.points.length+' points · '+show(item.points[0].y)+' → '+show(item.points.at(-1).y)+' '+item.yUnit};
}
function fromTable(doc,f){
  // Accept only rectangular, numerical, two-column data with a named header.
  if(f.kind!=='table')return null;
  const source=doc.visible.slice(f.start,f.end);
  const m=/\\begin\{tabular\*?\}(?:\{[^}]*\}){1,2}([\s\S]*?)\\end\{tabular\*?\}/.exec(source);
  if(!m)return null;
  const rows=m[1].replace(/\\(?:hline|toprule|midrule|bottomrule)/g,'').split(/\\\\/).map(s=>s.trim()).filter(Boolean).map(s=>s.split('&').map(x=>x.trim()));
  if(rows.length<3||rows.some(r=>r.length!==2))return null;
  const head=rows.shift();
  const units=head.map(h=>/[(\[]([^\])]+)[\])]/.exec(h)?.[1]?.replace(/\\%/g,'%')||'');
  const pairs=rows.map(row=>row.map(s=>quantities(s)));
  if(pairs.some(row=>row.some(c=>c.length!==1)))return null;
  const start=f.start+m.index;
  const columns=units.map((label,i)=>pairs.map(row=>{
    const q=row[i][0];
    return {...q,start,end:start+m[0].length,...describeUnit(q.unit||label)};
  }));
  return {xs:columns[0],ys:columns[1],label:head[1],xLabel:head[0],start,end:start+m[0].length,series:'Table '+f.number};
}
module.exports={parseData,fromSeries,fromTable,keyMatches,MAX_BYTES};
