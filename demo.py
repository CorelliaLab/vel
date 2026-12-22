"""Show three separate failures. Never modify source boards."""
import json
import re
import shutil
import tempfile
from pathlib import Path
from vel.core import verify
from vel.report import page
from bench import find_cli, ROOT


def cases():
    for defect in ('Wrong part value','Missing MISO copper','UART clock mismatch'):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)/'atlas'
            shutil.copytree(ROOT/'atlas',folder)
            pcb=folder/'Atlas.kicad_pcb'
            if defect=='Wrong part value':
                for path in [pcb,folder/'BOM.csv',folder/'Atlas.kicad_sch']:
                    path.write_text(path.read_text(encoding='utf8').replace('5k1','6k8'),encoding='utf8')
            elif defect=='Missing MISO copper':
                text,n=re.subn(r'\t\(segment\n(?:\t\t[^\n]+\n)*?\t\t\(net "MISO"\)\n\t\t\(uuid [^\n]+\n\t\)\n','',pcb.read_text(encoding='utf8'),count=1)
                if not n:
                    raise ValueError('Demo needs original MISO segment')
                pcb.write_text(text,encoding='utf8')
            else:
                path=folder/'plan.json'
                cfg=json.loads(path.read_text())
                cfg['uart']['receiver_baud']=57600
                path.write_text(json.dumps(cfg))
            r=verify(folder,cli=find_cli())
            r['name']='Atlas • '+defect
            print(defect,r['status'],[x['name'] for x in r['checks'] if x['status']=='FAIL'])
            yield r


if __name__=='__main__':
    reports=list(cases())
    output=ROOT/'results'
    output.mkdir(exist_ok=True)
    (output/'defects.html').write_text(page(reports),encoding='utf8')
    (output/'defects.json').write_text(json.dumps(reports,indent=2,sort_keys=True),encoding='utf8')
