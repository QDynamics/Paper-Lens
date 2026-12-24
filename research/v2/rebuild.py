"""Reconstruct public inputs under a NEW path, then compare the score ledgers.

Default with --cache uses no network or model, and imports only checked local
score rows. --rescore runs the pinned components. --download explicitly
permits retrieval of the pinned public corpora. No input is sent to a service.
"""
import argparse
import csv
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
from fetch_public import PUBLIC
from apt import NAMES

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
PHASES=['public','baseline','physics','transfer','editing','papers','mixed','temporal','figure','quarters',
        'matched','conpara','snap','measurement','conditions','participants','fields','paragraphs','dual','intent','triples','observations','timeline','quantum-revisions','argument','roles','scans','layout-check','navigation','sentence-location','confirm']
PMC={'verified':'physics-index.csv','strict':'strict-index.csv','temporal':'temporal-index.csv','matched':'matched-index.csv',
     'measurement':HERE/'measurement'/'index.csv','conditions':HERE/'conditions'/'index.csv','observations':HERE/'observations'/'index.csv'}

def commands(stage):
    return {
        'public':['fetch_public.py @ all','apt.py @','mirror.py @','strict.py @','temporal.py @','notes_source.py @','measurement_sources.py @','conditions_sources.py @','observation_sources.py @'],
        'baseline':['replay.py --pairs @/pairs.csv','prepare.py @','expand.py @','@score .','@score extra','measure.py @'],
        'physics':['challenge.cjs @','@score challenge','@score verified','validation.py @ physics revisions challenge','guard.py @'],
        'transfer':['transfer.py @','@score transfer','transfer_eval.py @','contexts.py @','@score contexts',
                  'context_eval.py @','@score strict','strict_eval.py @','context_guard.py @ --prepare',
                  '@score context-check','context_guard.py @','captions.py @ --prepare','@score captions','captions.py @'],
        'editing':['editing.py @','@score editing','shift_prepare.py @','shift_scores.py @','editing_eval.py @',
                   'language_eval.py --check','raw_application.py @','field_checks.py --check','authors.py @ --prepare',
                   '@score authors','authors.py @','reading.py @','reading.py @ --strict','reading.py @ --fresh'],
        'papers':['papers.py @','@score papers','paper_eval.py @','paper_field.py --check','paper-runtime.cjs'],
        'mixed':['mixed.py @','@score mixed','mixed_eval.py @','locality.py --check','locality-runtime.cjs --check',
                 'ledger_inputs.py @','ledger_score.py @ develop','ledger_eval.py','ledger_score.py @ prospective',
                 'ledger_eval.py test','ledger_pack.py --check'],
        'temporal':['@score temporal','temporal_eval.py @ --freeze','temporal_eval.py --use-scored'],
        'figure':['figure_study.py @ --rebuild','@score figure-study','figure_eval.py @ --freeze','figure_eval.py --scored'],
        'quarters':['quarters.py @','@score quarters','quarter_scores.py @ edits desklib',
                    'quarter_eval.py --freeze','quarter_eval.py'],
        'matched':['matched_lock.py --check','matched.py @ --select --media --check','matched_credits.py @ --check',
                   'matched_score.py @ --prepare','@score matched-study','matched_score.py @ --check','matched_eval.py --cached',
                   'matched_app.py @ --prepare','@score matched-app','matched_app.py @ --check'],
        'conpara':['conpara_data.py @ cal --prepare','@score conpara-cal','conpara_data.py @ cal --check',
                   'conpara_eval.py --freeze','conpara_data.py @ test --prepare','@score conpara-test',
                   'conpara_data.py @ test --check','conpara_eval.py --cached'],
        'snap':['snap_sources.py @ --prepare','snap_scores.py @ reference --check',
                '@score snap-validation','snap_scores.py @ validation --check',
                '@score snap-test','snap_scores.py @ test --check','snap_eval.py --cached','cross_eval.py @ --verify-inputs'],
        'measurement':['measurement_claims.py @ --prepare','instrument_select.py @ --select --media --check',
                 'instrument_reader.py @ --check','reader-boundaries.cjs @ --instrument',
                 'matched_credits.py @ --instrument --check','note-fit.cjs @ --check',
                 'instrument_score.py @ --prepare','@score measurement','@score instrument-study',
                 'instrument_score.py @ --check','note_transfer.py @ --check','instrument_eval.py --cached',
                 'publish_notes.py --check','proof_scopes.py @ --compare --check','reader_study.py --check',
                 'publish_reader.py --check','deployment_scope.py --check'],
        'conditions':['inspection_study.py sources @','revision_history.py @ --check',
                      'revision_select.py @ --check','matched_credits.py @ --edits --check','edit_trial.py prepare @','@score local-edits',
                      'edit_trial.py score @ --check','authored_regions.py @ --check','edit_results.py --check','edit_tables.py --check'],
        'participants':['postedit_input.py @','@score postedit','postedit_eval.py @ --check','postedit_tables.py --check'],
        'fields':['field_input.py @ --check','field_run.py @ --prepare','@score fields','field_run.py @ --check',
                  'field_parity.py @ --check','field_eval.py --check','field_tables.py --check','field_reference.py --check'],
        'paragraphs':['paragraph_source.py @ --check','paragraph_prepare.py @','@score paragraphs',
                      'paragraph_score.py @ --check','paragraph_eval.py --check','paragraph_reference.py --check',
                      'paragraph_parity.py @ --check','paragraph_tables.py --check',
                      'reading_sample.py @ --check','reading_eval.py --check','reading_tables.py --check'],
        'dual':['dual_articles.py @','dual_windows.py @','@score dual-figures',
                'dual_score.py @ --check','dual_eval.py --check','dual_uncertainty.py --check','dual_tables.py --check'],
        'intent':['intent_input.py @ --check','intent_eval.py --check','intent_validation.py @ --check',
                  'intent_tables.py --check'],
        'triples':['fresh_input.py @ --check','fresh_windows.py @','@score triples','fresh_score.py @ --check',
                   'fresh_direction.py @ --check','fresh_clean.py @ --check','fresh_eval.py --check','fresh_compare.py --check',
                   'fresh_physics.py @ --prepare','@score triple-physics','fresh_physics.py @ --check','fresh_transfer.py --check',
                   'fresh_tables.py --check','fresh_reference.py --check','fresh_parity.py @ --check'],
        'observations':['observation_input.py sources @','observation_eval.py --check','observation_tables.py --check'],
        'timeline':['timeline_sources.py check @','timeline_prepare.py all @','@score timeline','timeline_score.py both @ --check',
                    'timeline_controls.py','timeline_eval.py --check','timeline_test.py --check','timeline_tables.py --check','timeline_reference.py --check','timeline_parity.py @ --check'],
        'quantum-revisions':['new_revision_source.py check @','new_revision_prepare.py @ --check','new_revision_drafts.py @ --check',
              'new_revision_input.py @','@score quantum-revisions','new_revision_score.py @ --check','new_revision_eval.py --check',
              'new_revision_tables.py --check','new_revision_reference.py --check','journal_check.py @'],
        'argument':['argument_sources.py check @','claim_run.py freeze @ --check','claim_run.py run @ --check',
                    'claim_eval.py --source @ --check','claim_tables.py --check'],
        'roles':['role_inputs.py @ --check','role_trial.py fit @ --check','role_trial.py choose @ --check',
                 'role_trial.py confirm @ --check','role_eval.py --check','role_reference.py --check',
                 'role_parity.py @ --check','role_tables.py --check'],
        'scans':['scan_sources.py check @','scan_input.py @ --check','scan_prepare.py @','@score scans',
                 'scan_words.py @ --check','scan_score.py @ --check','scan_eval.py choose --check','scan_eval.py test --check',
                 'scan_transfer.py @ --check','scan_audit.py --check','scan_tables.py --check'],
        'layout-check':['layout_input.py pilot @ --check','layout_input.py generate @','@score layout-check',
                 'layout_scores.py @ --check','layout_parity.py @ --check','layout_tables.py --check',
                 'stability_run.py @ --check','stability_tables.py --check',
                 'instrument_app.py @ --typeset --check','instrument_app.py @ --escaped --typeset --check','speed_full.py @'],
        'navigation':['nav_sources.py check @','nav_panel.py development @ --check','nav_panel.py test @ --check',
                 'nav_physics.py @ --check','nav_release.py @ --check','nav_tables.py --check',
                 'nav_intro.py train @ --check','nav_intro.py dev @ --check','nav_intro.py test @ --check','nav_opening.py --check'],
        'sentence-location':['trace_sources.py check @','trace_input.py @ --check','trace_prepare.py @','@score trace',
                     'trace_scores.py @ --check','trace_eval.py choose --check','trace_eval.py test --check','trace_errors.py --check',
                     'brief_input.py @ --check','@score brief','brief_scores.py @ --check','brief_eval.py cal --check','brief_eval.py test --check',
                     'trace_runtime.py @ --check','trace_strings.py @ --check','@score trace-rendered','trace_rendered.py @ --check',
                     'local_probe.py prepare @ --check','@score local-check','local_probe.py score @ --check','local_sentences.py @ --check',
                     'trace_math.py','trace_tables.py --check','brief_tables.py --check'],
        'confirm':['verify.py --sources @','verify.py']
    }[stage]

