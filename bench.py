"""Offline VEL command line."""
import argparse
import json
import os
import shutil
import sys
from pathlib import Path
from vel.core import verify
from vel.report import page

ROOT=Path(__file__).resolve().parent

def find_cli():
    exe=shutil.which('kicad-cli')
    if exe:
        return exe
    if sys.platform=='win32':
        return next((str(x) for x in sorted((Path(os.environ.get('ProgramFiles','C:/Program Files'))/'KiCad').glob('*/bin/kicad-cli.exe'),reverse=True)),None)
    return shutil.which('/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli')


def main():
    p=argparse.ArgumentParser(description='Verify one local VEL board profile')
    p.add_argument('profile',nargs='?',default='atlas',help='atlas, orbit, a plan directory or a .kicad_pcb file')
    p.add_argument('--quick',action='store_true',help='omit KiCad, mark its checks UNVERIFIED')
    p.add_argument('--kicad',help='path to kicad-cli')
    p.add_argument('--fault',default='',help='one scan-model fault, e.g. low:ETH_CS')
    p.add_argument('--campaign',action='store_true',help='compare single vs repeated Atlas reads')
    p.add_argument('--out',type=Path,default=ROOT/'results')
    args=p.parse_args()
    if args.campaign and args.fault:
        p.error('choose one fault or a campaign')
    folder=ROOT/args.profile if args.profile in ('atlas','orbit') else Path(args.profile).resolve()
    try:
        report=verify(folder,args.quick,args.kicad or find_cli(),args.fault,args.campaign)
        if args.campaign and 'campaign' not in report:
            print('Campaign skipped. Requires a passing Atlas SPI baseline.',file=sys.stderr)
        args.out.mkdir(exist_ok=True,parents=True)
        stem=folder.name+('-fault' if args.fault else '')
        for ext,source in [('html',page([report])),('json',json.dumps(report,sort_keys=True,indent=2))]:
            (args.out/(stem+'.'+ext)).write_text(source,encoding='utf8')
        print(report['name'],report['status'])
        for x in report['checks']:
            print(x['layer'],x['status'],x['name'])
        print(args.out/(stem+'.html'))
        if args.campaign and 'campaign' not in report and report['status']!='FAIL':
            return 2
        return {'PASS':0,'FAIL':1,'UNVERIFIED':2}[report['status']]
    except (ValueError,KeyError,TypeError,IndexError,OSError) as exc:
        print('UNVERIFIED • input error. No new report.',str(exc),file=sys.stderr)
        return 2

if __name__=='__main__':
    raise SystemExit(main())
