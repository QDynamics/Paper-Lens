"""Opt-in retrieval of pinned public benchmark records. Never execute dataset code."""
import argparse
import hashlib
import http.client
import json
import os
from pathlib import Path
import time
import urllib.error
import urllib.request

GEN='https://huggingface.co/datasets/szyszy/GEN/resolve/a0f143c1ae9c35b684898a5f9c0ab6efb49be486/'
MIX='https://huggingface.co/datasets/ONE-Lab/MixSet/resolve/b6063c77f660c2ef2e17461d85c24219a88f7d19/'
SNAP='https://huggingface.co/datasets/Benson555/SnapJudge/resolve/4312515aabf0cea5abf3e89a3f2625e458a9d9b7/'
SCIDET='https://huggingface.co/datasets/SpeedAI-Lab/SciDet-Bench/resolve/5f0b7d0b1d38952e49c08f0d8fdbfd4575c04187/data/'
FRESH='https://huggingface.co/datasets/woog/ai-paper-provenance-v3/resolve/98ca42d9ff340d8a8fddba50e880a8528aafecf2/data/fresh_passages/'
PUBLIC={
    'fresh/train.parquet':(FRESH+'train-00000-of-00001.parquet','448a7301f2c1784fc469efb21e8e08aa7716134e525b6c358d1116c7acfb1a11',61825655),
    'fresh/validation.parquet':(FRESH+'validation-00000-of-00001.parquet','ae7a52b27289bb98957f9c8be6b7eea15ff5f2da85ba2cb6e1eee3da4161abf1',20666244),
    'fresh/test.parquet':(FRESH+'test-00000-of-00001.parquet','a9e43fbfa47b98acb172e125ec18439bdb89a9a12eca16dddced853e03c9bdc7',20714827),
    'intent/train.json':('https://raw.githubusercontent.com/chaojiang06/arXivEdits/113913d68522c1c8428d8e191d5c9bed633da6ce/data/edits/train.json','22b8e4b8f2e5dd4710665bc5077456b4f455fa2d0e07b31635f5dc89a99e44d1',655896),
    'intent/dev.json':('https://raw.githubusercontent.com/chaojiang06/arXivEdits/113913d68522c1c8428d8e191d5c9bed633da6ce/data/edits/dev.json','2280be90e03f7cb794769d82b92b1769fa8ec84fa0e563df6a9a3a3a1a8840a6',245064),
    'intent/test.json':('https://raw.githubusercontent.com/chaojiang06/arXivEdits/113913d68522c1c8428d8e191d5c9bed633da6ce/data/edits/test.json','d0db73e78cf0c3086146d7339307a870769f5a50b0e0a969478b45041bb9ece3',240704),
    'scidet/human.parquet':(SCIDET+'human.parquet','aa2185b19f2f5f36c82e5301d6419e1626ea3109ffde094c99b07bc0c6f3f3b9',465823),
    'scidet/ai.parquet':(SCIDET+'ai.parquet','6924cfd729fd0e7ba45c6b4d7b27a7e5bcda1847b12e2ef9568b45a3bf931416',14824688),
    'scidet/ai-attack.parquet':(SCIDET+'ai-attack.parquet','75591ffe1f92926615dfd2ef76e1a7738ceef4c43180e200fe80efc72c18422d',78968148),
    'postedit/sessions.parquet':('https://huggingface.co/datasets/patrickqdasilva/process-revision-sci-write/resolve/653af114a8103cd068f2d95052007fc3d8e99d2e/data/sessions.parquet','ebaba519f7904f72d96c8c70cf9ce4538b751d59f4c0425360282273c7cc3dc0',575245),
    'snap-latex-validation.parquet':(SNAP+'latex/validation/validation-00000-of-00001.parquet','15833a6fe953162daff8583ae4ae36fbea1b5a96b9e23bac16250156a7bd8e04',6070551),
    'snap-latex-test.parquet':(SNAP+'latex/test/test-00000-of-00001.parquet','5cffa2caec99c44885d8a37ed9ee4c29f7e5aa4092a8a9b1c9f6710c77b831a1',35264481),
    'snap-text-validation.parquet':(SNAP+'text/validation/validation-00000-of-00001.parquet','323a0fd2316a180b9c515d7ba4a2580e32bf550bc737076eea892785e9aa0563',4778655),
    'snap-text-test.parquet':(SNAP+'text/test/test-00000-of-00001.parquet','d0ef370520dbb98a6bed28115c4b244f1831f776ebf1492a3daca6a2683edbc8',30232367),
    'academic_text.parquet':('https://huggingface.co/datasets/SES-Lab-OTH/Academic-Text-arxiv-gpt-gemini/resolve/c485df9e5fe54ea1c4d30d1f022220303b13d059/academic_text.parquet','fa0b656a78775069c0f24116a1d369b6c7f70caf2d180fe4b3b32f677875bf9a',654052889),
    'pairs.csv':('https://huggingface.co/datasets/NicolaiSivesind/ChatGPT-Research-Abstracts/resolve/07857e2a97571ab553421ed645ef470bef6fa05c/research_abstracts-final.csv','2f35d70de6d9f23c824dfef2d15917da0e17bfffc3a5e3e8d2c9f33ef0cf5fe2',26513981),
    'scihra_detect.csv.zip':('https://raw.githubusercontent.com/mithuGit/SciHRA-Detect/99fa3644a68563081a14fcbda7842b20f358cb91/data/scihra_detect.csv.zip','c72ff4376c53263885aa97f11a827cf4c9c33285f8d689c2f298f6098a9fff51',62936626),
    'AIGTxt-public.zip':('https://data.mendeley.com/public-api/zip/y9bj7734vf/download/1','6e5b7c5d5091bbed74ef5131154b0dedd1edc7753cd39eb92e53e95e842ef054',3622903),
    'Summary-2000.json':('https://raw.githubusercontent.com/yuetanbupt/AnaFig/67cf4f54f070ca631105f8f06d880910cd54b0f7/data/Summary-2000.json','4c15c0943f0b45c1763f529e905e5f83419f3babad7bd90a251e2e814b810bb9',7949054),
    'classifier_input.zip':('https://huggingface.co/datasets/tum-nlp/IDMGSP/resolve/951c47aabb63b81df44b6eae6ec03789a160e92e/classifier_input.zip','0e213d9ad6d7a05e919e99ae8180882bed8b8cbc92812ac1f171296a1d8bf3ff',104181001),
    'test-cc.zip':('https://huggingface.co/datasets/tum-nlp/IDMGSP/resolve/951c47aabb63b81df44b6eae6ec03789a160e92e/test-cc.zip','d858268b35a056239d508587b9900758475d55d5b3ef92418b95ba5e2bd70f2f',6122194),
    'ood_real.zip':('https://huggingface.co/datasets/tum-nlp/IDMGSP/resolve/951c47aabb63b81df44b6eae6ec03789a160e92e/ood_real.zip','b8b9baedda214ae59aea5f672578f0c43847a852ed445db3ba450df8aac127ef',15825855),
    'opai-test-gemini-2.5-flash.parquet':('https://huggingface.co/datasets/OpAI-Bench1/OpAI-Bench/resolve/072c03c7051409346aaba05168d183cf6d863ee9/viewer/default/test/abstracts_gemini-2.5-flash.parquet','091b15daf4c12280d527966489d52dd03863ce1db2d0fe0b0227929d1b4e3852',5567831),
    'opai-test.parquet':('https://huggingface.co/datasets/OpAI-Bench1/OpAI-Bench/resolve/072c03c7051409346aaba05168d183cf6d863ee9/viewer/default/test/abstracts_gpt-5.4.parquet','bbc13be5fcb8c162bc07a753959577feb596e49f9784b931c94f583abd356884',2094410),
    'opai-test-gpt-5.4-nano.parquet':('https://huggingface.co/datasets/OpAI-Bench1/OpAI-Bench/resolve/072c03c7051409346aaba05168d183cf6d863ee9/viewer/default/test/abstracts_gpt-5.4-nano.parquet','f9f5ff9eceedf5132073042becfd2fa7d6ee65ab4fabebe9c22ddda1e840c3e7',2432121),
    'opai-test-qwen3-8b.parquet':('https://huggingface.co/datasets/OpAI-Bench1/OpAI-Bench/resolve/072c03c7051409346aaba05168d183cf6d863ee9/viewer/default/test/abstracts_qwen3-8b.parquet','14a7176a97d0d1b0ce9b1306cf9c7180fcf5df0b2d77d53e4f49903599353287',295900),
    'opai-train-gemini-2.5-flash.parquet':('https://huggingface.co/datasets/OpAI-Bench1/OpAI-Bench/resolve/072c03c7051409346aaba05168d183cf6d863ee9/viewer/default/train/abstracts_gemini-2.5-flash.parquet','2f724c1e82a589a4aaa437327527293243e8b619b01ec74c960fd8bcb5e3ee6e',26554114),
    'opai-train-gpt-5.4.parquet':('https://huggingface.co/datasets/OpAI-Bench1/OpAI-Bench/resolve/072c03c7051409346aaba05168d183cf6d863ee9/viewer/default/train/abstracts_gpt-5.4.parquet','f1cdf0f82bdc8bc7c12034832ec5b6d0ee5309b4202c4afe2ba299042ee7c705',9557024),
    'opai-train-gpt-5.4-nano.parquet':('https://huggingface.co/datasets/OpAI-Bench1/OpAI-Bench/resolve/072c03c7051409346aaba05168d183cf6d863ee9/viewer/default/train/abstracts_gpt-5.4-nano.parquet','28671e9d5dd5774b548a0a255ea89d1149be550e31e922655fe74ff422cedf0c',11107602),
    'dag-test.parquet':('https://drive.usercontent.google.com/download?export=download&confirm=t&id=1zKWmaJFuZdanfN2zcFPBBloDKwxQPhoC','38dc1ff1aa5f47ba736fa12863b3eb4cdff8755947eae3e757beaf35698d7f94',746553677),
    'dag-dev.parquet':('https://drive.usercontent.google.com/download?export=download&confirm=t&id=1lGWi69I_UWKtl2BlC-NjKL5xwnhP0_S_','b10730090ece7ca3cd5ad9fd2163d74f17c72024c6f28181b7e9f05b9312935e',185744800),
    'dag-test-labels.parquet':('https://drive.usercontent.google.com/download?export=download&confirm=t&id=16kU232OgCZd_yKF0z7W_GBeb88ASOzbT','6ad83d08f9149be0edad6564bcae127d2c1ca304887aeff6b54318eba98a1351',10947734),
    'dag-dev-labels.parquet':('https://drive.usercontent.google.com/download?export=download&confirm=t&id=1SXKUZ8niqcHNxHw6RopPoJT1ddmAUpt3','aa3167ed11f6651323f6ac1382fcdca8787316b60b052d472e1700d9e43e8dac',2737596),
    'arxivedits-dev.json':('https://raw.githubusercontent.com/chaojiang06/arXivEdits/113913d68522c1c8428d8e191d5c9bed633da6ce/data/sentence_alignment/dev.json','2252147b738a52133f7617b352c7e77639b0efe951adeacb3e371a4cd6dbfadf',7992738),
    'arxivedits-train.json':('https://raw.githubusercontent.com/chaojiang06/arXivEdits/113913d68522c1c8428d8e191d5c9bed633da6ce/data/sentence_alignment/train.json','6ee44429681edb7eab39a90d9272aa28e79473458d8d5b94cb99394c173ad184',55989445),
    'arxivedits-test.json':('https://raw.githubusercontent.com/chaojiang06/arXivEdits/113913d68522c1c8428d8e191d5c9bed633da6ce/data/sentence_alignment/test.json','995f042d44e87c2d891429e2d30bf22c9f97a4dd9c3799854944325b31a18eb0',16157482),
    'gen-human.jsonl':(GEN+'human.jsonl','8ee87cb209bc72dfea449068db29325f3544f83f39c34a850c5542809d19f63f',22685724),
    'gen-generated.jsonl':(GEN+'ai_generated.jsonl','a4e6e58313433d802d2669ebf3a787e9c0eef82b67fb426513d5c25995bb5b6a',149177411),
    'gen-edited.jsonl':(GEN+'ai_edited.jsonl','2e224f472103e9dc4f569eeba91451734985421d67cebd41f79491198211cf25',1521045885),
    'mixset-test.json':(MIX+'Mixset_test.json','0f0f570ccb449b51afb75386047d2f67806e4d34918ab4cab80143799c4a0228',1014102),
    'scicap-generation.json':('https://raw.githubusercontent.com/Crowd-AI-Lab/Generating-Figure-Captions-as-a-Text-Summarization-Task/b881ececc4529138b3fdbd94c0beb51718763d0e/generation_results_for_sup_data.json','81f08998fc9c0bd9dcde9f27e57d2d5508794fe3b5ad9abdd8ae437142587fd0',12213229),
    'CHOCOLATE.json':('https://raw.githubusercontent.com/khuangaf/CHOCOLATE/101e8a489cbf8d549a4ae66e9a8bc5dc158cceaf/data/chocolate.json','d769460b93f774cad6624d223365f80dffda68c8e988a86a772cc366a66b9858',1039824),
    'vistext-tables.zip':('https://vis.csail.mit.edu/vistext/tabular.zip','ffa5fddffb35cae4852b2fdeb09b40d9384bb98b868746cc7004052983e7a238',11009686),
}
def add_fields():
    spec=json.loads((Path(__file__).resolve().parent/'fields'/'pinned.json').read_bytes())
    import re
    version=spec['revision']
    if not re.fullmatch('[0-9a-f]{40}',version):raise ValueError('Unknown public data revision')
    for r in spec['files']:
        if not re.fullmatch(r'GPABench2/(?:PHX|CS)/(?:ground|gpt_task[123]_prompt[14])\.json',r['path']):
            raise ValueError('Unknown public study file')
        name='gpa/'+'-'.join(r['path'].split('/')[1:])
        PUBLIC[name]=('https://raw.githubusercontent.com/liuzey/CheckGPT-v2/'+version+'/'+r['path'],r['digest'],r['size'])
