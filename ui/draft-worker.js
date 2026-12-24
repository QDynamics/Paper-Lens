const three=require('./draft-review'),two=require('./draft-changes');
const {cautions}=require('./ambiguity');
const {InputError}=require('./pair-core');
let snapshot,api,notes;
onmessage=async({data})=>{
  try{
    if(data.action==='scan'){
      snapshot=notes=null;
      api=data.input.mode==='changes'?two:three;
      snapshot=await api.scan(data.input);
      if(api===two)notes=cautions(snapshot);
      const view=notes?{...snapshot.view,cautions:notes.codes,checks:notes.counts}:snapshot.view;
      postMessage({kind:'ready',view});
    }else if(data.action==='word'&&snapshot){
      const value=api.locate(snapshot,data.word,data.choices);
      if(notes)value.caution=notes.detail(data.word);
      postMessage({kind:'word',ticket:data.ticket,value});
    }else if(data.action==='csv'&&snapshot){
      postMessage({kind:'csv',content:api.csv(snapshot.view)});
    }
  }catch(e){
    const message=e instanceof InputError?e.message:e.message==='Too many words'?'每份稿件最多 100,000 个正文词，请选取同一节。':
      e.message==='Input too large'?'每份稿件最多 2 MB，请选取同一节。':'无法核对稿件，请检查格式、报告与文字范围。';
    snapshot=notes=null;
    postMessage({kind:'error',message});
  }
};
