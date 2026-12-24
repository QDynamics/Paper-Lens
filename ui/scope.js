'use strict';
(()=>{
 const dataset=/*SCOPE*/null;
 const $=id=>document.getElementById(id);
 const pct=x=>(x*100).toFixed(1)+'%';
 const points=x=>(x>0?'+':'')+(100*x).toFixed(2);
 const digits=n=>n.toLocaleString('en-US');
 const labels={
  firstToAny:['应用首窗','任一窗越线'],
  anyToSection:['任一窗越线','整节超过覆盖线'],
  fixedToFirst:['旧实验','应用首窗']
 };
 function node(tag,value,cls){
   const el=document.createElement(tag);
   if(cls)el.className=cls;
   if(value!=null)el.textContent=value;
   return el;
 }
 function svg(tag,attrs){
   const el=document.createElementNS('http://www.w3.org/2000/svg',tag);
   for(const [key,v] of Object.entries(attrs))el.setAttribute(key,String(v));
   return el;
 }
 function draw(el,title,row,n){
   const [v,lo,hi]=row;
   const x=v/n;
   const card=node('div',null,'point'),summary=node('div',null,'row');
   const value=node('span',digits(v)+' / '+digits(n));
   value.append(node('strong',pct(x)));
   summary.append(node('span',title),value);
   const panel=svg('svg',{class:'bar',role:'img','aria-label':title+' '+pct(x)+'，95% 区间 '+pct(lo)+' 至 '+pct(hi)});
   panel.append(svg('rect',{class:'line',x:0,y:6,width:'100%',height:10,rx:3}),
     svg('rect',{class:'bar-value',x:0,y:6,width:x*100+'%',height:10,rx:3}));
   for(const [a,b,start,end] of [[lo,hi,11,11],[lo,lo,3,19],[hi,hi,3,19]]){
     panel.append(svg('line',{class:'bar-ci',x1:a*100+'%',x2:b*100+'%',y1:start,y2:end}));
   }
   card.append(summary,panel);
   el.append(card);
 }
 function box(el,title,rows){
   const c=node('div',null,'box');
   c.append(node('h3',title));
   for(const [tag,v] of rows){
     const p=node('p',tag);
     p.append(node('b',digits(v)));
     c.append(p);
   }
   el.append(c);
 }
 function state(){
   const form=$('controls');
   const budget=form.elements.budget.value;
   const panel=$('panel').value,abstract=panel.startsWith('abstract');
   const route=$('route'),groupOption=route.querySelector('[value="anyToSection"]');
   const now=route.value;
   groupOption.disabled=abstract;
   if(abstract&&now==='anyToSection')route.value='fixedToFirst';
   const view=route.value,method=$('method').value;
   const source=dataset[budget][panel];
   const table=source[view],n=table.n;
   const names=labels[view],reading=table[method];
   const title=$('panel').selectedOptions[0].textContent;
   $('cohort').textContent=title+'　'+digits(n)+' 对';
   $('scope').textContent='Physics · '+$('method').selectedOptions[0].textContent+' · '+(budget==='p05'?'5%':'1%')+' 档';
   $('meaning').textContent=view==='anyToSection'
     ? '只看两版都至少有两个引言窗、150 个可比词的论文。整节线按高亮词占比单独校准。'
     :view==='fixedToFirst'
      ? '旧实验使用'+(abstract?'预处理后的完整摘要':'开头 120 词')+'。应用按原始字段重新分窗，第一窗的内容和参考可能改变。'
      : '一个窗口是一段连续的待检文字。首窗只看开头，任一窗指整份输入至少一处越线。'+
          (abstract?'完整摘要常常只有一个窗口。':'引言越长，遇到一次提示的机会通常越多。');
   const ci=$('uncertainty');
   ci.replaceChildren(node('p','已标为编辑的原始记录有 '+digits(source.offered)+' 对。旧实验保留 '+digits(source.archive)+
     ' 对，首窗满足三种方法共同检查的有 '+digits(source.main)+' 对。本图各列只用同样的 '+digits(n)+' 对。'));
   for(const [arm,desc] of [['ref','原稿提示'],['edit','改写检出']]){
     const site=$(arm+'Plot'),r=reading[arm];
     site.replaceChildren();
     draw(site,names[0],r.a,n);
     draw(site,names[1],r.b,n);
     const scale=node('div',null,'scale');
     scale.append(...['0%','25%','50%','75%','100%'].map(x=>node('span',x)));
     site.append(scale);
     ci.append(node('p',desc+'的区间从 '+pct(r.a[1])+'–'+pct(r.a[2])+' 变为 '+pct(r.b[1])+'–'+pct(r.b[2])+
       '。差值为 '+points(r.delta[0])+' 个百分点，95% 区间为 '+points(r.delta[1])+' 至 '+points(r.delta[2])+'。'));
   }
   const moved=x=>x>0?'多 '+digits(x)+' 份':x<0?'少 '+digits(-x)+' 份':'数量相同';
   $('key').textContent='从'+names[0]+'改为'+names[1]+'，原稿提示'+moved(reading.ref.added-reading.ref.lost)+
      '，改写检出'+moved(reading.edit.added-reading.edit.lost)+'。';
   const changes=r=>'新增 '+digits(r.added)+' 份，取消 '+digits(r.lost)+' 份';
   $('flow').textContent='原稿提示'+changes(reading.ref)+'。改写提示'+changes(reading.edit)+'。单窗预算不能直接当作整篇误报率。';
   $('secondScope').textContent=names[1]+' · '+digits(n)+' 对';
   $('jointHint').textContent='固定上图第二种检查范围，同时看 Desklib 和 Lukkinen。四组互不重叠。'+
      (view==='firstToAny'?'两款都报时，提示可能落在不同的位置。':'');
   const [a,b]=[table.joint.ref,table.joint.edit];
   $('pairs').replaceChildren();
   ['两款都提示','仅 Desklib','仅 Lukkinen','两款都没提示'].forEach((x,i)=>
     box($('pairs'),x,[['原稿',a[i]],['改写',b[i]]]));
   $('trade').textContent='如果已经看过 Desklib，再把 Lukkinen 单独提示的也列入复核，会增加 '+
     digits(a[2])+' 份原稿和 '+digits(b[2])+' 份改写。两款都提示也无法确认作者身份。';
   $('transfer').replaceChildren();
   for(const [tag,caption] of [['abstract0','完整摘要'],['introduction120','引言开头'],['figure120','图解读']]){
     const [o,v]=dataset[budget].notes[tag];
     box($('transfer'),caption,[['共同漏掉的新稿',v[3]],['任一提示的原稿',40-o[3]]]);
   }
 }
 $('controls').addEventListener('submit',e=>e.preventDefault());
 $('controls').addEventListener('change',state);
 state();
})();
