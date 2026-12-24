"""Local score-only adapter. Read a prose list or an explicit two-stage input."""
import json
import hashlib
import math
import os
from pathlib import Path
import sys
import time

os.environ.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1",
                  HF_HUB_DISABLE_TELEMETRY="1", TOKENIZERS_PARALLELISM="false")
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from fetch_classifiers import ROOT, valid


def verified(name):
    manifest = json.loads((HERE/'classifiers.json').read_text())
    entry = next(e for e in manifest if e['name'] == name)
    folder = ROOT/name
    if not all(valid(folder/f['name'], f) for f in entry['files']):
        raise FileNotFoundError('Install or verify the selected local weights.')
    return folder


class Detector:
    def __init__(self, name, cpu=False):
        directory = verified(name)
        import torch
        from safetensors.torch import load_file
        from transformers import DebertaV2Config, DebertaV2Model, DebertaV2TokenizerFast
        self.name = name
        self.revision = next(e['sha'] for e in json.loads((HERE/'classifiers.json').read_text()) if e['name']==name)
        self.torch = torch
        self.device = 'cuda' if not cpu and torch.cuda.is_available() else 'cpu'
        torch.set_num_threads(min(6, os.cpu_count() or 1))
        self.precision = 'fp16' if self.device == 'cuda' else 'fp32'
        self.members = []
        specs = (json.loads((directory/'model.json').read_text())['members']
                 if name == 'luca' else [dict(model='',thr_ai=0)])
        for member in specs:
            src = directory/member['model']
            cfg = DebertaV2Config.from_json_file(str(src/'config.json'))
            # Explicit architecture, strict tensor keys, no pickle or remote code.
            net = torch.nn.Module()
            net.model = DebertaV2Model(cfg)
            net.classifier = torch.nn.Linear(cfg.hidden_size, 1)
            net.load_state_dict(load_file(str(src/'model.safetensors')), strict=True)
            net.eval()
            if self.precision == 'fp16':
                net.model.half()
            net.to(self.device)
            tokenizer = DebertaV2TokenizerFast.from_pretrained(str(src), local_files_only=True)
            self.members.append((net, tokenizer, member['thr_ai']))

    def score(self, texts, batch=12):
        """No generation. Return raw logit(s), max margin, and truncation flags."""
        t = self.torch
        rows = [dict(raw=[], clipped=False) for _ in texts]
        with t.inference_mode():
            for net, tokenizer, threshold in self.members:
                ids = tokenizer(texts, truncation=False, verbose=False)['input_ids']
                order = sorted(range(len(ids)), key=lambda i:len(ids[i]))
                for a in range(0,len(order),batch):
                    keys = order[a:a+batch]
                    width = min(512,max(len(ids[i]) for i in keys))
                    tokens = t.full((len(keys),width), tokenizer.pad_token_id, dtype=t.long)
                    mask = t.zeros_like(tokens)
                    for j,i in enumerate(keys):
                        seq = ids[i]
                        if len(seq)>width:
                            rows[i]['clipped'] = True
                            seq = seq[:width-1]+seq[-1:]
                        tokens[j,:len(seq)] = t.tensor(seq)
                        mask[j,:len(seq)] = 1
                    mask = mask.to(self.device)
                    h = net.model(tokens.to(self.device),attention_mask=mask).last_hidden_state
                    m = mask.unsqueeze(-1)
                    logits = net.classifier((h.float()*m).sum(1)/m.sum(1)).flatten().tolist()
                    for i,x in zip(keys,logits):
                        if not math.isfinite(x):
                            raise ArithmeticError('Non-finite classifier result')
                        row = rows[i]
                        row['raw'].append(x)
                        row['margin'] = max(x-threshold,row.get('margin',-math.inf))
        return rows


def validate(data):
    if not isinstance(data,list) or not 1 <= len(data) <= 1200 or not all(
        isinstance(s,str) and 0 < len(s) <= 12000 for s in data):
        raise ValueError('Bad input')
    if sum(len(s.encode('utf8')) for s in data)>4_000_000:
        raise ValueError('Input too long')
    return data


