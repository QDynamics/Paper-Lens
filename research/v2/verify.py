"""Recompute archived results. No network, models, or original manuscripts needed."""
import argparse
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import time

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
EXTRA_RECEIPTS=['journal-labels.json','journal-review.json','revision-app-parity.json','revision-app-release.json','speed-release.json','cutoff-audit.json','stress-current.json','role-boundaries.json']

def suites():
    tasks=[]
    def add(name, *options):
        tasks.append((name, list(options)))
    add('replay.py','--cached')
    add('validation.py','--cached','physics','revisions','challenge')
    for name in ('measure','guard','strict_eval','transfer_eval','context_eval','context_guard',
                 'shift_scores','editing_eval','raw_application','captions','paper_eval','authors',
                 'mixed_eval','ledger_eval'):
        add(name+'.py','--cached')
    add('ledger_eval.py','test','--cached')
    add('trace.py','--cached','physics1','physics2','strict')
    for split in ('dev','train','test'):
        add('alignment.py','--cached','--split',split,'--check')
    for wave,suffixes in [(1,['','-revised','-release']),(2,['','-release','-notation']),(3,[''])]:
        for revision in suffixes:
            add('evidence_audit.py','.',str(wave),'--cached','--check','--revision='+revision)
    for name in ('field_checks','paper_field','language_eval','ledger_pack','locality'):
        add(name+'.py','--check')
    for name in ('review-qa','figure-qa','extrema-qa','legend-qa','quantity-qa','locality-runtime','runtime-stress'):
        add(name+'.cjs','--check')
    add('figure-qa.cjs','--fresh','--check')
    add('extrema_transfer.py','--cached')
    add('temporal_eval.py','--cached')
    add('paper-runtime.cjs')
    add('figure_eval.py','--cached')
    add('quarter_eval.py','--cached')
    add('quarter_reference.py','--check')
    add('quarter-runtime.cjs')
    add('matched_lock.py','--check')
    add('matched_eval.py','--cached')
    add('matched_app.py','--cached')
    add('matched_reference.py','--check')
    add('conpara_eval.py','--cached')
    add('snap_scores.py','cached')
    add('snap_eval.py','--cached')
    add('cross_eval.py','--cached')
    add('cross-runtime.cjs')
    add('proof-scopes.cjs','--check')
    add('claim-qa.cjs','--check')
    for flags in [('--snapshot','--original-fixture'),('--snapshot',),()]:
        add('claim-controls.cjs',*flags,'--check')
    for suite in ('claim_context','measurement_sources','measurement_claims','note_transfer','instrument_eval'):
        add(suite+'.py','--cached')
    for suite in ('instrument_lock','publish_notes','reader_study','publish_reader'):
        add(suite+'.py','--check')
    add('instrument_app.py','--cached')
    add('instrument_app.py','--cached','--escaped')
    add('instrument_app.py','--cached','--typeset')
    add('instrument_app.py','--cached','--typeset','--escaped')
    add('deployment_scope.py','--check')
    add('conditions_sources.py','--cached')
    add('inspection_study.py','cached')
    add('revision_history.py','--check')
    add('edit_trial.py','seal','--check')
    add('check_edits.py')
    add('postedit_eval.py','--check')
    add('postedit_tables.py','--check')
    add('check_fields.py')
    add('field_eval.py','--check')
    add('field_tables.py','--check')
    add('field_reference.py','--check')
    add('field_timing.py','--check')
    add('check_paragraphs.py')
    add('check_dual.py')
    add('observation_sources.py','--cached')
    add('timeline_sources.py','cached')
    add('timeline_controls.py')
    add('timeline_score.py','cached')
    add('claim_run.py','cached')
    add('claim_eval.py','--check')
    add('claim_tables.py','--check')
    add('role_trial.py','cached')
    add('role_parity.py','--cached')
    add('scan_score.py')
    add('scan_eval.py','choose','--check')
    add('scan_eval.py','test','--check')
    add('scan_audit.py','--check')
    add('scan_tables.py','--check')
    for part in ('development','test'):add('nav_panel.py',part,'--check')
    for name in ('nav_physics','nav_release','nav_tables'):add(name+'.py','--check')
    for part in ('train','dev','test'):add('nav_intro.py',part,'--check')
    add('nav_opening.py','--check')
    add('trace_math.py')
    add('local_probe.py','cached')
    add('local_sentences.py','--check')
    add('speed_full.py')
    add('journal_check.py')
    for script in ('cutoff_math.py','cutoff_audit.py','cutoff_tables.py'):add(script)
    for name in ('trace_prepare','trace_scores','brief_input','brief_scores','trace_runtime','trace_strings'):
        add(name+'.py','--check')
    for name,part in [('trace_eval','choose'),('trace_eval','test'),('brief_eval','cal'),('brief_eval','test')]:
        add(name+'.py',part,'--check')
    for name in ('trace_errors','trace_rendered','trace_tables','brief_tables'):add(name+'.py','--check')
    for name in ('layout_scores','layout_tables','stability_run','stability_tables'):
        add(name+'.py','--check')
    for name in ['role_eval','role_tables','role_reference']:add(name+'.py','--check')
    add('new_revision_source.py','cached')
    add('new_revision_score.py')
    for name in ['new_revision_eval','new_revision_reference','new_revision_tables']:
        add(name+'.py','--check')
    for name in ['timeline_eval','timeline_test','timeline_tables','timeline_reference']:
        add(name+'.py','--check')
    for name in ['observation_eval','observation_tables','fresh_eval','fresh_compare','fresh_transfer','fresh_tables','fresh_reference']:
        add(name+'.py','--check')
    add('summary_reference.py','--check')
    for name in ['reading_eval','reading_tables','paragraph_eval','paragraph_reference','paragraph_tables','dual_eval','dual_uncertainty','dual_tables','intent_eval','intent_tables']:
        add(name+'.py','--check')
    for suite in ('authored_regions','edit_results','edit_tables'):
        add(suite+'.py','--check')
    add('report_tables.py','--check')
    add('followup_tables.py','--check')
    return tasks