add_fields()

def check(path,sha):
    with path.open('rb') as f:
        if hashlib.file_digest(f,'sha256').hexdigest()!=sha:
            raise ValueError('Digest mismatch for '+path.name+'. Keep any existing file and choose a fresh cache.')

def fetch(d,name):
    url,sha,size=PUBLIC[name]
    dest=d/name
    if dest.resolve()!=d.resolve()/name or not dest.resolve().is_relative_to(d.resolve()):
        raise ValueError('Choose an input directory without linked files.')
    dest.parent.mkdir(exist_ok=True,parents=True)
    if dest.is_file():
        check(dest,sha)
        print('Verified',name,flush=True)
        return
    temp=d/(name+'.partial')
    if temp.is_symlink() or dest.is_symlink():raise ValueError('Choose a fresh cache.')
    for attempt in range(4):
        start=temp.stat().st_size if temp.exists() else 0
        if start==size:break
        if start>size:raise ValueError('Invalid partial file.')
        headers={'User-Agent':'PaperLens-Research/2 public benchmark','Accept-Encoding':'identity'}
        if start:headers['Range']='bytes='+str(start)+'-'
        try:
            with urllib.request.urlopen(urllib.request.Request(url,headers=headers),timeout=70) as r:
                if not r.geturl().startswith('https://'):raise ValueError('Expected HTTPS.')
                if start and (r.status!=206 or not r.headers.get('Content-Range','').startswith('bytes '+str(start)+'-')):
                    raise ValueError('Server does not support resume. Choose a fresh cache.')
                at=start
                with temp.open('ab' if start else 'xb') as f:
                    while data:=r.read(2**20):
                        at+=len(data)
                        if at>size:raise ValueError('Published size differs from pinned size.')
                        f.write(data)
                        if (at-start)%(64*2**20)==0:print(name,at,'of',size,flush=True)
            if at==size:break
        except (OSError,http.client.HTTPException) as e:
            if attempt==3 or getattr(e,'code',None) in (400,401,403,404):raise
            time.sleep(2**attempt)
    if temp.stat().st_size!=size:raise OSError('Incomplete download '+name)
    check(temp,sha)
    if dest.exists():raise FileExistsError(dest.name)
    temp.rename(dest)
    print('Verified',name,size,flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('folder',type=Path)
    p.add_argument('names',nargs='+',choices=['all']+sorted(PUBLIC))
    p.add_argument('--offline',action='store_true',help='Verify local files only. Do not download.')
    a=p.parse_args()
    a.folder.mkdir(exist_ok=True,parents=True)
    for name in (sorted(PUBLIC) if 'all' in a.names else a.names):
        if a.offline and not (a.folder/name).is_file():p.error('Missing '+name)
        fetch(a.folder,name)