def fingerprint(texts):
    payload=json.dumps(texts,ensure_ascii=False,separators=(',',':')).encode('utf8')
    return hashlib.sha256(payload).hexdigest()


def parse_request(value, *, stream=False):
    if stream and isinstance(value, list):
        return validate(value), None
    if not isinstance(value, dict):
        raise ValueError('Unexpected file type')
    texts = validate(value.get('texts'))
    if value.get('schema') == 'paper-lens-input/2' and 'primary' not in value:
        return texts, None
    n = value.get('primary')
    if value.get('schema') != 'paper-lens-input/2-omissions' or type(n) is not int or not 0 < n < len(texts):
        raise ValueError('Invalid comparison boundary')
    return texts, n


class Session:
    def __init__(self, engine, cpu=False):
        start = time.monotonic()
        self.det = Detector(engine,cpu)
        self.setup = time.monotonic()-start
        self.cache = {}

    def check(self, data, primary=None):
        validate(data)
        if primary is not None:
            # Reproduce the ordinary scoring batch before adding any
            # shortened variants. This also preserves its cache behavior.
            if type(primary) is not int or not 0 < primary < len(data):
                raise ValueError('Invalid comparison boundary')
            first = self.check(data[:primary])
            changes = self.check(data[primary:])
            return dict(first, primary=primary, fingerprint=fingerprint(data),
                        rows=first['rows'] + changes['rows'],
                        seconds=first['seconds'] + changes['seconds'],
                        evaluated=first['evaluated'] + changes['evaluated'])
        ready = time.monotonic()
        keys=[hashlib.sha256(t.encode('utf8')).digest() for t in data]
        pending={k:t for k,t in zip(keys,data) if k not in self.cache}
        results=self.det.score(list(pending.values())) if pending else []
        self.cache.update(zip(pending,results,strict=True))
        rows=[self.cache[k] for k in keys]
        while len(self.cache)>1800:
            del self.cache[next(iter(self.cache))]
        return dict(schema='paper-lens-scores/2',engine=self.det.name,revision=self.det.revision,device=self.det.device,
                    precision=self.det.precision,setup=self.setup,seconds=time.monotonic()-ready,
                    evaluated=len(pending),fingerprint=fingerprint(data),rows=rows)


def main():
    import argparse
    ap=argparse.ArgumentParser(description='Score English research text offline with installed weights.')
    ap.add_argument('engine',choices=('luca','desklib'))
    ap.add_argument('--cpu',action='store_true')
    mode=ap.add_mutually_exclusive_group()
    mode.add_argument('--serve',action='store_true')
    mode.add_argument('--input',type=Path)
    ap.add_argument('--output',type=Path)
    args=ap.parse_args()
    if args.input:
        if args.input.stat().st_size>5_000_000 or not args.output:
            raise ValueError('Expected a small input file and a separate output path.')
        request=json.loads(args.input.read_text(encoding='utf8'))
        data,primary=parse_request(request)
        result=Session(args.engine,args.cpu).check(data,primary)
        with args.output.open('x',encoding='utf8') as f:
            json.dump(result,f,allow_nan=False)
        return
    session=None
    while True:
        raw=sys.stdin.buffer.readline(5_000_001) if args.serve else sys.stdin.buffer.read(5_000_001)
        if not raw:
            return
        if len(raw)>5_000_000:
            raise ValueError('Input too long')
        texts,primary=parse_request(json.loads(raw.decode('utf8')),stream=True)
        if session is None:
            session=Session(args.engine,args.cpu)
        output=session.check(texts,primary)
        print(json.dumps(output,allow_nan=False),flush=True)
        if not args.serve:
            return


if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        # Do not include submitted writing in stderr.
        print(type(exc).__name__, file=sys.stderr)
        sys.exit(1)
