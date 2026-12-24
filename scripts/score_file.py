"""Send an exported draft to the offline classifier in the dedicated environment."""
import argparse
import os
from pathlib import Path
import subprocess
import sys

HERE=Path(__file__).resolve().parent
STORE=Path(os.getenv('LOCALAPPDATA') or Path.home()/'.local'/'share')/'PaperLens'/'v2'
PY=STORE/'env'/('Scripts/python.exe' if os.name=='nt' else 'bin/python')

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('engine',choices=['desklib','luca'])
    p.add_argument('input',type=Path)
    p.add_argument('-o','--output',type=Path)
    p.add_argument('--cpu',action='store_true')
    args=p.parse_args()
    if not PY.is_file():
        p.error('Install the optional classifier with scripts/setup_local.py first.')
    if not args.input.is_file():
        p.error('Choose the JSON file exported by the app.')
    stem=args.input.stem.removesuffix('.paper-lens-input')
    output=args.output or args.input.with_name(stem+'.'+args.engine+'.paper-lens-scores.json')
    if output.exists() or not output.parent.is_dir():
        p.error('Choose a new file in an existing directory with --output. No file was changed.')
    cmd=[str(PY),'-I','-B',str(HERE/'classify.py'),args.engine,'--input',str(args.input),'--output',str(output)]
    rc=subprocess.run(cmd+(['--cpu'] if args.cpu else [])).returncode
    if rc:
        print('No scores applied. Check the input type, installed files and available memory.',file=sys.stderr)
        return rc
    print('Load this scores file into Paper Lens:',output)
    return 0

if __name__=='__main__':sys.exit(main())
