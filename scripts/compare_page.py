"""Build the offline same-draft viewer with the release threshold function and tables."""
import argparse
import base64
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
TARGET=ROOT/'docs'/'Compare.html'
def read(p):
    return (ROOT/p).read_text('utf8').strip()

def code(value):
    return json.dumps(value,ensure_ascii=False,separators=(',',':'),allow_nan=False).replace('<',r'\u003c')

def digest(s):
    return base64.b64encode(hashlib.sha256(s.encode('utf8')).digest()).decode()

def package():
    references=[]
    for key,file,attrs in [
            ('budgets','budgets',None),('physics','physics-guard',None),
            ('language','abstract-language',('base','physics')),
            ('bodyLanguage','body-language',('bounds',)),
            ('crossLanguage','cross-reference',('bounds',))]:
        obj=json.loads(read('lib/'+file+'.json'))
        if attrs:obj={k:obj[k] for k in attrs}
        references.append('const '+key+'='+code(obj)+';')
    js=read('lib/signals.js')
    references.append(js[js.index('function reference('):js.index('function roleOf(')])
    adapters=read('lib/adapters.js').split('module.exports=')[0]
    core=read('ui/pair-core.js')
    for key,part in [("const {reference}=require('../lib/signals');",'\n'.join(references)),
                     ("const {validScore,adapters}=require('../lib/adapters');",adapters)]:
        if core.count(key)!=1:raise ValueError('Check the reference API.')
        core=core.replace(key,part)
    demo=json.loads(read('examples/compare-demo.json'))
    script='\n'.join([core,'const SAMPLE='+code(demo)+';',read('ui/pair.js')])
    css=read('ui/pair.css')
    if '</script' in script.lower() or 'require(' in script or '</style' in css.lower():
        raise ValueError('Unexpected dynamic dependency or inline terminator.')
    template=read('ui/pair.html')
    for k,v in [('@CSS-HASH@',digest(css)),('@JS-HASH@',digest(script)),('@CSS@',css),('@JS@',script)]:
        if template.count(k)!=1:raise ValueError('Missing HTML field '+k)
        template=template.replace(k,v)
    return (template+'\n').encode('utf8')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--check',action='store_true',help='Compare without writing.')
    args=p.parse_args()
    html=package()
    if not args.check:TARGET.write_bytes(html)
    if html!=TARGET.read_bytes():raise ValueError('Rebuild Compare.html.')
    print('Verified offline viewer',len(html),hashlib.sha256(html).hexdigest())