def identity(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def safe_copy(source,root,name):
    # Never copy a complete research cache or follow a link to a different tree.
    a=source/name;b=root/name
    for x,base in [(a,source),(b,root)]:
        if not x.resolve().is_relative_to(base) or x.resolve()!=x:
            raise ValueError('Unsafe input or output path '+str(name))
    if not a.is_file():raise FileNotFoundError(a)
    if b.exists():
        if identity(a)!=identity(b):raise ValueError('Different file present at '+str(b))
        return
    b.parent.mkdir(exist_ok=True,parents=True)
    with a.open('rb') as i,b.open('xb') as o:shutil.copyfileobj(i,o,2**20)

def copy_public(cache,d):
    from trace_sources import FILES as TRACE,local as trace_file
    for part in TRACE:safe_copy(cache,d,trace_file(part))
    from nav_sources import FILES as NAV,relative as nav_file
    for path in NAV:safe_copy(cache,d,nav_file(path))
    from scan_sources import PATHS as SCANS,filename as scan_file
    for path in SCANS:safe_copy(cache,d,scan_file(path))
    from argument_sources import SOURCES as ARGUMENT,path as argument_path
    for key in ARGUMENT:safe_copy(cache,d,argument_path(key))
    from new_revision_source import source_files as revision_groups
    for name in revision_groups():safe_copy(cache,d,name)
    from timeline_sources import file as group_file,chunks as version_chunks,PLAN as VERSION_PLAN
    for i,_ in version_chunks(json.loads(VERSION_PLAN.read_bytes())['n']):
        safe_copy(cache,d,group_file(i))
    for key in PUBLIC:safe_copy(cache,d,key)
    for key in NAMES:safe_copy(cache,d,'apt/'+key)
    for folder,name in PMC.items():
        count=0
        with (HERE/'results'/name).open(encoding='utf8',newline='') as f:
            for item in csv.DictReader(f):
                if item['status'] not in ('ok','available'):continue
                key=item['paper']
                if not re.fullmatch(r'PMC[0-9]+',key):raise ValueError('Invalid article identifier')
                safe_copy(cache,d,f'{folder}/meta/{key}.json')
                safe_copy(cache,d,f'{folder}/xml/{key}.xml')
                count+=1
        print('Checked',folder,count,flush=True)
    for folder,media in [('matched','results/matched-media.json'),('measurement','measurement/figures.json')]:
        copy_cards(cache,d,folder,json.loads((HERE/media).read_bytes()))

def copy_cards(cache,d,folder,cards):
    for rec in cards:
        if rec['status']!='ok':continue
        name=rec['name']
        if not re.fullmatch(r'PMC[0-9]+\.(?:jpe?g|png)',name):raise ValueError('Unexpected figure name')
        safe_copy(cache,d,folder+'/cards/'+name)
        if identity(d/folder/'cards'/name)!=rec['sha256']:raise ValueError('Inconsistent local figure')

def snapshot(work):
    for name in (ROOT/'scripts/offline-files.txt').read_text(encoding='utf8').splitlines():
        path=Path(name)
        if (path.suffix in ('.md','.png') and name not in ('research/v2/CALIBRATION.md','research/v2/TABLES.md','research/v2/FOLLOWUP.md','research/v2/LOCAL-EDITS.md','research/v2/PARTICIPANTS.md','research/v2/FIELDS.md','research/v2/PARAGRAPHS.md','research/v2/DUAL.md','research/v2/INTENT.md','research/v2/OBSERVATIONS.md','research/v2/TRIPLES.md','research/v2/TIMELINE.md','research/v2/FIRST-VISIT.md','research/v2/TYPESETTING.md','research/v2/STABILITY.md','research/v2/PANEL-INDEX.md','research/v2/INTRODUCTIONS.md','research/v2/SENTENCE-LOCATION.md','research/v2/SHORT-ABSTRACTS.md','research/v2/SENTENCE-ROLES.md','research/v2/CLAIM-STRENGTH.md','research/v2/QUANTUM-REVISIONS.md','research/v2/FIGURE-READING.md','research/v2/MATCHED-SOURCES.md','research/v2/measurement/SOURCES.md','research/v2/conditions/SOURCES.md')) or name.startswith(('docs/','examples/','vendor/')):continue
        if name.startswith('research/v2/results/') and not (ROOT/name).exists():continue
        if name.startswith(('lib/','scripts/','research/','test/fixtures/')) or name=='package.json':
            safe_copy(ROOT,work,name)

def validate(directory,engine):
    total=0
    with (directory/'windows.jsonl').open('rb') as f,(directory/(engine+'.jsonl')).open('rb') as g:
        for line,raw in zip(f,g,strict=True):
            z=json.loads(raw);r=json.loads(line)
            if z['id']!=r['id'] or z['hash']!=hashlib.sha256(r['text'].encode('utf8')).hexdigest():
                raise ValueError('Score does not match '+r['id'])
            total+=1
    if not total:raise ValueError('Empty score ledger')
    return total

def compare(work):
    """Compare parsed summaries, not transient batch timings or gzip headers."""
    from verify import EXTRA_RECEIPTS
    paths=[f.relative_to(ROOT) for f in (ROOT/'lib').rglob('*.json')]
    paths.extend((HERE/name).relative_to(ROOT) for name in EXTRA_RECEIPTS)
    paths.extend(f.relative_to(ROOT) for folder in ('results','context-claims','measurement','coverage','conditions','participant','fields','paragraphs','dual','intent','triples','observations','timeline','quantum-revisions','argument','roles','scans','layout-check','navigation','trace','brief','local-check','production') for f in (HERE/folder).glob('*') if f.is_file())
    changed=[]
    for rel in sorted(paths):
        expected=ROOT/rel
        current=work/rel
        if not current.is_file():
            changed.append(rel.as_posix());continue
        if identity(expected)==identity(current):continue
        if rel.suffix=='.gz':
            with gzip.open(expected) as a,gzip.open(current) as b:
                same=True
                if rel.name.endswith('.jsonl.gz'):
                    try:
                        for x,y in zip(a,b,strict=True):
                            if x!=y and json.loads(x)!=json.loads(y):same=False;break
                    except ValueError:same=False
                elif rel.name.endswith('.json.gz'):same=json.load(a)==json.load(b)
                else:same=a.read()==b.read()
        elif rel.suffix=='.json':
            a=json.loads(expected.read_bytes());b=json.loads(current.read_bytes())
            if rel.name=='metrics.json':
                del a['timing'],b['timing']
            same=a==b
        else:same=expected.read_text('utf8')==current.read_text('utf8')
        if not same:changed.append(rel.as_posix())
    return dict(files=len(paths),changed=changed)

def execute(args):
    if not __debug__:raise RuntimeError('Run without -O.')
    root=args.destination.resolve();cache=args.cache.resolve() if args.cache else None
    if root==ROOT or ROOT.is_relative_to(root) or root.is_relative_to(ROOT) or cache and (root==cache or cache.is_relative_to(root) or root.is_relative_to(cache)):
        raise ValueError('Use a dedicated, new location outside the input cache and the source root.')
    work=root/'source';d=root/'inputs'
    signature=dict(source=str(ROOT),cache=str(cache) if cache else None,download=args.download,rescore=args.rescore)
    statefile=root/'rebuild.json'
    if args.resume:
        state=json.loads(statefile.read_bytes())
        if state['options']!=signature:raise ValueError('Resume options differ.')
        if any(k.is_symlink() or k.resolve()!=k for k in (work,d,statefile)):raise ValueError('Unexpected link.')
    else:
        root.mkdir(parents=True,exist_ok=False)
        d.mkdir();work.mkdir()
        state={'options':signature,'done':[],'scores':{}}
        with statefile.open('x',encoding='utf8') as f:json.dump(state,f,indent=2)
    if not state['done']:snapshot(work)
    def save():
        tmp=statefile.with_suffix('.pending')
        with tmp.open('x',encoding='utf8') as f:json.dump(state,f,indent=2)
        tmp.replace(statefile)
    env={**os.environ,'PYTHONUTF8':'1','PYTHONOPTIMIZE':'0','PAPER_LENS_OFFLINE':'0' if args.download else '1'}
    for name in ('NODE_OPTIONS','PYTHONPATH','NODE_PATH'):env.pop(name,None)
    def call(words,log):
        script=words[0]
        cmd=([sys.executable,'-B'] if script.endswith('.py') else ['node'])+[
             str(work/'research/v2'/script),*[v.replace('@',str(d)) for v in words[1:]]]
        with log.open('ab') as out:
            code=subprocess.call(cmd,cwd=work,env=env,stdout=out,stderr=subprocess.STDOUT)
        if code:raise RuntimeError('Failed '+script+'. See '+str(log))
    def score(folder,log):
        specialized=folder in ('conpara-test','conpara-cal')
        engines=['conpara'] if specialized else ['desklib'] if folder=='quarters' else ['desklib','luca']
        directory=d/folder
        if args.rescore:
            call(['conpara_run.py',str(directory)] if specialized else ['bench.py',str(directory),*engines],log)
        for engine in engines:
            if not args.rescore:safe_copy(cache,d,Path(folder)/(engine+'.jsonl'))
            total=validate(directory,engine)
            print(' ',folder,engine,total,'matched',flush=True)
            state['scores'][folder+'/'+engine]=total
    index=0
    for stage in PHASES:
        for command in commands(stage):
            index+=1
            tag=f'{index:02d}-{stage}'
            words=command.split()
            if len(state['done'])>=index:
                if state['done'][index-1]['command']!=command:raise ValueError('Command list changed.')
                continue
            log=root/(tag+'.log')
            if log.is_symlink():raise ValueError('Unexpected log link.')
            t=time.perf_counter()
            print(tag,command,flush=True)
            if index==1 and cache:copy_public(cache,d)
            if words[0]=='@score':score(words[1],log)
            else:
                if stage=='public' and not args.download and words[0] in ('fetch_public.py','apt.py'):words.append('--offline')
                if args.download and words[:2]==['timeline_sources.py','check']:words[1]='download'
                if args.download and words[:2]==['scan_sources.py','check']:words[1]='download'
                if args.download and words[:2]==['nav_sources.py','check']:words[1]='download'
                if args.download and words[:2]==['trace_sources.py','check']:words[1]='download'
                if args.download and words[:2]==['argument_sources.py','check']:words[1]='download'
                if args.download and words[:2]==['new_revision_source.py','check']:words[1]='download'
                call(words,log)
            state['done'].append(dict(phase=stage,command=command,seconds=round(time.perf_counter()-t,3)))
            save()
        if stage==args.through:break
    if args.through=='confirm':
        state['comparison']=compare(work)
        save()
        if state['comparison']['changed']:
            raise RuntimeError('Changed results '+str(state['comparison']['changed']))
    print('Completed',len(state['done']),'steps through',args.through,flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('destination',type=Path,help='New scratch folder. The original checkout is read-only.')
    source=p.add_mutually_exclusive_group(required=True)
    source.add_argument('--cache',type=Path,help='Prepared raw research cache. Rebuild windows from scratch.')
    source.add_argument('--download',action='store_true',help='Fetch the pinned public originals into the new workspace.')
    p.add_argument('--rescore',action='store_true',help='Run pinned classifiers locally instead of importing cached outputs.')
    p.add_argument('--through',choices=PHASES,default='confirm')
    p.add_argument('--resume',action='store_true',help='Resume only a trusted, previously created working copy.')
    a=p.parse_args()
    if a.download and not a.rescore and a.through!='public':p.error('Download mode beyond public requires explicit --rescore.')
    execute(a)
