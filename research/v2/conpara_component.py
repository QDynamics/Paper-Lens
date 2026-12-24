"""Score-only, local evaluation adapter for the fixed SES-Lab-OTH/DeBERTa-ConPara release.

Architecture and preprocessing reference in PROTOCOL.md. Unicode mappings
and the upstream MIT notice are kept in conpara-normalization.json.
No general model loader, no executable checkpoint and no remote code.
"""
import hashlib,json,math,os,pickletools,re,sys,unicodedata,zipfile
from conpara_files import verify,FOLDER,HERE,REVISION
os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',HF_HUB_DISABLE_TELEMETRY='1',TOKENIZERS_PARALLELISM='false')
CHARS=json.loads((HERE/'conpara-normalization.json').read_bytes())['pairs']
SINGLE={ord(a):b for a,b in CHARS.items() if len(b)<=1}
MULTI=[(a,b) for a,b in CHARS.items() if len(b)>1]
CHECKPOINT_INDEX='2d66f34a9f112eee76aeaa027d35b212865a223e38b9af0563cacc599bcf20b8'
CUT=2.9423828125
PREFIX='epoch2_20260819_181215_s42/'
def normalize(text):
    s=text.translate(SINGLE)
    for a,b in MULTI:s=s.replace(a,b)
    s=unicodedata.normalize('NFKD',s)
    s=unicodedata.normalize('NFC',''.join(x for x in s if unicodedata.category(x)!='Mn'))
    return ' '.join(''.join(x for x in s if unicodedata.category(x)!='Cf').split())

def tensor_index(data):
    # Disassemble known metadata as data. Never unpickle, dispatch a reducer,
    # import checkpoint names, or infer a class or function from an input.
    if hashlib.sha256(data).hexdigest()!=CHECKPOINT_INDEX:
        raise ValueError('Unexpected tensor manifest')
    fields=[(op.name,x) for op,x,_ in pickletools.genops(data) if 'PUT' not in op.name]
    names={}
    for i,(tag,x) in enumerate(fields):
        if tag=='SETITEMS':break
        if tag!='BINPERSID':continue
        name=fields[i-10][1]
        slot=fields[i-4][1]
        n=fields[i-2][1]
        if not (isinstance(name,str) and name.startswith(('encoder.','classifier.')) and name not in names and
                slot==str(len(names)) and fields[i-3][1]=='cuda:0' and fields[i+1][1]==0):
            raise ValueError('Unrecognized tensor data')
        j=i+2
        def shape():
            nonlocal j
            v=[]
            while fields[j][0].startswith('BININT'):
                v.append(fields[j][1]);j+=1
            if fields[j][0]!='TUPLE'+str(len(v)):raise ValueError('Malformed dimensions')
            j+=1
            return tuple(v)
        dims=shape()
        strides=shape()
        if not (len(dims) in (1,2) and n==math.prod(dims) and strides==tuple(math.prod(dims[k+1:]) for k in range(len(dims)))):
            raise ValueError('Only contiguous dense data are expected')
        names[name]=(slot,dims)
    margins=[fields[i+1] for i,z in enumerate(fields) if z==('BINUNICODE','threshold_margin')]
    if len(names)!=394 or margins!=[('BINFLOAT',CUT)]:raise ValueError('Incomplete tensor list or changed decision')
    return names