def from_sources(path,git=False):
    """Checks that require the additional local public research cache. Never downloads."""
    src=str(path.resolve())
    tasks=[('fetch_public.py',[src,'all','--offline']),
           ('apt.py',[src,'--offline']),
           ('replay.py',['--pairs',str(Path(src)/'pairs.csv')]+(['--git'] if git else []))]
    for extra in ([],['--strict'],['--fresh'],['--instrument']):
        tasks.append(('reader-eval.cjs',[src,'--check',*extra]))
        tasks.append(('reader-eval.cjs',[src,'--check','--candidate',*extra]))
    tasks.extend([('runtime.cjs',[src,'--check']),('ledger-runtime.cjs',[src])])
    for wave,suffix in [(1,'-release'),(2,'-notation'),(3,'')]:
        tasks.append(('evidence_audit.py',[src,str(wave),'--check','--revision='+suffix]))
    tasks.append(('trace.py',[src,'physics1','physics2','strict']))
    tasks.append(('extrema_transfer.py',[src,'--check']))
    tasks.extend([('matched_credits.py',[src,'--check']),('matched_score.py',[src,'--check']),
                  ('matched_app.py',[src,'--check'])])
    for part in ('cal','test'):
        tasks.append(('conpara_data.py',[src,part,'--check']))
    for part in ('reference','validation','test'):
        tasks.append(('snap_scores.py',[src,part,'--check']))
    tasks.append(('cross_eval.py',[src,'--verify-inputs']))
    tasks.append(('cross-runtime.cjs',[src]))
    tasks.extend([('proof_scopes.py',[src,'--check']),('claim_context.py',[src,'--check']),
        ('measurement_claims.py',[src,'--previous','--check']),('measurement_claims.py',[src,'--check']),
        ('instrument_select.py',[src,'--select','--media','--check']),
        ('matched_credits.py',[src,'--instrument','--check']),
        ('instrument_reader.py',[src,'--check']),('note-fit.cjs',[src,'--check']),
        ('instrument_score.py',[src,'--check']),('note_transfer.py',[src,'--check']),
        ('instrument_app.py',[src,'--check']),('instrument_app.py',[src,'--escaped','--check'])])
    tasks.extend([('instrument_app.py',[src,'--typeset','--check']),('instrument_app.py',[src,'--escaped','--typeset','--check'])])
    tasks.extend([('inspection_study.py',['sources',src]),('revision_history.py',[src,'--check']),
                  ('revision_select.py',[src,'--check']),('matched_credits.py',[src,'--edits','--check']),('edit_trial.py',['score',src,'--check']),
                  ('authored_regions.py',[src,'--check']),
                  ('postedit_input.py',[src,'--check']),('postedit_eval.py',[src,'--check']),
                  ('field_input.py',[src,'--check']),('field_run.py',[src,'--prepare','--check']),
                  ('field_run.py',[src,'--check']),('field_parity.py',[src,'--check'])])
    tasks.extend([(name+'.py',[src,'--check']) for name in ['paragraph_source','paragraph_prepare',
                  'paragraph_score','paragraph_parity','reading_sample','dual_articles','dual_windows','dual_score','intent_input','intent_validation']])
    tasks.append(('observation_input.py',['sources',src]))
    tasks.extend([('argument_sources.py',['check',src]),('claim_run.py',['freeze',src,'--check']),
                  ('claim_run.py',['run',src,'--check']),('claim_eval.py',['--source',src,'--check'])])
    tasks.append(('role_inputs.py',[src,'--check']))
    tasks.extend(('role_trial.py',[part,src,'--check']) for part in ['fit','choose','confirm'])
    tasks.append(('role_parity.py',[src,'--check']))
    tasks.extend([(name+'.py',[src,'--check']) for name in ['scan_input','scan_prepare','scan_words','scan_score','scan_transfer']])
    tasks.append(('nav_sources.py',['check',src]))
    tasks.append(('trace_sources.py',['check',src]))
    tasks.extend(('local_probe.py',[mode,src,'--check']) for mode in ('prepare','score'))
    tasks.append(('local_sentences.py',[src,'--check']))
    tasks.append(('speed_full.py',[src]))
    tasks.append(('journal_check.py',[src]))
    tasks.extend((name+'.py',[src,'--check']) for name in ('trace_input','trace_prepare','trace_scores',
               'brief_input','brief_scores','trace_runtime','trace_strings','trace_rendered'))
    tasks.extend(('nav_panel.py',[part,src,'--check']) for part in ('development','test'))
    tasks.extend((name+'.py',[src,'--check']) for name in ('nav_physics','nav_release'))
    tasks.extend(('nav_intro.py',[part,src,'--check']) for part in ('train','dev','test'))
    tasks.extend([('layout_input.py',[part,src,'--check']) for part in ('pilot','generate')])
    tasks.extend([(name+'.py',[src,'--check']) for name in ('layout_scores','layout_parity','stability_run')])
    tasks.append(('new_revision_source.py',['check',src]))
    tasks.extend([(name+'.py',[src,'--check']) for name in ['new_revision_prepare','new_revision_drafts','new_revision_input','new_revision_score']])
    tasks.extend([('timeline_sources.py',['check',src]),('timeline_prepare.py',['all',src,'--check']),
                  ('timeline_score.py',['both',src,'--check']),('timeline_parity.py',[src,'--check'])])
    tasks.extend([(name+'.py',[src,'--check']) for name in ['fresh_input','fresh_windows','fresh_score','fresh_direction','fresh_clean']])
    tasks.extend([('fresh_physics.py',[src,'--prepare','--check']),('fresh_physics.py',[src,'--check']),
                  ('fresh_parity.py',[src,'--check'])])
    for split in ('dev','train','test'):
        tasks.append(('alignment.py',[src,'--split',split,'--check']))
    return tasks

