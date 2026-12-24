'use strict';
// Local data preview. Values and errors are never inferred from image pixels.
const NS='http://www.w3.org/2000/svg';
function svg(tag,attrs,text){
  const n=document.createElementNS(NS,tag);
  for(const [k,v] of Object.entries(attrs))n.setAttribute(k,String(v));
  if(text!=null)n.textContent=text;
  return n;
}
function tick(v){
  return Number.isFinite(v)?Number(v.toPrecision(4)).toString():'';
}
function transform(scale){
  if(scale==='ln')return [Math.log,Math.exp];
  if(scale==='log'||scale==='log10')return [Math.log10,v=>10**v];
  return [x=>x,x=>x];
}
function limits(low,high){
  if(!Number.isFinite(low)||!Number.isFinite(high)||!Number.isFinite(high-low))throw Error('Data are outside the display range. The table retains the source values.');
  if(low===high){
    const gap=Math.abs(low)*.03||.5;
    low-=gap;high+=gap;
  }
  if(high<=low||!Number.isFinite(high-low))throw Error('Two axis values are too close to plot.');
  return [low,high-low];
}
function scales(series){
  const [fx,ix]=transform(series.xScale),[fy,iy]=transform(series.yScale);
  const points=series.points;
  let low=Infinity,high=-Infinity,invalid=0;
  const values=points.map(p=>{
    const y=fy(p.y),x=fx(p.x);
    let a=fy(p.y-(p.error||0)),b=fy(p.y+(p.error||0));
    if(!Number.isFinite(a)){invalid++;a=y;}
    if(!Number.isFinite(b)){invalid++;b=y;}
    low=Math.min(a,low);high=Math.max(b,high);
    return {x,y,a,b};
  });
  const [x0,dx]=limits(values[0].x,values.at(-1).x);
  const [y0,dy]=limits(low,high);
  const px=x=>80+444*((x-x0)/dx),py=y=>200-169*((y-y0)/dy);
  const xy=values.map(p=>({x:px(p.x),y:py(p.y),a:py(p.a),b:py(p.b)}));
  return {xy,xValue:t=>ix(x0+t*dx),yValue:t=>iy(y0+t*dy),invalid};
}
function envelope(xy){
  // Min/max selection per display column retains short peaks in long curves.
  if(xy.length<=1000)return xy;
  const keep=new Set();
  for(let i=0;i<xy.length;){
    const start=i;
    let min=i,max=i;
    while(i<xy.length&&Math.floor(xy[i].x)===Math.floor(xy[start].x)){
      if(xy[i].y<xy[min].y)min=i;
      if(xy[i].y>xy[max].y)max=i;
      i++;
    }
    for(const v of [start,min,max,i-1])keep.add(v);
  }
  return Array.from(keep).sort((a,b)=>a-b).map(i=>xy[i]);
}
function closest(xy,x){
  let a=0,b=xy.length-1;
  while(a<b){
    const mid=(a+b)>>1;
    if(xy[mid].x<x)a=mid+1;else b=mid;
  }
  return a>0&&x-xy[a-1].x<=xy[a].x-x?a-1:a;
}
function axes(s,k){
  const main=s[k+'Label']||k;
  const unit=s[k+'Unit'];
  const scale=s[k+'Scale']||'linear';
  const name=main.length>26?main.slice(0,25)+'…':main;
  return name+(unit?' ('+(unit.length>16?unit.slice(0,15)+'…':unit)+')':'')+(scale==='linear'?'':' · '+scale);
}
function marker(p,shape){
  const glyphs={square:'M-4 -4H4V4H-4Z',diamond:'M0 -5L5 0 0 5 -5 0Z',triangle:'M0 -5L5 4H-5Z',
    star:'M0 -6L1.6 -2 6 -2 2 1 3.5 5.5 0 3 -3.5 5.5 -2 1 -6 -2 -1.6 -2Z',
    plus:'M-5 0H5M0 -5V5',cross:'M-4 -4L4 4M-4 4L4 -4'};
  if(!Object.hasOwn(glyphs,shape))return svg('circle',{class:'chartDot',cx:p.x,cy:p.y,r:3.8});
  return svg('path',{class:shape==='cross'||shape==='plus'?'chartStroke':'chartDot',
    d:glyphs[shape],transform:'translate('+p.x+' '+p.y+')'});
}
function plot(parent,series,{el,button},initialPoint=0){
  const {points}=series,n=points.length;
  const label=(p,k)=>String(p[k])+(series[k+'Unit']?' '+series[k+'Unit']:'');
  const out=el('output','plotValue');
  const slider=el('input','pointSlider');
  slider.type='range';slider.min=0;slider.max=n-1;slider.step=1;slider.value=0;
  slider.setAttribute('aria-label','Inspect data point');
  let locate=()=>{};
  const note=el('p','fine plotNote');
  try{
    const {xy,xValue,yValue,invalid}=scales(series);
    const right=series.yAxis==='right';
    const source=series.yAxis?series.yAxis+' axis · ':'';
    const plot=svg('svg',{class:'seriesPlot',viewBox:right?'44 0 568 264':'0 0 568 264',role:'img','aria-label':source+'Values of '+axes(series,'y')+' by '+axes(series,'x')});
    if(series.color)plot.setAttribute('data-ink',series.color);
    const grid=svg('g',{class:'chartGrid'}),ticks=svg('g',{class:'chartTicks'});
    plot.append(grid,ticks);
    ticks.append(svg('text',{x:right?602:10,y:15,'text-anchor':right?'end':'start'},source+axes(series,'y')),svg('text',{x:302,y:254,'text-anchor':'middle'},axes(series,'x')));
    for(let j=0;j<=4;j++){
      const t=j/4,x=80+444*t,y=200-169*t;
      grid.append(svg('path',{d:'M80 '+y+'H524 M'+x+' 31 V200'}));
      ticks.append(svg('text',{x:right?533:70,y:y+4,'text-anchor':right?'start':'end'},tick(yValue(t))),svg('text',{x,y:222,'text-anchor':'middle'},tick(xValue(t))));
    }
    const bars=p=>'M'+p.x+' '+p.a+'V'+p.b+' M'+(p.x-4)+' '+p.a+'h8 M'+(p.x-4)+' '+p.b+'h8';
    if(n<=180){
      const present=xy.filter((p,i)=>points[i].error>0);
      if(present.length)plot.append(svg('path',{class:'chartError',d:present.map(bars).join(' ')}));
    }
    const dash={dashed:'8 5',dotted:'2 4','dash-dotted':'8 4 2 4'}[series.lineStyle]||'none';
    plot.append(svg('polyline',{class:'chartLine','stroke-dasharray':dash,points:envelope(xy).map(p=>p.x.toFixed(2)+','+p.y.toFixed(2)).join(' ')}));
    if(n<=90&&series.marker!=='none')for(const p of xy)plot.append(marker(p,series.marker));
    const guide=svg('path',{class:'chartGuide'}),focus=svg('circle',{class:'chartFocus',r:5});
    plot.append(guide,focus);
    locate=i=>{
      const p=xy[i];
      focus.setAttribute('cx',p.x);focus.setAttribute('cy',p.y);
      guide.setAttribute('d','M'+p.x+' 31 V200 '+(points[i].error?bars(p):''));
    };
    const point=e=>{
      const pos=plot.createSVGPoint();
      pos.x=e.clientX;pos.y=e.clientY;
      const matrix=plot.getScreenCTM();
      if(matrix)select(closest(xy,pos.matrixTransform(matrix.inverse()).x));
    };
    plot.onpointermove=e=>{if(e.pointerType==='mouse')point(e);};
    plot.onclick=point;
    parent.append(plot);
    const notes=['Lines connect measured or supplied points in x order.'];
    if(series.color)notes.push('Preview colors are adjusted for contrast.');
    if(n>90&&series.marker&&series.marker!=='none')notes.push('Symbols are hidden on dense plots.');
    if(!series.xScale||!series.yScale)notes.push('Unspecified axes are drawn linearly.');
    if(n>1000)notes.push('The preview preserves peaks at screen resolution.');
    if(n>180&&points.some(p=>p.error))notes.push('Only the selected error bar is drawn.');
    if(invalid)notes.push('Some error bounds are outside the axis range. See the original values below.');
    note.textContent=notes.join(' ');
  }catch(error){
    note.textContent='Chart unavailable. '+error.message;
  }
  const table=el('table','seriesTable');
  const pager=el('div','row chartPager');
  let index=-1,page=-1;
  function select(i){
    const at=Math.max(0,Math.min(n-1,i));
    if(index===at)return;
    index=at;slider.value=at;
    const p=points[at];
    const details=(at+1)+' / '+n+'     x = '+label(p,'x')+'     y = '+label(p,'y')+(p.error==null?'':'     ± '+p.error+(series.yUnit?' '+series.yUnit:''));
    slider.setAttribute('aria-valuetext',details);
    out.textContent=details;
    locate(at);
    const next=Math.floor(at/20);
    if(page!==next){
      page=next;
      const begin=page*20,end=Math.min(n,begin+20);
      const tr=el('tr');
      for(const h of ['Point','x','y','±'])tr.append(el('th','',h));
      table.replaceChildren(tr);
      for(let j=begin;j<end;j++){
        const q=points[j],tr=el('tr');
        tr.dataset.point=String(j);
        const num=el('td');num.append(button(String(j+1),'link',()=>select(j)));tr.append(num);
        for(const v of [q.x,q.y,q.error??'–'])tr.append(el('td','',v));
        tr.onclick=()=>select(j);
        table.append(tr);
      }
      pager.replaceChildren();
      if(n>20){
        const prev=button('Previous','softButton',()=>select(begin-20)),more=button('Next','softButton',()=>select(end));
        prev.disabled=begin===0;more.disabled=end===n;
        pager.append(prev,el('span','fine',(begin+1)+'–'+end+' / '+n),more);
      }
    }
    for(const r of table.querySelectorAll('[data-point]'))r.classList.toggle('selectedPoint',Number(r.dataset.point)===at);
  }
  slider.oninput=()=>select(Number(slider.value));
  parent.append(out,slider,note,pager,table);
  select(Number.isInteger(initialPoint)?initialPoint:0);
}
module.exports={plot,scales,envelope,closest};