def populate(net,torch):
    verify()
    if sys.byteorder!='little':raise RuntimeError('Little-endian host required.')
    with zipfile.ZipFile(FOLDER/'rawguard.pt') as z:
        if len(z.infolist())!=398 or z.read(PREFIX+'byteorder')!=b'little':raise ValueError('Unexpected archive layout')
        names=tensor_index(z.read(PREFIX+'data.pkl'))
        params=net.state_dict()
        if set(names)!=set(params):raise ValueError('Different detector layout')
        # Stream one verified tensor at a time. The index contains no executable
        # construction instructions in this reader, only names, offsets and shapes.
        with torch.no_grad():
            for name,(key,shape) in names.items():
                p=params[name]
                entry=z.getinfo(PREFIX+'data/'+key)
                if shape!=tuple(p.shape) or p.dtype!=torch.float32 or entry.file_size!=p.numel()*4:
                    raise ValueError('Unexpected classifier tensor size')
                with z.open(entry) as stream:
                    target=p.view(-1)
                    for start in range(0,p.numel(),2**22):
                        count=min(2**22,p.numel()-start)
                        block=bytearray(stream.read(4*count))
                        if len(block)!=4*count:raise ValueError('Truncated tensor')
                        target[start:start+count].copy_(torch.frombuffer(block,dtype=torch.float32))
                    if stream.read(1):raise ValueError('Trailing bytes')

class ConPara:
    def __init__(self,cpu=False):
        from transformers import DebertaV2Config,DebertaV2Model,DebertaV2TokenizerFast
        import torch
        from torch import nn
        self.name='conpara'
        self.torch=torch
        self.revision=REVISION
        self.precision='fp32'
        self.device='cuda' if torch.cuda.is_available() and not cpu else 'cpu'
        torch.set_num_threads(min(6,os.cpu_count() or 1))
        net=nn.Module()
        cfg=DebertaV2Config.from_json_file(str(FOLDER/'config.json'))
        if (cfg.hidden_size,cfg.num_hidden_layers,cfg.vocab_size)!=(1024,24,128100):raise ValueError('Unexpected encoder configuration')
        net.encoder=DebertaV2Model(cfg)
        net.classifier=nn.Sequential(nn.Linear(1024,512),nn.GELU(),nn.Dropout(.1),nn.Linear(512,2))
        populate(net,torch)
        self.net=net.eval().to(self.device)
        self.tokenizer=DebertaV2TokenizerFast.from_pretrained(str(FOLDER),local_files_only=True)
    def score(self,texts,standard=True,batch=12):
        t=self.torch
        clean=[normalize(s) if standard else ' '.join(s.split()) for s in texts]
        tokens=self.tokenizer(clean,truncation=False,verbose=False)['input_ids']
        order=sorted(range(len(tokens)),key=lambda i:len(tokens[i]))
        rows=[None]*len(clean)
        with t.inference_mode():
            for i in range(0,len(order),batch):
                subset=order[i:i+batch]
                data=self.tokenizer([clean[j] for j in subset],padding=True,truncation=True,max_length=512,return_tensors='pt').to(self.device)
                h=self.net.encoder(input_ids=data['input_ids'],attention_mask=data['attention_mask']).last_hidden_state[:,0]
                logits=self.net.classifier(h).float()
                margins=(logits[:,1]-logits[:,0]).tolist()
                for key,values,margin in zip(subset,logits.tolist(),margins,strict=True):
                    if not math.isfinite(margin):raise ArithmeticError('Nonfinite detector score')
                    rows[key]=dict(margin=margin,raw=values,clipped=len(tokens[key])>512)
        return rows
if __name__=='__main__':
    from time import perf_counter as clock
    start=clock()
    texts=['The plotted points show the rms deviation of the phase in the two arms. '*10,
           'For angles θ below π/4, the two terms have different signs. '*11,
           'One possible explanation involves the response time of the actuator. '*80]
    assert normalize('μm Θ\u200b α — café')==normalize(normalize('μm Θ\u200b α — café'))
    model=ConPara()
    print('Setup',model.device,model.precision,clock()-start)
    items=model.score(texts)
    assert [r['clipped'] for r in items]==[False,False,True]
    singles=[model.score([normalize(x)],False)[0] for x in texts]
    print('Three fictional examples, margins',[r['margin'] for r in items])
    gap=max(abs(a['margin']-b['margin']) for a,b in zip(items,singles))
    print('Single/batch difference',gap)
    assert gap<.01