def checksums():
    inputs=[p for folder in ('results','context-claims','measurement','coverage','conditions','participant','fields','paragraphs','dual','intent','triples','observations','timeline','quantum-revisions','argument','roles','scans','layout-check','navigation','trace','brief','local-check','production') for p in (HERE/folder).glob('*')]
    inputs.extend((ROOT/'lib').rglob('*.json'))
    inputs.extend(HERE/name for name in EXTRA_RECEIPTS)
    return {str(x.relative_to(ROOT)):hashlib.sha256(x.read_bytes()).hexdigest()
            for x in inputs if x.is_file()}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--only',nargs='+',help='Run specific script stems. Default runs all.')
    p.add_argument('--list',action='store_true')
    p.add_argument('--verbose',action='store_true')
    p.add_argument('--sources',type=Path,help='Instead reparse the prepared research cache at this path.')
    p.add_argument('--git',action='store_true',help='With --sources, also compare the 1.1.0 baseline with Git.')
    args=p.parse_args()
    if not __debug__:p.error('Use standard Python without -O. Assertions are required.')
    if args.git and not args.sources:p.error('--git is only for --sources')
    tasks=from_sources(args.sources,args.git) if args.sources else suites()
    if args.only:
        absent=set(args.only)-{Path(name).stem for name,_ in tasks}
        if absent:p.error('Unknown suite '+', '.join(sorted(absent)))
        tasks=[x for x in tasks if Path(x[0]).stem in args.only]
    if args.list:
        for name,opts in tasks:print(name,*opts)
        return
    before=checksums()
    bad=[]
    begin=time.perf_counter()
    for i,(name,opts) in enumerate(tasks):
        t=time.perf_counter()
        cmd=([sys.executable,'-B'] if name.endswith('.py') else ['node'])+[str(HERE/name)]+opts
        env={**os.environ,'PYTHONUTF8':'1','PYTHONOPTIMIZE':'0','OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1'}
        env.pop('NODE_OPTIONS',None)
        run=subprocess.run(cmd,cwd=ROOT,capture_output=True,env=env)
        if run.returncode:bad.append((name,opts))
        flag='FAIL' if run.returncode else 'OK'
        print('%2d/%d %-4s %6.2fs'%(i+1,len(tasks),flag,time.perf_counter()-t),name,*opts,flush=True)
        if args.verbose or run.returncode:
            for output in (run.stdout,run.stderr):
                if output:print(output.decode('utf8','replace').strip(),flush=True)
    after=checksums()
    changed=sorted(k for k in set(before)|set(after) if after.get(k)!=before.get(k))
    if changed:print('Source data changed during the run:',changed)
    print('%d of %d checks passed in %.2fs.'%(len(tasks)-len(bad),len(tasks),time.perf_counter()-begin),
          ('Source cache mode. ' if args.sources else '')+'%d stored inputs checked. %d changed.'%(len(before),len(changed)))
    if bad or changed:raise SystemExit(1)

if __name__=='__main__':main()
